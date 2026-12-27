"""Command-line interface for offline compilation and evaluation."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sqlite3
import subprocess
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict
from math import isfinite
from pathlib import Path

from . import __version__
from .artifact import _digest, load, read_manifest
from .audit import AuditCosts, write_audit
from .compiler import compile_step
from .config import BGE_NAME
from .diagnosis import diagnose_log, label_warnings
from .doctor import diagnose
from .evaluate import evaluate
from .importers import FORMATS, ImportedLogs, load_logs
from .importers.redact import REDACTORS
from .models import download_model
from .recheck import recheck
from .report import CompileReport
from .signature import sign_artifact
from .step import Teacher
from .store import Record, open_store


def _fallback(command: str | None, timeout: float = 30) -> Teacher | None:
    if command is None:
        return None
    args = shlex.split(command)
    if not args:
        raise ValueError("Provide a nonempty fallback command.")
    if not isfinite(timeout) or timeout <= 0:
        raise ValueError("Use a positive, finite --fallback-timeout in seconds.")

    def run(text: str) -> str:
        try:
            result = subprocess.run(
                args,
                input=text,
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(
                "The fallback command timed out. Check the command or increase --fallback-timeout."
            ) from exc
        except subprocess.CalledProcessError as exc:
            raise ValueError(
                f"The fallback command exited with status {exc.returncode}. "
                "Check that it reads input on stdin and prints a label to stdout."
            ) from exc
        return result.stdout.rstrip("\r\n")

    return run


def _import_options(command: argparse.ArgumentParser) -> None:
    """Options shared by every command that reads a log or an export."""
    options = command.add_argument_group("reading exports")
    options.add_argument(
        "--format", choices=FORMATS, default="auto", help="export format, detected by default"
    )
    options.add_argument("--input-field", help="dotted field that holds the request text")
    options.add_argument("--output-field", help="dotted field that holds the label")
    options.add_argument("--step-field", help="dotted field that names the task")
    options.add_argument("--step-key", help="dotted field for a trusted task ID")
    prompts = options.add_mutually_exclusive_group()
    prompts.add_argument(
        "--ignore-system-prompt", action="store_true", help="treat all prompts as one task"
    )
    prompts.add_argument(
        "--exact-system-prompt", action="store_true", help="split tasks by exact prompt text"
    )
    options.add_argument(
        "--case-insensitive", action="store_true", help="merge labels that differ only in case"
    )
    options.add_argument("--label-map", type=Path, help="JSON object that renames labels")
    options.add_argument("--lenient", action="store_true", help="skip unreadable rows")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compile and inspect local Stepdown classifiers.")
    parser.add_argument("--version", action="version", version=f"stepdown {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    compile_cmd = commands.add_parser("compile", help="compile a teacher log")
    compile_cmd.add_argument("--logs", type=Path, required=True, help="log or export to compile")
    _import_options(compile_cmd)
    compile_cmd.add_argument("--task", help="task to compile if the export holds several")
    compile_cmd.add_argument("--name", required=True)
    compile_cmd.add_argument("--target-error", type=float, default=0.01)
    compile_cmd.add_argument("--confidence", type=float, default=0.95)
    compile_cmd.add_argument("--calib-fraction", type=float, default=0.3)
    compile_cmd.add_argument("--small-data", choices=("max_power", "exact_first"))
    compile_cmd.add_argument("--output-schema", type=Path, help="finite JSON output schema")
    compile_cmd.add_argument("--certification", choices=("joint", "per-field"), default="joint")
    compile_cmd.add_argument("--shadow-rate", type=float, default=0.02)
    compile_cmd.add_argument("--seed", type=int, default=0)
    compile_cmd.add_argument(
        "--embedding-model",
        type=Path,
        help="bge-small after `stepdown download-model`, or a local BGE ONNX folder",
    )
    compile_cmd.add_argument(
        "--encoding-cache",
        nargs="?",
        const=Path(".stepdown/cache"),
        type=Path,
        help="opt into a local embedding cache, with an optional directory",
    )
    compile_cmd.add_argument("--out", type=Path, required=True, help="parent artifact directory")
    compile_cmd.add_argument(
        "--ignore-probabilities",
        action="store_true",
        help="train on answers alone even if the log has label probabilities",
    )
    why = commands.add_parser("why", help="explain what limits local coverage on a log")
    why.add_argument("logs", type=Path)
    _import_options(why)
    why.add_argument("--task", help="task to explain if the export holds several")
    why.add_argument("--target-error", type=float, default=0.01)
    why.add_argument("--confidence", type=float, default=0.95)
    why.add_argument("--seed", type=int, default=0)
    why.add_argument("--embedding-model", type=Path)
    why.add_argument("--json", action="store_true")
    report = commands.add_parser("report", help="print the compile report")
    inspect = commands.add_parser("inspect", help="view verified artifact metadata")
    for reader in (report, inspect):
        reader.add_argument("artifact", type=Path)
        reader.add_argument("--verify-key", type=Path)
        reader.add_argument("--require-signature", action="store_true")
    signer = commands.add_parser("sign", help="sign an offline artifact manifest")
    signer.add_argument("artifact", type=Path)
    signer.add_argument("--private-key", type=Path, required=True)
    serve = commands.add_parser("serve", help="serve an artifact on a local HTTP port")
    serve.add_argument("artifact", type=Path)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8080, type=int)
    serve.add_argument("--max-request-bytes", default=65_536, type=int)
    serve.add_argument("--fallback-timeout", default=30, type=float)
    serve.add_argument("--verify-key", type=Path)
    serve.add_argument("--require-signature", action="store_true")
    serve.add_argument("--allow-custom-encoder", action="store_true")
    fallback = serve.add_mutually_exclusive_group()
    fallback.add_argument("--fallback-cmd")
    fallback.add_argument("--fallback-entrypoint")
    recheck_cmd = commands.add_parser(
        "recheck", help="test an artifact against answers from a new prompt or model"
    )
    recheck_cmd.add_argument("artifact", type=Path)
    recheck_cmd.add_argument(
        "--data", type=Path, required=True, help="new requests with the new LLM answers"
    )
    _import_options(recheck_cmd)
    recheck_cmd.add_argument("--task", help="task to check if the export holds several")
    recheck_cmd.add_argument("--target-error", type=float, help="default: the compile's budget")
    recheck_cmd.add_argument("--confidence", type=float, help="default: the compile's confidence")
    recheck_cmd.add_argument("--json", action="store_true")
    recheck_cmd.add_argument("--verify-key", type=Path)
    recheck_cmd.add_argument("--require-signature", action="store_true")
    recheck_cmd.add_argument("--allow-custom-encoder", action="store_true")
    eval_cmd = commands.add_parser("eval", help="evaluate a trusted artifact on a labeled log")
    eval_cmd.add_argument("artifact", type=Path)
    eval_cmd.add_argument("--data", type=Path, required=True)
    _import_options(eval_cmd)
    eval_cmd.add_argument("--task", help="task to evaluate if the export holds several")
    eval_cmd.add_argument(
        "--fallback-cmd", help="command reading text on stdin and writing a label"
    )
    eval_cmd.add_argument("--cost-teacher", type=float, default=0.0)
    eval_cmd.add_argument("--cost-cheap", type=float, default=0.0)
    eval_cmd.add_argument("--verify-key", type=Path)
    eval_cmd.add_argument("--require-signature", action="store_true")
    eval_cmd.add_argument("--allow-custom-encoder", action="store_true")
    eval_cmd.add_argument(
        "--legacy-joblib", action="store_true", help="allow executable format 1 artifacts you trust"
    )
    eval_cmd.add_argument("--fallback-timeout", type=float, default=30.0, metavar="SECONDS")
    download = commands.add_parser(
        "download-model", help="download and verify the embedding model (128 MiB, once)"
    )
    download.add_argument("--dir", type=Path, help="destination, default: a user cache folder")
    doctor = commands.add_parser("doctor", help="check local dependencies and artifacts")
    doctor.add_argument("--embedding-model", type=Path)
    doctor.add_argument("--artifact", type=Path)
    doctor.add_argument("--json", action="store_true")
    audit = commands.add_parser("audit", help="audit a local classifier log and estimate savings")
    audit.add_argument("logs", type=Path)
    _import_options(audit)
    audit.add_argument("--redact", action="append", choices=REDACTORS, default=[])
    audit.add_argument("--max-labels", type=int, default=500)
    audit.add_argument("--max-median-label-length", type=int, default=60)
    audit.add_argument("--show-examples", action="store_true")
    audit.add_argument("--show-labels", action="store_true", help="show redacted label names")
    audit.add_argument("--target-error", default="0.01,0.03")
    audit.add_argument("--teacher-cost-per-call", type=float, help="in dollars")
    audit.add_argument("--monthly-calls", type=int)
    audit.add_argument("--local-cost-per-call", type=float, default=0.0)
    audit.add_argument("--shadow-rate", type=float, default=0.02)
    audit.add_argument("--embedding-model", type=Path)
    audit.add_argument("--encoding-cache", nargs="?", const=Path(".stepdown/cache"), type=Path)
    audit.add_argument("--out", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI, e.g. `main(["inspect", "build/tickets"])`."""
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except sqlite3.DatabaseError:
        parser.exit(
            2,
            "stepdown: This is not a usable SQLite log. Export Stepdown JSONL or "
            "provide a Stepdown SQLite database.\n",
        )
    except (OSError, ValueError, TypeError, ImportError) as exc:
        parser.exit(2, f"stepdown: {exc}\n")


def _run(args: argparse.Namespace) -> int:
    if args.command == "compile":
        name = args.name
        if not name.strip() or name in {".", ".."} or "/" in name or "\\" in name:
            raise ValueError("--name must be a single directory name.")
        records = _records(args, args.logs)
        for warning in label_warnings(Counter(row.output for row in records)):
            print(f"stepdown: {warning}", file=sys.stderr)
        compiled = compile_step(
            name,
            records,
            target_error=args.target_error,
            confidence=args.confidence,
            calib_fraction=args.calib_fraction,
            small_data=args.small_data,
            output_schema=json.loads(args.output_schema.read_text(encoding="utf-8"))
            if args.output_schema is not None
            else None,
            certification=args.certification,
            shadow_rate=args.shadow_rate,
            seed=args.seed,
            embedding_model=args.embedding_model,
            encoding_cache=args.encoding_cache,
            use_probabilities=not args.ignore_probabilities,
        )
        target = args.out / name
        compiled.save(target)
        print(target)
        if len(compiled.report.label_counts) == 1:
            print("stepdown: One training label found. See the compile report.", file=sys.stderr)
        print(_outcome(compiled.report, args, target), file=sys.stderr)
    elif args.command == "why":
        configured_model = os.getenv("STEPDOWN_EMBEDDING_MODEL")
        diagnosis = diagnose_log(
            _records(args, args.logs),
            args.target_error,
            args.confidence,
            seed=args.seed,
            embedding_model=args.embedding_model or configured_model,
        )
        print(json.dumps(diagnosis.to_dict(), indent=2) if args.json else diagnosis.to_text())
    elif args.command == "download-model":
        target = download_model(
            args.dir, progress=lambda line: print(f"stepdown: {line}", file=sys.stderr)
        )
        print(target)
        name = BGE_NAME if args.dir is None else target
        print(f"stepdown: Ready. Pass --embedding-model {name}", file=sys.stderr)
    elif args.command == "audit":
        _audit(args)
    elif args.command == "sign":
        password = os.getenv("STEPDOWN_SIGN_PASSPHRASE")
        print(
            sign_artifact(
                args.artifact, args.private_key, password=password.encode() if password else None
            )
        )
    elif args.command == "serve":
        _serve(args)
    elif args.command == "recheck":
        checked = recheck(
            load(
                args.artifact,
                verify_key=args.verify_key,
                require_signature=args.require_signature,
                allow_custom_encoder=args.allow_custom_encoder,
            ),
            [(row.input, row.output) for row in _records(args, args.data)],
            args.target_error,
            args.confidence,
        )
        print(json.dumps(checked.to_dict(), indent=2) if args.json else checked.to_text())
        return 0 if checked.verdict == "holds" else 1
    elif args.command == "eval":
        compiled = load(
            args.artifact,
            fallback=_fallback(args.fallback_cmd, args.fallback_timeout),
            legacy_joblib=args.legacy_joblib,
            verify_key=args.verify_key,
            require_signature=args.require_signature,
            allow_custom_encoder=args.allow_custom_encoder,
        )
        pairs = [(row.input, row.output) for row in _records(args, args.data)]
        if not pairs:
            raise ValueError("The evaluation log is empty. Supply a held-out teacher log.")
        result = evaluate(compiled, pairs, args.cost_teacher, args.cost_cheap)
        print(json.dumps(result.to_dict(), indent=2))
    elif args.command == "doctor":
        configured = os.getenv("STEPDOWN_EMBEDDING_MODEL")
        checks = diagnose(
            args.embedding_model or (Path(configured) if configured else None),
            args.artifact,
        )
        if args.json:
            print(json.dumps([asdict(check) for check in checks], indent=2))
        else:
            for check in checks:
                print(f"{check.name} [{check.status}] {check.detail}")
        return 2 if any(check.status == "error" for check in checks) else 0
    else:
        manifest = read_manifest(
            args.artifact,
            verify_key=args.verify_key,
            require_signature=args.require_signature,
        )
        if args.command == "report":
            print((args.artifact / "REPORT.md").read_text(encoding="utf-8"), end="")
        else:
            print(json.dumps(manifest, indent=2))
    return 0


def _import(args: argparse.Namespace, path: Path) -> ImportedLogs:
    label_map = None
    if args.label_map is not None:
        label_map = json.loads(args.label_map.read_text(encoding="utf-8"))
        if not isinstance(label_map, dict):
            raise ValueError("Use a JSON object for --label-map.")
    logs = load_logs(
        path,
        format=args.format,
        strict=not args.lenient,
        input_field=args.input_field,
        output_field=args.output_field,
        step_field=args.step_field,
        step_key=args.step_key,
        ignore_system_prompt=args.ignore_system_prompt,
        exact_system_prompt=args.exact_system_prompt,
        case_insensitive=args.case_insensitive,
        label_map=label_map,
        redactors=getattr(args, "redact", ()),
        max_labels=getattr(args, "max_labels", 500),
        max_median_label_length=getattr(args, "max_median_label_length", 60),
        show_examples=getattr(args, "show_examples", False),
    )
    print(
        f"stepdown: Imported {len(logs.groups):,} group{'s' * (len(logs.groups) != 1)} "
        f"from {logs.rows_read:,} rows.",
        file=sys.stderr,
    )
    if skipped := sum(logs.dropped.values()):
        reasons = ", ".join(f"{key.replace('_', ' ')} {n:,}" for key, n in logs.dropped.items())
        print(f"stepdown: Skipped {skipped:,} rows: {reasons}.", file=sys.stderr)
    for warning in logs.warnings:
        print(f"stepdown: {warning}", file=sys.stderr)
    return logs


def _native(path: Path) -> bool:
    """Whether to read the file as a Stepdown log rather than as an export."""
    with path.open("rb") as stream:
        for line in stream:
            if line.strip():
                try:
                    row = json.loads(line.decode("utf-8-sig"))
                except (ValueError, RecursionError):
                    return True  # The log reader names the bad line precisely.
                return isinstance(row, dict) and all(
                    isinstance(row.get(key), str) for key in ("input", "output")
                )
    return True


def _records(args: argparse.Namespace, path: Path) -> list[Record]:
    """Read one task from a Stepdown log or from any export that `audit` reads."""
    if not path.is_file():
        what = "is a folder" if path.is_dir() else "does not exist"
        raise FileNotFoundError(f"Log file {what}: {path}. Supply the path of a log or export.")
    changed = any(
        getattr(args, key)
        for key in (
            "input_field",
            "output_field",
            "step_field",
            "step_key",
            "ignore_system_prompt",
            "exact_system_prompt",
            "case_insensitive",
            "label_map",
            "lenient",
        )
    )
    plain = args.format in ("auto", "native") and not changed
    if path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
        if not plain:
            raise ValueError("Export options do not apply to a Stepdown SQLite log.")
        return list(open_store(path, read_only=True))
    if plain and args.task is None and path.suffix.lower() == ".jsonl" and _native(path):
        return list(open_store(path))
    logs = _import(args, path)
    if args.task is not None:
        if args.task not in logs.groups:
            raise ValueError(f"No task {args.task!r}. Found: {_tasks(logs)}.")
        return logs.groups[args.task]
    if len(logs.groups) > 1:
        raise ValueError(
            f"The export holds {len(logs.groups):,} tasks: {_tasks(logs)}. Pick one with --task, "
            "or pass --ignore-system-prompt if they are the same task."
        )
    return next(iter(logs.groups.values()))


def _tasks(logs: ImportedLogs) -> str:
    ordered = sorted(logs.groups.items(), key=lambda item: -len(item[1]))
    shown = ", ".join(f"{name} ({len(rows):,} rows)" for name, rows in ordered[:5])
    return shown + (", ..." if len(ordered) > 5 else "")


def _outcome(report: CompileReport, args: argparse.Namespace, target: Path) -> str:
    """One line on what a compile achieved, and the next command."""
    bound = report.tiers["cheap"].upper_bound
    if not report.coverage or bound is None:
        return (
            "stepdown: Nothing was certified, so every request goes to your LLM. "
            f"To see why: stepdown why {shlex.quote(str(args.logs))}"
        )
    return (
        f"stepdown: {report.coverage:.1%} of requests like these are answered locally. At most "
        f"{bound:.2%} of those answers differ from your LLM, at {args.confidence:.0%} confidence. "
        f"Details: stepdown report {shlex.quote(str(target))}"
    )


def _audit(args: argparse.Namespace) -> None:
    if (args.teacher_cost_per_call is None) != (args.monthly_calls is None):
        raise ValueError("Pass both --teacher-cost-per-call and --monthly-calls, or neither.")
    if not args.logs.is_file():
        what = "is a folder" if args.logs.is_dir() else "does not exist"
        raise FileNotFoundError(f"Log file {what}: {args.logs}. Supply the export path.")
    source_hash = _digest(args.logs)
    logs = _import(args, args.logs)
    if _digest(args.logs) != source_hash:
        raise ValueError("The export changed during import. Audit a stable copy of the file.")
    try:
        errors = [float(value) for value in args.target_error.split(",")]
    except ValueError as exc:
        raise ValueError(
            "Use comma-separated numbers for --target-error, such as 0.01,0.03."
        ) from exc
    write_audit(
        logs,
        source=args.logs,
        out=args.out,
        errors=errors,
        costs=AuditCosts(
            args.monthly_calls,
            args.teacher_cost_per_call,
            args.shadow_rate,
            args.local_cost_per_call,
        )
        if args.monthly_calls is not None
        else None,
        embedding_model=args.embedding_model,
        encoding_cache=args.encoding_cache,
        show_examples=args.show_examples,
        show_labels=args.show_labels,
        _source_hash=source_hash,
    )
    print(args.out / "report.md")


def _serve(args: argparse.Namespace) -> None:
    from .serve import RouteServer, local_entrypoint

    teacher = (
        local_entrypoint(args.fallback_entrypoint)
        if args.fallback_entrypoint is not None
        else _fallback(args.fallback_cmd, args.fallback_timeout)
    )
    compiled = load(
        args.artifact,
        fallback=teacher,
        verify_key=args.verify_key,
        require_signature=args.require_signature,
        allow_custom_encoder=args.allow_custom_encoder,
    )
    if args.fallback_entrypoint is not None:
        compiled.configure_fallback(timeout=args.fallback_timeout)
    with RouteServer(
        (args.host, args.port),
        compiled,
        args.max_request_bytes,
        token=os.getenv("STEPDOWN_SERVE_TOKEN"),
    ) as server:
        print(f"Stepdown listening on {server.server_name}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
