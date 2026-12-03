"""Full-size, resumable Gemini Free Tier teacher study. No paid provider path."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import stepdown as sd
from benchmarks.datasets import load
from benchmarks.hardware import machine, row_fields
from benchmarks.metrics import measure
from benchmarks.scoring import unseen_partition
from benchmarks.teachers.gemini import FREE_MODELS, MODEL, GeminiTeacher, StopRun, digest

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ("banking77", "clinc150")


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def public_result(value):
    """Keep reproducibility metadata without host identifiers or batch latency."""
    if isinstance(value, dict):
        return {
            key: public_result(item)
            for key, item in value.items()
            if key not in {"hostname", "machine_id", "machine"} and not key.startswith("latency_")
        }
    if isinstance(value, list):
        return [public_result(item) for item in value]
    return value


def public_atomic(path, value):
    atomic(path, public_result(value))


def mean(group, key, total_seeds=3):
    values = [r.get(key) for r in group if r.get(key) is not None]
    if not values:
        return "undefined / N/A"
    sd_value = statistics.stdev(values) if len(values) > 1 else 0
    count = f" ({len(values)} of {total_seeds} seeds)" if len(values) < total_seeds else ""
    return f"{statistics.mean(values):.2%} ± {sd_value:.2%}{count}"


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hash():
    files = list((ROOT / "src/stepdown").rglob("*.py")) + [
        Path(__file__),
        ROOT / "benchmarks/teachers/gemini.py",
        ROOT / "benchmarks/datasets/__init__.py",
        ROOT / "benchmarks/scoring.py",
        ROOT / "benchmarks/metrics.py",
        ROOT / "benchmarks/hardware.py",
        ROOT / "benchmarks/gemini_migrate.py",
    ]
    return digest([(str(p.relative_to(ROOT)), file_hash(p)) for p in sorted(files)])


def status(args, phase, teachers, reason=None, resume_at=None):
    public_atomic(
        args.out / "status.json",
        dict(
            phase=phase,
            model=args.teacher_model,
            api_cost_usd=0,
            updated_at=time.time(),
            reason=reason,
            resume_at=resume_at,
            datasets={name: t.progress() for name, t in teachers.items()},
        ),
    )
    (args.state / "STATUS.txt").write_text(
        f"{phase}\nmodel={args.teacher_model}; API $0\n{reason or ''}\nresume_at={resume_at}\n"
    )
    print(f"{phase}" + (f": {reason}" if reason else ""), flush=True)


def cases(train, test, labels, lookup, seed):
    yield "iid", train, test, []
    restricted, held, _ = unseen_partition(train, labels, seed)
    # The withheld class must be absent from BOTH truth and the teacher's training answers.
    # Otherwise a teacher mistake can reintroduce a nominally "unseen" class.
    restricted = [(x, y) for x, y in restricted if lookup[x] not in held]
    yield "unseen-class", restricted, [(x, y) for x, y in test if y in held], sorted(held)


def evaluate(args, dataset, data, teacher, manifest):
    train, test, labels = data
    lookup = dict(
        zip(
            [x for x, _ in train + test],
            teacher.label([x for x, _ in train + test], labels),
            strict=True,
        )
    )
    hardware = manifest["hardware"]
    identity = digest([manifest, dataset, teacher.progress()["model_version"]])
    for seed in range(3):
        for scenario, pool, heldout, held in cases(train, test, labels, lookup, seed):
            logged = [(x, lookup[x]) for x, _ in pool]
            for epsilon in (0.01, 0.03):
                path = args.out / dataset / f"{scenario}-{seed}-{epsilon}.json"
                if path.exists():
                    if json.loads(path.read_text())["identity"] != identity:
                        raise StopRun("Evaluation checkpoint identity changed")
                    continue
                start = time.perf_counter()
                common = dict(
                    identity=identity,
                    dataset=dataset,
                    scenario=scenario,
                    seed=seed,
                    epsilon=epsilon,
                    size=len(logged),
                    held_out_classes=held,
                    retained_training_classes=len({y for _, y in logged}),
                    teacher_model=args.teacher_model,
                    teacher_model_version=teacher.progress()["model_version"],
                    teacher_prompt_hash=teacher.prompt_hash,
                    hardware=hardware,
                    api_cost_usd=0,
                    source_sha256=manifest["source_sha256"],
                )
                if len({y for _, y in logged}) < 2:
                    public_atomic(
                        path,
                        dict(
                            common,
                            status="N/A: fewer than two teacher training classes",
                            onnxruntime_provider="not-used",
                            coverage=None,
                            teacher_error=sum(lookup[x] != y for x, y in heldout) / len(heldout),
                        ),
                    )
                    continue
                policy = sd.compile_step(
                    f"gemini-{dataset}-{scenario}",
                    logged,
                    fallback=lookup.__getitem__,
                    target_error=epsilon,
                    confidence=0.95,
                    calib_fraction=0.3,
                    shadow_rate=0,
                    seed=seed,
                    embedding_model=args.embedding_model,
                    encoding_cache=args.encoding_cache,
                )
                compile_seconds = time.perf_counter() - start
                answers = policy.route_batch([x for x, _ in heldout])
                records = [
                    dict(
                        answer=a.answer,
                        tier=a.tier,
                        latency_ms=a.latency_ms,
                        teacher=lookup[x],
                        truth=y,
                    )
                    for a, (x, y) in zip(answers, heldout, strict=True)
                ]
                metrics = measure(records, epsilon, 0.05, 0, 0)
                accepted = [r for r in records if r["tier"] != "fallback"]
                encoder = getattr(getattr(policy, "_model", None), "encoder", None)
                providers = encoder._session.get_providers() if encoder else []
                row = dict(
                    common,
                    status="complete",
                    **metrics,
                    cheap_error_truth=(
                        sum(r["answer"] != r["truth"] for r in accepted) / len(accepted)
                        if accepted
                        else None
                    ),
                    unseen_fallback=(
                        1 - metrics["coverage"] if scenario == "unseen-class" else None
                    ),
                    compile_seconds=compile_seconds,
                    wall_seconds=time.perf_counter() - start,
                    thresholds=policy.report.thresholds,
                    **row_fields(hardware, providers),
                )
                public_atomic(path, row)
                print(
                    f"EVALUATED {dataset} {scenario} seed={seed} epsilon={epsilon} "
                    f"coverage={metrics['coverage']:.2%}",
                    flush=True,
                )


def summarize(args, manifest, teachers):
    rows = [
        json.loads(p.read_text()) for name in DATASETS for p in (args.out / name).glob("*.json")
    ]
    if len(rows) != 24:
        raise StopRun("Refuse to publish an incomplete 24-configuration study")
    groups = defaultdict(list)
    for row in rows:
        groups[row["dataset"], row["scenario"], row["epsilon"]].append(row)
    lines = [
        "# Gemini real-teacher benchmark",
        "",
        f"CPU: {manifest['hardware']['cpu']}; "
        f"GPU: {manifest['hardware']['gpu']}. ONNX: CPUExecutionProvider.",
        "",
        f"Teacher: **{args.teacher_model}**, standard generateContent on a "
        f"user-confirmed Free Tier project with billing disabled. API "
        f"spend $0. Model revisions and prompt hashes are recorded per dataset.",
        f"Training scope: {manifest.get('training_scope', 'full')}; "
        "targets 1%/3%; seeds 0/1/2; delta 5%; "
        f"test scope: {manifest.get('test_scope', 'full')}; "
        "15 threads on one machine. Ground-truth labels are not used "
        "as teacher answers.",
        "Coverage and disagreement refer to cheap accepted answers. "
        "True-label error is shown for accepted answers and for the "
        "complete system, including frozen teacher fallbacks. Zero "
        "acceptance has undefined conditional error. Conditional means state the number "
        "of contributing seeds when fewer than three have defined error.",
        "Unseen-class pools exclude withheld classes from both "
        "dataset truth and Gemini training outputs. Fallback uses "
        "cached Gemini answers. CLINC150 official test includes "
        "OOS-prior shift and is not strict IID.",
        f"Teacher requests group at most {args.batch_size} inputs per standard "
        "request, with separate train/test batches. These are "
        "measurements against a frozen batched-reference teacher, not "
        "a guarantee for fresh independently sampled API calls. No "
        "Batch API, paid tools, paid server-side caching, "
        "label-teacher substitution or model fallback is used.",
        "",
        "| Dataset | Scenario | Target | Seeds | Coverage | Error vs "
        "Gemini (accepted) | True-label error (accepted) | True-label "
        "error (system) | Gemini error vs truth | Unseen fallback |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for (dataset, scenario, epsilon), group in sorted(groups.items()):
        valid = [r for r in group if r["status"] == "complete"]
        values = [
            mean(valid, k)
            for k in (
                "coverage",
                "cheap_disagreement",
                "cheap_error_truth",
                "error_truth",
                "teacher_error",
                "unseen_fallback",
            )
        ]
        lines.append(
            f"| {dataset} | {scenario} | {epsilon:.0%} | {len(valid)}/3 | "
            + " | ".join(values)
            + " |"
        )
    failures = [
        r for r in rows if r.get("unseen_fallback") is not None and r["unseen_fallback"] < 0.95
    ]
    lines += [
        "",
        f"Unseen-class fallback below 95%: **{len(failures)} "
        f"seed/configuration cells**. This is an empirical shift "
        f"diagnostic, not a certified guarantee.",
        "",
        "Per-seed JSON files retain all measurements, source "
        "identity, hardware, active ONNX provider and thresholds. "
        "Local request/response journals and text caches remain under "
        "ignored data/, never in this PR.",
    ]
    for row in failures:
        lines.append(
            f"- {row['dataset']}, seed {row['seed']}, target "
            f"{row['epsilon']:.0%}: fallback {row['unseen_fallback']:.2%}."
        )
    (args.out / "summary.md").write_text("\n".join(lines) + "\n")
    public_atomic(
        args.out / "summary.json",
        dict(
            manifest=manifest,
            teacher_provenance={n: t.progress() for n, t in teachers.items()},
            rows=rows,
            unseen_guard_failures=len(failures),
        ),
    )


def publish(args):
    repo = args.publish_repo

    def git(*command):
        return subprocess.check_output(["git", "-C", str(repo), *command], text=True).strip()

    if git("branch", "--show-current") != "benchmarks/gemini-free-teacher":
        raise StopRun("Results complete; publication checkout is on a different branch")
    staged = git("diff", "--cached", "--name-only").splitlines()
    if any(not p.startswith("results/real-teacher/") for p in staged):
        raise StopRun("Publication has unrelated staged files; leave them untouched")
    # Also sanitize diagnostics produced outside this runner before publication.
    for path in (repo / "results/real-teacher").rglob("*.json"):
        public_atomic(path, json.loads(path.read_text()))
    git("add", "results/real-teacher")
    secret = os.environ.get("GEMINI_API_KEY", "").encode()
    for name in git("diff", "--cached", "--name-only").splitlines():
        if secret and secret in (repo / name).read_bytes():
            raise StopRun("Credential detected in results; publication blocked")
    if git("diff", "--cached", "--name-only"):
        git("commit", "-s", "-m", "Record free-tier Gemini real-teacher benchmark results")
    git("push", "origin", "HEAD:refs/heads/benchmarks/gemini-free-teacher")
    body = args.state / "pr-body.md"
    body.write_text(
        "Add a cached, resumable Gemini Flash teacher benchmark on Banking77 and CLINC150. "
        "Full size, targets 1%/3%, three seeds. Reports include coverage, accepted disagreement "
        "with the LLM, true-label errors, and unseen-class fallback.\n\n"
        "Free Tier project with billing disabled, API $0. SQLite "
        "journals prevent repeated successful "
        "requests and block ambiguous outcomes; 429s back off and "
        "daily limits pause until Pacific midnight. "
        "Billing/paid-tier responses stop the run. Raw responses and "
        "the API key are never committed.\n\n"
        "See results/real-teacher/summary.md for measured outcomes, limitations and failures. "
        "README.md, reviews/, core, packaging and CI are unchanged.\n"
    )
    existing = subprocess.run(
        [
            "gh",
            "pr",
            "list",
            "--repo",
            "getstepdown/stepdown",
            "--head",
            "benchmarks/gemini-free-teacher",
            "--state",
            "open",
            "--json",
            "url",
        ],
        capture_output=True,
        text=True,
    )
    if existing.returncode == 0 and json.loads(existing.stdout):
        return json.loads(existing.stdout)[0]["url"]
    completed = subprocess.run(
        [
            "gh",
            "pr",
            "create",
            "--repo",
            "getstepdown/stepdown",
            "--base",
            "main",
            "--head",
            "benchmarks/gemini-free-teacher",
            "--title",
            "Add $0 Gemini Flash real-teacher benchmarks",
            "--body-file",
            str(body),
        ],
        capture_output=True,
        text=True,
    )
    if completed.returncode:
        raise StopRun(
            "Results pushed; PR creation needs retry (provider response details suppressed)"
        )
    return completed.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--embedding-model", type=Path, required=True)
    parser.add_argument("--encoding-cache", type=Path, required=True)
    parser.add_argument("--state", type=Path, default=ROOT / "data/gemini-free")
    parser.add_argument("--out", type=Path, default=ROOT / "results/real-teacher")
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--train-limit", type=int, help="Optional logged-row prefix per dataset")
    parser.add_argument("--test-limit", type=int)
    parser.add_argument("--auto-scope-days", type=int, default=3)
    parser.add_argument("--teacher-model", choices=FREE_MODELS, default=MODEL)
    parser.add_argument("--free-tier-confirmed", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--once", action="store_true", help="Exit on a rate/quota pause instead of waiting"
    )
    parser.add_argument("--publish-repo", type=Path)
    args = parser.parse_args()
    if Path(sd.__file__).parent.resolve() != (ROOT / "src/stepdown").resolve():
        raise StopRun("Use PYTHONPATH=src:. to benchmark the pinned checkout")
    args.state.mkdir(parents=True, exist_ok=True, mode=0o700)
    args.out.mkdir(parents=True, exist_ok=True)
    proof = args.state / "free-confirmation.json"
    key = os.environ.get("GEMINI_API_KEY")
    if args.free_tier_confirmed:
        if not key:
            raise StopRun("GEMINI_API_KEY is missing")
        atomic(
            proof,
            dict(
                key_fingerprint=digest(key),
                confirmed_at=time.time(),
                source="Operator confirmed Free Tier with billing disabled",
            ),
        )
        os.chmod(proof, 0o600)
    confirmed = bool(
        key and proof.exists() and json.loads(proof.read_text())["key_fingerprint"] == digest(key)
    )
    hardware = machine()
    if not all(v == "15" for v in hardware["threads"].values()):
        raise StopRun("Set all benchmark thread limits to 15 before preparing or running")
    data = {name: load(name, data_dir=args.data_dir) for name in DATASETS}
    if args.train_limit is not None:
        if args.train_limit < 2:
            raise StopRun("Training prefix must contain at least two rows")
        data = {n: (d[0][: args.train_limit], d[1], d[2]) for n, d in data.items()}
    if args.test_limit is not None:
        if args.test_limit < 1:
            raise StopRun("Test prefix must contain at least one row")
        data = {n: (d[0], d[1][: args.test_limit], d[2]) for n, d in data.items()}
    manifest = dict(
        model=args.teacher_model,
        batch_size=args.batch_size,
        training_scope="full" if args.train_limit is None else f"prefix {args.train_limit}",
        test_scope="full" if args.test_limit is None else f"prefix {args.test_limit}",
        source_sha256=source_hash(),
        hardware=hardware,
        onnxruntime_provider="CPUExecutionProvider",
        versions={
            n: importlib.metadata.version(n)
            for n in ("numpy", "scipy", "scikit-learn", "onnxruntime", "tokenizers")
        },
        encoder_sha256={
            f: file_hash(args.embedding_model / f) for f in ("model.onnx", "tokenizer.json")
        },
        datasets={
            n: dict(
                train=len(d[0]), test=len(d[1]), train_sha256=digest(d[0]), test_sha256=digest(d[1])
            )
            for n, d in data.items()
        },
        api_cost_usd=0,
        teacher_billing_mode="user-confirmed-free-tier-billing-disabled",
        cache_migration=(
            json.loads((args.state / "migration.json").read_text())
            if (args.state / "migration.json").exists()
            else None
        ),
    )
    path = args.state / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise StopRun(
            "Study identity changed: machine, source, model, corpus or "
            "protocol; refuse to mix results"
        )
    atomic(path, manifest)
    public_atomic(args.out / "protocol.json", manifest)
    teachers = {}
    try:
        for name, (train, test, labels) in data.items():
            t = GeminiTeacher(
                labels, args.state / name, confirmed_free=confirmed, model_id=args.teacher_model
            )
            teachers[name] = t
            t.plan([x for x, _ in train], args.batch_size, partition="train")
            t.plan([x for x, _ in test], args.batch_size, partition="test")
        if args.prepare_only:
            status(args, "prepared", teachers)
            return 0
        for name, t in teachers.items():
            while True:
                try:
                    deadline = max(x.get("next_request_at", 0) for x in teachers.values())
                    if deadline > time.time():
                        raise StopRun("Waiting for shared project request/quota window", deadline)
                    status(args, "labeling-" + name, teachers)
                    if not t.advance():
                        break
                except StopRun as pause:
                    if pause.resume_at is None:
                        raise
                    status(
                        args, "paused-rate-or-daily-quota", teachers, str(pause), pause.resume_at
                    )
                    limits = t.get("observed_quota_limits", {})
                    daily = [
                        int(v)
                        for k, v in limits.items()
                        if "perday" in k.lower() or "per_day" in k.lower()
                    ]
                    remaining = sum(
                        x.db.execute(
                            "SELECT COUNT(*) FROM requests WHERE state='pending'"
                        ).fetchone()[0]
                        for x in teachers.values()
                    )
                    if (
                        args.train_limit is None
                        and daily
                        and min(daily) > 0
                        and remaining > args.auto_scope_days * min(daily)
                    ):
                        status(
                            args,
                            "scope-reduction-needed",
                            teachers,
                            f"Observed daily limit {min(daily)}; {remaining} requests remain",
                            pause.resume_at,
                        )
                        return 76
                    if args.once:
                        return 75
                    while time.time() < pause.resume_at:
                        time.sleep(min(60, max(0.1, pause.resume_at - time.time())))
            if source_hash() != manifest["source_sha256"]:
                raise StopRun(
                    "Source changed during collection; do not evaluate or publish mismatched code"
                )
            status(args, "evaluating-" + name, teachers)
            evaluate(args, name, data[name], t, manifest)
        summarize(args, manifest, teachers)
        status(args, "complete", teachers)
        if args.publish_repo:
            url = publish(args)
            atomic(
                args.out / "publication.json",
                dict(pr_url=url, model=args.teacher_model, api_cost_usd=0),
            )
            print(url, flush=True)
        return 0
    except StopRun as error:
        status(args, "stopped", teachers, str(error), error.resume_at)
        return 2
    except Exception as error:
        status(
            args,
            "stopped",
            teachers,
            "Unexpected " + type(error).__name__ + "; inspect private journal",
        )
        return 2
    finally:
        for teacher in teachers.values():
            teacher.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except StopRun as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
