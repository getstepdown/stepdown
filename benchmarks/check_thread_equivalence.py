"""Compare one real TRACER configuration across thread counts in fresh interpreters.

Uses the exact frozen queue source, full Banking77, epsilon 1%, seed 0,
no-GBT requested-target-only profile. Aggregate results contain no request text.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def worker(a):
    # The driver supplies only the frozen source on PYTHONPATH before imports.
    import tracer
    from threadpoolctl import threadpool_info
    from tracer.policy.artifacts import load_pipeline

    from benchmarks.competitors.tracer.run import fit
    from benchmarks.datasets import load
    from benchmarks.hardware import machine
    from stepdown.normalize import normalize
    from stepdown.tiers.embedding import LocalEncoder

    started = time.monotonic()
    train, test, _ = load("banking77")
    encoder = LocalEncoder(a.encoder, cache=a.cache)
    effective_threads = encoder._session.get_session_options().intra_op_num_threads
    if effective_threads != a.worker_threads:
        raise ValueError("ONNX did not apply the requested thread count")
    encoder.prepare([normalize(x) for x, _ in train])
    vectors = encoder.encode([normalize(x) for x, _ in train])
    encoder.finish()
    a.private.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="thread-equivalence-", dir=a.private) as scratch:
        directory = Path(scratch)
        result = fit(train, vectors, directory, 0.99, 0, 8000, ("gbt",), True)
        deployed = result.manifest.selected_method is not None
        pipeline = load_pipeline(directory / "artifact")["pipeline"] if deployed else {"stages": []}
        stages = [
            dict(
                (key, stage.get(key))
                for key in ("stage_name", "model_name", "accept_all", "threshold", "score_name")
            )
            for stage in pipeline["stages"]
        ]
        ood_file = directory / "artifact/ood.json"
        thresholds = dict(
            stages=stages, ood=json.loads(ood_file.read_text()) if ood_file.exists() else None
        )
        embedder = tracer.Embedder.from_callable(
            lambda texts: encoder.encode([normalize(t) for t in texts])
        )
        router = tracer.load_router(directory / "artifact", embedder=embedder) if deployed else None
        digest = hashlib.sha256()
        accepted = errors = 0
        for text, truth in test:
            prediction = router.predict(text) if router else {"decision": "deferred", "label": None}
            local = prediction["decision"] == "handled"
            accepted += local
            errors += local and prediction["label"] != truth
            digest.update(json.dumps([local, prediction["label"]], sort_keys=True).encode() + b"\n")
        payload = dict(
            dataset="banking77",
            size=len(train),
            n_test=len(test),
            epsilon=0.01,
            seed=0,
            profile="tracer-no-gbt requested-target-only",
            selected_method=result.manifest.selected_method,
            coverage=accepted / len(test),
            accepted_count=accepted,
            accepted_errors=errors,
            accepted_test_error=errors / accepted if accepted else None,
            thresholds=thresholds,
            predictions_sha256=digest.hexdigest(),
            hardware=machine(),
            onnxruntime_providers=encoder._session.get_providers(),
            effective_onnx_threads=effective_threads,
            threadpools=threadpool_info(),
            wall_seconds=time.monotonic() - started,
            api_cost_usd=0,
            frozen_source=str(a.source),
            encoder_sha256={
                name: hashlib.sha256((a.encoder / name).read_bytes()).hexdigest()
                for name in ("model.onnx", "tokenizer.json")
            },
        )
    (a.out / f"threads-{a.worker_threads}.json").write_text(json.dumps(payload, indent=2) + "\n")


def differences(left, right, path=""):
    if isinstance(left, dict) and isinstance(right, dict):
        return [
            item
            for key in sorted(set(left) | set(right))
            for item in differences(left.get(key), right.get(key), path + "/" + key)
        ]
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            return [dict(path=path, left_length=len(left), right_length=len(right))]
        return [
            item
            for index, (x, y) in enumerate(zip(left, right))
            for item in differences(x, y, path + "/" + str(index))
        ]
    if left == right:
        return []
    value = dict(path=path, threads_2=left, threads_15=right)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        value["absolute_difference"] = abs(left - right)
    return [value]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--python", required=True)
    p.add_argument("--encoder", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--private", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--worker-threads", type=int)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.worker_threads:
        worker(a)
        return
    for threads in (2, 15):
        env = dict(
            os.environ,
            PYTHONPATH=str(a.source / "src") + os.pathsep + str(a.source),
            OMP_NUM_THREADS=str(threads),
            OPENBLAS_NUM_THREADS=str(threads),
            MKL_NUM_THREADS=str(threads),
            STEPDOWN_ONNX_THREADS=str(threads),
            LOKY_MAX_CPU_COUNT=str(threads),
            TOKENIZERS_PARALLELISM="false",
            HF_HUB_OFFLINE="1",
            STEPDOWN_MAX_USD="0",
        )
        for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TRACER_CLOUD_KEY"):
            env.pop(key, None)
        command = [
            a.python,
            str(Path(__file__).resolve()),
            *sys.argv[1:],
            "--worker-threads",
            str(threads),
        ]
        with (a.out / f"threads-{threads}.log").open("w") as log:
            subprocess.run(
                command, cwd=a.source, env=env, stdout=log, stderr=subprocess.STDOUT, check=True
            )
        print(f"Completed {threads}-thread configuration", flush=True)
    left = json.loads((a.out / "threads-2.json").read_text())
    right = json.loads((a.out / "threads-15.json").read_text())
    keys = (
        "coverage",
        "accepted_test_error",
        "accepted_count",
        "accepted_errors",
        "selected_method",
        "thresholds",
        "predictions_sha256",
    )
    delta = differences({k: left[k] for k in keys}, {k: right[k] for k in keys})
    reference = json.loads(a.reference.read_text())["rows"][0]
    reference_matches = (
        left["coverage"] == reference["coverage"]
        and left["accepted_test_error"] == reference["cheap_disagreement"]
        and left["selected_method"] == reference["selected_method"]
    )
    result = dict(
        identical=not delta and reference_matches,
        exact_comparison=True,
        reference_two_thread_metrics_reproduced=reference_matches,
        differences=delta,
        compared_keys=keys,
        api_cost_usd=0,
        decision="switch remaining b to 15 threads"
        if not delta and reference_matches
        else "keep b at 2 threads",
    )
    (a.out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
