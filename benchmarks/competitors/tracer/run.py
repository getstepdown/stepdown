#!/usr/bin/env python3
"""TRACER 0.3.3 using its documented fit/load_router/predict APIs, offline.

Use the same outer pools and logged ordering as benchmarks/run.py. Internal
train/calibration policies remain each project's own. All embeddings are local.
"""

import argparse
import hashlib
import importlib.metadata
import json
import os
import random
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
import tracer  # noqa: E402 -- source CLI bootstrap

from benchmarks.competitors.tracer.seeding import reorder, split_audit  # noqa: E402
from benchmarks.datasets import load  # noqa: E402 -- source CLI bootstrap
from benchmarks.hardware import machine, row_fields  # noqa: E402
from benchmarks.metrics import measure  # noqa: E402 -- source CLI bootstrap
from benchmarks.novel_stress import counts as novel_counts  # noqa: E402
from benchmarks.reporting import write  # noqa: E402 -- source CLI bootstrap
from benchmarks.run import atomic_json, scenarios  # noqa: E402 -- source CLI bootstrap
from benchmarks.scope_breakdown import split_records  # noqa: E402
from benchmarks.thread_transition import (  # noqa: E402
    allow_tracer_resume,
    transition,
)
from benchmarks.thread_transition import (  # noqa: E402
    metadata as thread_metadata,
)
from stepdown.normalize import normalize  # noqa: E402 -- source CLI bootstrap
from stepdown.tiers.embedding import LocalEncoder  # noqa: E402 -- source CLI bootstrap


@contextmanager
def fit_progress(label):
    stop = threading.Event()
    started = time.monotonic()

    def heartbeat():
        while not stop.wait(60):
            print(
                f"FIT HEARTBEAT {label}: wall={time.monotonic() - started:.0f}s "
                f"process_cpu={time.process_time():.0f}s pid={os.getpid()}",
                flush=True,
            )

    thread = threading.Thread(target=heartbeat, daemon=True)
    print(f"FIT START {label}", flush=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
        print(f"FIT END {label}: wall={time.monotonic() - started:.1f}s", flush=True)


def fit(
    logged,
    vectors,
    directory,
    target,
    seed,
    cap=8000,
    skip=(),
    single_target=False,
    input_order_seeded=False,
):
    logged, vectors = reorder(logged, vectors, seed, input_order_seeded)
    source = directory / "traces.jsonl"
    source.write_text("".join(json.dumps(dict(input=x, teacher=y)) + "\n" for x, y in logged))
    return tracer.fit(
        source,
        artifact_dir=directory / "artifact",
        embeddings=vectors,
        config=tracer.FitConfig(
            target_teacher_agreement=target,
            seed=seed,
            max_fit_labels=cap,
            skip_candidates=tuple(skip),
            frontier_targets=(target,) if single_target else (0.85, 0.90, 0.95),
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", required=True)
    p.add_argument("--embedding-model", required=True)
    p.add_argument("--sizes", default="1000,3000,all")
    p.add_argument("--targets", default="0.99,0.97,0.90")
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stable-log-order", action="store_true")
    p.add_argument("--encoding-cache", type=Path)
    p.add_argument("--resume", action="store_true")
    p.add_argument(
        "--skip-gbt", action="store_true", help="Documented TRACER fit skip_candidates=(gbt,)"
    )
    p.add_argument(
        "--single-target-frontier",
        action="store_true",
        help="Fit the requested target without unused diagnostic frontiers",
    )
    p.add_argument(
        "--tuning-pass", action="store_true", help="Train-only selection of cap 4000 vs 8000"
    )
    p.add_argument(
        "--input-order-seeded",
        action="store_true",
        help="Permute paired traces/features before public fit; internal RNG stays 42",
    )
    a = p.parse_args()
    if importlib.metadata.version("tracer-llm") != "0.3.3":
        raise ValueError("Use pinned tracer-llm 0.3.3")
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TRACER_CLOUD_KEY"):
        os.environ.pop(key, None)
    os.environ["HF_HUB_OFFLINE"] = "1"
    train, test, labels = load(a.dataset)
    encoder = LocalEncoder(a.embedding_model, cache=a.encoding_cache)
    hardware = machine()
    providers = encoder._session.get_providers()
    hardware_fields = row_fields(hardware, providers)
    encoder_hash = {
        n: hashlib.sha256((Path(a.embedding_model) / n).read_bytes()).hexdigest()
        for n in ("model.onnx", "tokenizer.json")
    }
    # Exact same normalization/pooling/features as the Stepdown embedding runner.
    embedding_started = time.perf_counter()
    encoder.prepare([normalize(x) for x, _ in train])
    all_vectors = encoder.encode([normalize(x) for x, _ in train])
    encoder.finish()
    embedding_seconds = time.perf_counter() - embedding_started
    index = {x: i for i, (x, _) in enumerate(train)}
    skip = ("gbt",) if a.skip_gbt else ()
    profile = "tracer-no-gbt" if a.skip_gbt else "tracer-default"
    if a.input_order_seeded:
        profile += "-order-seeded"
    if a.tuning_pass:
        profile += "-tuned"
    rows = []
    tuning = []
    checkpoints = (
        Path(os.getenv("STEPDOWN_TRACER_CHECKPOINT_ROOT", str(ROOT / "data/r2/tracer-checkpoints")))
        / a.out.name
    )
    checkpoints.mkdir(parents=True, exist_ok=True)
    identity = dict(
        args={k: str(v) for k, v in vars(a).items()},
        hardware=hardware,
        onnxruntime_providers=providers,
        encoder_hash=encoder_hash,
        corpus_hash=hashlib.sha256(json.dumps(train + test).encode()).hexdigest(),
        version="0.3.3",
    )
    identity["runner_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    identity_hash = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    work = [
        (seed, scenario, pool, heldout)
        for seed in map(int, a.seeds.split(","))
        for scenario, pool, heldout in scenarios(train, test, labels, seed, a.dataset)
    ]
    # Complete the primary IID comparison across seeds before stress diagnostics.
    work.sort(key=lambda item: (item[1] != "iid", item[0]))
    for seed, scenario, pool, heldout in work:
        pool = list(pool)
        if not a.stable_log_order:
            random.Random(seed).shuffle(pool)
        for size in sorted(
            {len(pool) if s == "all" else min(int(s), len(pool)) for s in a.sizes.split(",")}
        ):
            logged = pool[:size]
            x = all_vectors[[index[t] for t, _ in logged]]
            for target in map(float, a.targets.split(",")):
                key = f"{scenario}-{size}-{target}-{seed}"
                checkpoint = checkpoints / (key + ".json")
                if a.resume and checkpoint.exists():
                    saved = json.loads(checkpoint.read_text())
                    if saved["identity"] != identity_hash:
                        if not allow_tracer_resume(saved["identity"], identity):
                            raise ValueError("Comparison checkpoint identity changed")
                        for old_row in saved["rows"]:
                            old_row.setdefault("thread_count", 2)
                        saved["thread_transition"] = thread_metadata()
                        saved["hardware"] = transition()["tracer_identity_before"]["hardware"]
                        atomic_json(checkpoint, saved)
                    rows.extend(saved["rows"])
                    continue
                cap = 8000
                with tempfile.TemporaryDirectory(prefix="tracer-comparison-") as scratch:
                    directory = Path(scratch)
                    if a.tuning_pass:
                        cut = int(size * 0.8)
                        decisions = []
                        # Only this training-log validation split may choose a setting.
                        for candidate in (4000, 8000):
                            d = directory / str(candidate)
                            d.mkdir()
                            with fit_progress(
                                f"{a.dataset} {key} tuning cap={candidate} skip={skip}"
                            ):
                                candidate_result = fit(
                                    logged[:cut],
                                    x[:cut],
                                    d,
                                    target,
                                    seed,
                                    candidate,
                                    skip,
                                    a.single_target_frontier,
                                    a.input_order_seeded,
                                )
                            if candidate_result.manifest.selected_method is None:
                                decisions.append((-1, candidate))
                                continue
                            router = tracer.load_router(d / "artifact")
                            pred = router.predict_batch(x[cut:])
                            accepted = [
                                i for i, v in enumerate(pred["decisions"]) if v == "handled"
                            ]
                            err = (
                                sum(pred["labels"][i] != logged[cut + i][1] for i in accepted)
                                / len(accepted)
                                if accepted
                                else 1
                            )
                            decisions.append(
                                (len(accepted) if err <= 1 - target else -1, candidate)
                            )
                        cap = max(decisions)[1]
                        tuning.append(
                            dict(config=key, selected_cap=cap, validation_scores=decisions)
                        )
                    d = directory / "final"
                    d.mkdir()
                    started = time.perf_counter()
                    with fit_progress(f"{a.dataset} {key} final cap={cap} skip={skip}"):
                        result = fit(
                            logged,
                            x,
                            d,
                            target,
                            seed,
                            cap,
                            skip,
                            a.single_target_frontier,
                            a.input_order_seeded,
                        )
                    seconds = time.perf_counter() - started
                    embedder = tracer.Embedder.from_callable(
                        lambda texts: encoder.encode([normalize(t) for t in texts])
                    )
                    router = (
                        tracer.load_router(d / "artifact", embedder=embedder)
                        if result.manifest.selected_method is not None
                        else None
                    )
                    artifact_bytes = sum(
                        f.stat().st_size for f in (d / "artifact").rglob("*") if f.is_file()
                    )
                    records = []
                    for text, truth in heldout:
                        started = time.perf_counter()
                        prediction = (
                            router.predict(text)
                            if router is not None
                            else {"decision": "deferred", "label": None}
                        )
                        elapsed = (time.perf_counter() - started) * 1000
                        accepted = prediction["decision"] == "handled"
                        records.append(
                            dict(
                                answer=prediction["label"] if accepted else truth,
                                truth=truth,
                                teacher=truth,
                                tier="model" if accepted else "fallback",
                                latency_ms=elapsed,
                            )
                        )
                    row = dict(
                        dataset=a.dataset,
                        scenario=scenario,
                        size=size,
                        epsilon=round(1 - target, 8),
                        seed=seed,
                        method=profile,
                        skipped_candidates=";".join(skip),
                        single_target_frontier=a.single_target_frontier,
                        **hardware_fields,
                        input_order_seeded=a.input_order_seeded,
                        internal_rng_seed=42,
                        split_audit=split_audit(logged, seed, cap, a.input_order_seeded),
                        novel_metrics=novel_counts(records, set(labels) - {y for _, y in logged}),
                        scope_metrics=split_records(records) if a.dataset == "clinc150" else None,
                        thread_count=int(os.environ.get("OMP_NUM_THREADS", "0")),
                        parity_target=target,
                        compile_seconds=seconds,
                        artifact_bytes=artifact_bytes,
                        shared_encoder_bytes=sum(
                            (Path(a.embedding_model) / n).stat().st_size for n in encoder_hash
                        ),
                        selected_method=result.manifest.selected_method,
                        deployment_status="deployed"
                        if router is not None
                        else "no-certified-pipeline",
                        max_fit_labels=cap,
                        stress_pass=1 - sum(r["tier"] != "fallback" for r in records) / len(records)
                        >= 0.95,
                        **measure(records, 1 - target, 0.05, 0, 0.002),
                    )
                    rows.append(row)
                    atomic_json(
                        checkpoint,
                        dict(identity=identity_hash, hardware=hardware, rows=[row]),
                    )
                    from benchmarks.compare_accepted_error import update

                    update(ROOT)
                    if os.getenv("STEPDOWN_STATUS_FILE"):
                        with Path(os.environ["STEPDOWN_STATUS_FILE"]).open("a") as h:
                            h.write(
                                f"stage b TRACER {a.dataset} completed {key}; "
                                f"coverage={row['coverage']:.4f}\n"
                            )
                    print(
                        f"Finished {key} coverage={row['coverage']:.3f} "
                        f"error={row['cheap_disagreement']}",
                        flush=True,
                    )
    write(
        rows,
        a.out,
        dict(
            dataset=a.dataset,
            evaluation_population=(
                "Official CLINC split with OOS-prior shift; not strict IID"
                if a.dataset == "clinc150"
                else "Official held-out split"
            ),
            hardware=hardware,
            thread_transition=thread_metadata(),
            thread_counts=sorted({r["thread_count"] for r in rows}),
            onnxruntime_providers=providers,
            seed_variation="paired-input-permutation"
            if a.input_order_seeded
            else "FitConfig.seed ignored; fixed internal RNG42",
            teacher="dataset-labels-dev-only",
            teacher_kind="dataset-labels",
            implementation="tracer-0.3.3",
            core_commit=os.getenv("STEPDOWN_CORE_COMMIT", "not-recorded"),
            headline_eligible=False,
            api_cost_usd=0,
            identity=identity,
            tuning=tuning,
            shared_embedding_setup_seconds=embedding_seconds,
            dependencies={
                n: importlib.metadata.version(n)
                for n in ("tracer-llm", "numpy", "scikit-learn", "onnxruntime")
            },
            fairness=(
                "Common BGE-small features. No test tuning. TRACER internal split/default "
                "model zoo preserved. Routing includes single-input encoding; compile includes fit "
                "but shared precomputation is separate. Artifact excludes shared encoder; "
                "its bytes are reported separately."
            ),
        ),
    )


if __name__ == "__main__":
    main()
