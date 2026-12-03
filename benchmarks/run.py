#!/usr/bin/env python3
"""Run from repo root. Label or local-weights teachers only; paid provider runs are disabled."""

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import random
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stepdown as sd  # noqa: E402 -- source-checkout CLI bootstrap
from benchmarks.baselines import Baselines  # noqa: E402 -- source-checkout CLI bootstrap
from benchmarks.datasets import load  # noqa: E402 -- source-checkout CLI bootstrap
from benchmarks.hardware import machine, row_fields  # noqa: E402
from benchmarks.metrics import measure  # noqa: E402 -- source-checkout CLI bootstrap
from benchmarks.reporting import write  # noqa: E402 -- source-checkout CLI bootstrap
from benchmarks.scoring import excluded_metadata, row_exclusion, unseen_partition  # noqa: E402
from benchmarks.teachers import LabelTeacher  # noqa: E402 -- source-checkout CLI bootstrap


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--dataset",
        choices=[
            "banking77",
            "clinc150",
            "ag_news",
            "sms_spam",
            "uci_sentiment",
            "uci_products",
            "support_bitext",
            "goemotions",
            "smoke",
        ],
        default="banking77",
    )
    p.add_argument("--teacher", choices=["label", "local", "anthropic", "openai"], default="label")
    p.add_argument(
        "--teacher-model",
        default=None,
        help="Local model repository ID; must match the pinned manifest",
    )
    p.add_argument("--local-model-dir", type=Path)
    p.add_argument("--local-model-manifest", type=Path)
    p.add_argument("--teacher-quality-report", type=Path)
    p.add_argument("--embedding-model", default=os.getenv("STEPDOWN_EMBEDDING_MODEL", ""))
    p.add_argument("--encoding-cache", type=Path, help="Exact ordered-batch cache from core PR #27")
    p.add_argument(
        "--stable-log-order",
        action="store_true",
        help="Keep source log order across seeds; internal core splits remain seeded",
    )
    p.add_argument("--raw-root", type=Path)
    p.add_argument(
        "--methods", default="all", help="Comma-separated methods or all; scale study uses stepdown"
    )
    p.add_argument("--train-limit", type=int, help="Seeded pilot subset; recorded in metadata")
    p.add_argument("--test-limit", type=int, help="Seeded pilot subset; recorded in metadata")
    p.add_argument("--max-local-labels", type=int, default=1000)
    p.add_argument("--max-input-tokens", type=int, default=4096)
    p.add_argument("--sizes", default="500,1000,3000,10000,all")
    p.add_argument("--epsilons", default="0.005,0.01,0.03")
    p.add_argument("--delta", type=float, default=0.05)
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--shadow-rate", type=float, default=0.02)
    p.add_argument(
        "--cost-teacher",
        type=float,
        default=None,
        help="Optional deployment USD per call; local default 0, label illustrative 0.002",
    )
    p.add_argument("--out")
    p.add_argument("--run-id", default=time.strftime("%Y%m%d-%H%M%S", time.gmtime()))
    p.add_argument("--yes", action="store_true")
    p.add_argument("--plan-only", action="store_true")
    p.add_argument("--smoke", action="store_true")
    p.add_argument(
        "--resume", action="store_true", help="Resume fingerprint-matched config checkpoints"
    )
    p.add_argument("--scenarios", default="all", help="Comma-separated scenarios or all")
    return p


def scenarios(train, test, labels, seed, dataset):
    yield "iid", train, test
    restricted, unseen, retained = unseen_partition(train, labels, seed)
    if retained >= 2:
        yield "unseen-class", restricted, [p for p in test if p[1] in unseen]
    yield "subset-to-full", restricted, test
    if dataset == "clinc150":
        yield (
            "clinc-oos",
            [p for p in train if p[1] != "oos"],
            [p for p in test if p[1] == "oos"],
        )


def paid_labels(args, train, test, labels):
    """Live provider runs and paid-run planning are disabled in this harness."""
    raise PermissionError("Provider runs and paid-run plans are disabled; use --smoke")


def local_labels(args, train, test, labels):
    """Label only requested training samples plus the held-out pilot, on-device."""
    from benchmarks.teachers.local import LocalTeacher, default_model_dir

    required = {text for text, _ in test}
    requested = args.sizes.split(",")
    for seed in map(int, args.seeds.split(",")):
        for _, pool, _ in scenarios(train, test, labels, seed, args.dataset):
            pool = list(pool)
            random.Random(seed).shuffle(pool)
            count = len(pool) if "all" in requested else min(len(pool), max(map(int, requested)))
            required.update(text for text, _ in pool[:count])
    texts = sorted(required)
    repeats = random.Random(431).sample(texts, max(1, math.ceil(len(texts) * 0.02)))
    count = len(texts) + 2 * len(repeats)
    if count > args.max_local_labels or args.max_local_labels < 1:
        raise ValueError(
            f"Local run needs {count} labels including repeats; limit {args.max_local_labels}. "
            "Use explicit pilot limits or increase --max-local-labels"
        )
    spec = json.loads(args.local_model_manifest.read_text()) if args.local_model_manifest else None
    teacher = LocalTeacher(
        labels,
        args.local_model_dir or default_model_dir(ROOT, spec),
        ROOT / "data/teacher_cache/local",
        model_id=args.teacher_model,
        max_input_tokens=args.max_input_tokens,
        spec=spec,
    )
    if len(texts) > 1000:
        check_teacher_quality(args.teacher_quality_report, teacher, args.dataset)
    print(
        f"Local model: {teacher.model_id}; {count} label calls including repeats; API $0",
        flush=True,
    )
    output = teacher.label(texts, labels)
    first = teacher.label(repeats, labels, slot="repeat-1")
    second = teacher.label(repeats, labels, slot="repeat-2")
    consistency = {
        "disagreement": sum(a != b for a, b in zip(first, second)) / len(repeats),
        "sample_count": len(repeats),
        "repeat_calls": 2 * len(repeats),
        "note": (
            "independent repeated local inference, greedy constrained decoding; "
            "not sampling variance"
        ),
    }
    return teacher, dict(zip(texts, output)), consistency, teacher.provenance()


def check_teacher_quality(path, teacher, dataset):
    if path is None:
        raise ValueError(
            "Large local run requires --teacher-quality-report: >=1000 test rows, accuracy >=80%"
        )
    report = json.loads(Path(path).read_text())
    if not (
        report.get("dataset") == dataset
        and report.get("n_test", 0) >= 1000
        and report.get("accuracy", 0) >= 0.8
        and report.get("teacher_model") == teacher.model_id
        and report.get("prompt_hash") == teacher.prompt_hash
    ):
        raise ValueError(
            "Local teacher quality gate failed: need matching model/prompt/dataset, "
            ">=1000 rows, >=80% accuracy"
        )


def main(argv=None):
    args = parser().parse_args(argv)
    if args.dataset == "goemotions":
        raise ValueError(
            "GoEmotions: multi-label not supported yet; excluded from scored benchmarks"
        )
    if args.teacher not in {"label", "local"}:
        raise PermissionError(
            "Provider runs are disabled: only LabelTeacher or local weights; "
            "cloud providers are mock-only"
        )
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.run_id):
        raise ValueError("run-id must be a simple filename")
    if args.smoke:
        if args.teacher != "label":
            raise ValueError("--smoke is offline LabelTeacher only")
        args.embedding_model = ""
        args.dataset, args.sizes, args.epsilons, args.seeds = (
            "smoke",
            "1800",
            "0.03",
            "0,1,2",
        )
    if not 0 < args.delta < 1 or not 0 <= args.shadow_rate <= 1:
        raise ValueError("Invalid delta/shadow-rate")
    if args.cost_teacher is None:
        args.cost_teacher = 0.0 if args.teacher == "local" else 0.002
    if not math.isfinite(args.cost_teacher) or args.cost_teacher < 0:
        raise ValueError("cost-teacher must be finite and nonnegative")
    if any(value is not None and value < 1 for value in (args.train_limit, args.test_limit)):
        raise ValueError("Pilot limits must be positive")
    epsilons = [float(x) for x in args.epsilons.split(",")]
    seeds = [int(x) for x in args.seeds.split(",")]
    if not seeds or len(seeds) != len(set(seeds)) or any(not 0 < e < 1 for e in epsilons):
        raise ValueError("Unique seeds and epsilon in (0,1) required")
    sizes = [x if x == "all" else int(x) for x in args.sizes.split(",")]
    if any(x != "all" and x < 2 for x in sizes):
        raise ValueError("Logged sizes must be at least 2")
    out = Path(args.out or ROOT / "results" / args.run_id).resolve()
    raw = (args.raw_root or ROOT / "results/raw") / args.run_id
    if out == raw.resolve() or raw.resolve() in out.parents:
        raise ValueError("Aggregate output must be outside results/raw/")
    if out.exists() and any(out.iterdir()) and not (args.plan_only or args.resume):
        raise ValueError("Output directory already contains results; choose a fresh --out")
    train, test, labels = load(args.dataset)
    source_counts = {"train": len(train), "test": len(test)}
    if args.train_limit is not None:
        train = train[: args.train_limit]
    if args.test_limit is not None:
        test = test[: args.test_limit]
    provenance = {"kind": "dataset-labels", "api_cost_usd": 0.0}
    if args.teacher == "label":
        teacher = LabelTeacher(train + test)
        lookup = dict(
            zip(
                [x for x, _ in train + test],
                teacher.label([x for x, _ in train + test], labels),
            )
        )
        consistency = {
            "disagreement": 0.0,
            "sample_count": 0,
            "note": "deterministic label teacher; dev only",
        }
        if args.plan_only:
            print("Free label teacher; no paid run plan required")
            return 0
    else:
        if args.plan_only:
            print("Local weights use $0 API spend; no paid plans are created")
            return 0
        teacher, lookup, consistency, provenance = local_labels(args, train, test, labels)
    fallback = (
        lookup.__getitem__
    )  # local frozen teacher answers, never live API calls during evaluation
    hardware = machine()
    providers = []
    methods = ("teacher-only", "small-model", "naive-0.9", "semantic-cache", "stepdown")
    if args.methods != "all":
        selected = args.methods.split(",")
        if not selected or set(selected) - set(methods):
            raise ValueError("Unknown benchmark method")
        methods = tuple(selected)
    fingerprint_args = {k: str(v) for k, v in vars(args).items() if k not in {"resume", "out"}}
    core_hash = hashlib.sha256(
        b"".join(p.read_bytes() for p in sorted(Path(sd.__file__).parent.rglob("*.py")))
    ).hexdigest()
    benchmark_hash = hashlib.sha256(
        b"".join(p.read_bytes() for p in sorted(Path(__file__).parent.rglob("*.py")))
    ).hexdigest()
    embedding_hashes = {}
    if args.embedding_model:
        for filename in ("model.onnx", "tokenizer.json"):
            path = Path(args.embedding_model) / filename
            embedding_hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
    fingerprint = hashlib.sha256(
        json.dumps(
            [fingerprint_args, core_hash, benchmark_hash, embedding_hashes, train, test, hardware],
            sort_keys=True,
        ).encode()
    ).hexdigest()
    checkpoints = raw / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    identity = checkpoints / "identity.json"
    if identity.exists() and json.loads(identity.read_text())["fingerprint"] != fingerprint:
        raise ValueError("Resume fingerprint differs: arguments, corpus or core changed")
    atomic_json(identity, {"fingerprint": fingerprint, "hardware": hardware})
    rows = []
    certification_units = set()
    raw.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stepdown-bench-") as scratch:
        for seed in seeds:
            for scenario, pool, heldout in scenarios(train, test, labels, seed, args.dataset):
                if args.scenarios != "all" and scenario not in args.scenarios.split(","):
                    continue
                if not pool or not heldout:
                    continue
                pool = list(pool)
                if not args.stable_log_order:
                    random.Random(seed).shuffle(pool)
                effective_sizes = sorted(
                    {len(pool) if x == "all" else min(x, len(pool)) for x in sizes}
                )
                for size in effective_sizes:
                    logged = [(x, fallback(x)) for x, _ in pool[:size]]
                    baseline = Baselines(logged, seed) if methods != ("stepdown",) else None
                    for epsilon in epsilons:
                        name = f"{scenario}-{size}-{epsilon}-{seed}"
                        checkpoint = checkpoints / (name + ".json")
                        if args.resume and checkpoint.exists():
                            saved = json.loads(checkpoint.read_text())
                            rows.extend(saved)
                            certification_units.update(
                                r["certification_unit"]
                                for r in saved
                                if r.get("certification_unit")
                            )
                            print(f"Resumed {name}", flush=True)
                            continue
                        config_start = len(rows)
                        print(f"Starting {args.dataset} {name}", flush=True)
                        step = sd.Step(
                            name=name,
                            fn=fallback,
                            store=str(Path(scratch) / (name + ".jsonl")),
                        )
                        step.record(logged)
                        started = time.perf_counter()
                        cache_options = (
                            {"encoding_cache": args.encoding_cache} if args.encoding_cache else {}
                        )
                        compiled = step.compile(
                            target_error=epsilon,
                            confidence=1 - args.delta,
                            calib_fraction=0.3,
                            shadow_rate=0.0,
                            seed=seed,
                            embedding_model=args.embedding_model,
                            **cache_options,
                        )
                        compile_seconds = time.perf_counter() - started
                        # Read diagnostics only; no encoder behavior is patched.
                        encoder = getattr(getattr(compiled, "_model", None), "encoder", None)
                        providers = encoder._session.get_providers() if encoder is not None else []
                        hardware_fields = row_fields(hardware, providers)
                        certification_unit = getattr(
                            compiled.report, "certification_unit", "normalized_input"
                        )
                        certification_units.add(certification_unit)
                        artifact = Path(scratch) / name
                        compiled.save(str(artifact))
                        artifact_bytes = sum(
                            p.stat().st_size for p in artifact.rglob("*") if p.is_file()
                        )
                        # Portable encoder copies are measured, then released per config.
                        # Keeping hundreds until the whole matrix ends would consume tens of GB.
                        shutil.rmtree(artifact)
                        (raw / (name + "-compile-report.json")).write_text(
                            json.dumps(
                                dict(
                                    compiled.report.to_dict(),
                                    hardware=hardware,
                                    onnxruntime_providers=providers,
                                ),
                                indent=2,
                                default=str,
                            )
                        )
                        # sd.evaluate is checked independently against the frozen held-out teacher.
                        evaluation_api = sd.evaluate(
                            compiled,
                            [(x, fallback(x)) for x, _ in heldout],
                            cost_teacher=args.cost_teacher,
                            cost_cheap=0.0,
                        )
                        (raw / (name + "-core-eval.json")).write_text(
                            json.dumps(
                                dict(
                                    evaluation_api.to_dict()
                                    if hasattr(evaluation_api, "to_dict")
                                    else vars(evaluation_api),
                                    hardware=hardware,
                                    onnxruntime_providers=providers,
                                ),
                                default=str,
                            )
                        )
                        for method in methods:
                            records = []
                            for text, truth in heldout:
                                if method == "stepdown":
                                    res = compiled.route(text)
                                    answer, tier, elapsed = (
                                        res.answer,
                                        res.tier,
                                        res.latency_ms,
                                    )
                                    # Use the merged core's public route identifiers.
                                    if tier not in {
                                        "model",
                                        "code",
                                        "fallback",
                                    }:
                                        raise TypeError(
                                            "Unknown route.tier; expected code/model/fallback"
                                        )
                                else:
                                    answer, tier, elapsed = baseline.route(text, method, fallback)
                                records.append(
                                    {
                                        "input": text,
                                        "truth": truth,
                                        "teacher": fallback(text),
                                        "answer": answer,
                                        "tier": tier,
                                        "latency_ms": elapsed,
                                        **hardware_fields,
                                    }
                                )
                            (raw / f"{name}-{method}.jsonl").write_text(
                                "".join(json.dumps(r) + "\n" for r in records)
                            )
                            metrics = measure(
                                records,
                                epsilon,
                                args.delta,
                                args.shadow_rate if method == "stepdown" else 0.0,
                                args.cost_teacher,
                            )
                            rows.append(
                                dict(
                                    dataset=args.dataset,
                                    teacher=teacher.model_id,
                                    teacher_kind=provenance.get("kind", "local-open-weights"),
                                    api_cost_usd=0.0,
                                    implementation="core",
                                    scenario=scenario,
                                    retained_training_classes=len({y for _, y in logged}),
                                    size=size,
                                    epsilon=epsilon,
                                    seed=seed,
                                    method=method,
                                    **hardware_fields,
                                    compile_seconds=compile_seconds
                                    if method == "stepdown"
                                    else None,
                                    calibration_cheap_ucb=compiled.report.tiers["cheap"].upper_bound
                                    if method == "stepdown"
                                    else None,
                                    calibration_count=compiled.report.certification_records
                                    if method == "stepdown"
                                    else None,
                                    certification_unit=certification_unit
                                    if method == "stepdown"
                                    else None,
                                    calibration_groups=compiled.report.certification_records
                                    if method == "stepdown"
                                    and certification_unit == "normalized_input"
                                    else None,
                                    artifact_bytes=artifact_bytes if method == "stepdown" else None,
                                    teacher_self_inconsistency=consistency["disagreement"],
                                    **metrics,
                                )
                            )
                        atomic_json(checkpoint, rows[config_start:])
                        if os.getenv("STEPDOWN_STATUS_FILE"):
                            with Path(os.environ["STEPDOWN_STATUS_FILE"]).open("a") as status_file:
                                status_file.write(
                                    time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                                    + f" stage {os.getenv('STEPDOWN_STAGE', 'probe')} "
                                    + f"completed {args.dataset} {name}; "
                                    + f"coverage={rows[-1]['coverage']:.4f}\n"
                                )
                        print(
                            f"Finished {args.dataset} {name}: "
                            f"compile={compile_seconds:.2f}s coverage="
                            f"{rows[-1]['coverage']:.4f}",
                            flush=True,
                        )
    if not rows:
        raise ValueError("No configurations selected")
    failures = stress_failures(rows)
    if args.smoke and not any(
        r["coverage"] > 0 for r in rows if r["method"] == "stepdown" and r["scenario"] == "iid"
    ):
        raise RuntimeError("Smoke did not certify a local answer")
    metadata = {
        "hardware": hardware,
        "onnxruntime_providers": sorted({r["onnxruntime_provider"] for r in rows}),
        "log_order": "stable source order; internal core split seeded"
        if args.stable_log_order
        else "outer seeded shuffle",
        "encoding_cache_scope": "exact ordered compile batches; runtime routing is uncached"
        if args.encoding_cache
        else "disabled",
        "embedding_sha256": embedding_hashes,
        "benchmark_source_sha256": benchmark_hash,
        "stress_failures": failures,
        "scenario_exclusions": excluded_metadata(train, labels, seeds),
        "dataset": args.dataset,
        "evaluation_population": (
            "Official full CLINC split includes OOS class-prior shift; not strict IID"
            if args.dataset == "clinc150"
            else "Official held-out split; IID is an assumption"
        ),
        "teacher": teacher.model_id,
        "run_id": args.run_id,
        "implementation": "core",
        "headline_eligible": False,  # Local pilot is not release evidence.
        "teacher_provenance": provenance,
        "teacher_kind": "local-open-weights" if args.teacher == "local" else "dataset-labels",
        "pilot": args.train_limit is not None or args.test_limit is not None,
        "source_split_counts": source_counts,
        "evaluated_split_counts": {"train": len(train), "test": len(test)},
        "api_cost_usd": 0.0,
        "stepdown_version": sd.__version__,
        "core_commit": os.getenv("STEPDOWN_CORE_COMMIT", "not-recorded"),
        "core_source_sha256": hashlib.sha256(
            b"".join(
                path.relative_to(Path(sd.__file__).parent).as_posix().encode()
                + b"\0"
                + path.read_bytes()
                for path in sorted(Path(sd.__file__).parent.rglob("*.py"))
            )
        ).hexdigest(),
        "cost_scope": (
            "API dollars only; local hardware/electricity/time excluded. "
            "No inferred paid-model savings."
        ),
        "args": {
            key: str(value) if isinstance(value, Path) else value
            for key, value in vars(args).items()
        },
        "self_consistency": consistency,
        "shadow_cost": (
            "expected deployment model; runtime shadow disabled for fixed offline evaluation"
        ),
        "latency": "offline frozen-teacher lookup; not API latency",
        "certification_units": sorted(certification_units),
        "guarantee_scope": (
            "independent same-distribution requests; correlated retries or sessions are not covered"
            if certification_units == {"request"}
            else (
                "independent normalized-input groups, equally weighted; "
                "not arbitrary request frequencies"
            )
        ),
        "python_version": platform.python_version(),
        "dependency_versions": {
            name: importlib.metadata.version(name)
            for name in ("numpy", "scipy", "scikit-learn", "matplotlib")
        },
        "semantic_cache": "TF-IDF cosine proxy, fixed 0.9 threshold; no embedding claim",
        "corpus_sha256": hashlib.sha256(json.dumps(train + test).encode()).hexdigest(),
    }
    if args.teacher == "local":
        metadata["teacher_provenance"] = teacher.provenance()
        metadata["self_consistency"] = consistency
    write(rows, out, metadata)
    print(
        f"{len(rows)} rows written to {out}; implementation={metadata['implementation']}; "
        f"headline_eligible={metadata['headline_eligible']}"
    )
    if failures:
        print("FAILED stress guard: " + "; ".join(failures), file=sys.stderr)
        return 2
    return 0


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2))
    os.replace(temporary, path)


def stress_failures(rows):
    return [
        f"{r['scenario']} seed={r['seed']} logs={r['size']} "
        f"epsilon={r['epsilon']}: fallback={1 - r['coverage']:.4%} <95%"
        for r in rows
        if r["method"] == "stepdown"
        and not row_exclusion(r)
        and r["scenario"] in {"unseen-class", "clinc-oos"}
        and r["coverage"] > 0.05 + 1e-12
    ]


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (PermissionError, ValueError, ImportError, RuntimeError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        raise SystemExit(2)
