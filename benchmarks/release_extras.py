#!/usr/bin/env python3
"""Side numbers for docs/results.md: TF-IDF only, one-request latency, exact-match cache.

Run on a quiet machine from the repository root:
``python benchmarks/release_extras.py MODEL_DIR OUT.json``. Dataset labels stand in for
the LLM. Seeds, splits and budgets match benchmarks/run.py with --stable-log-order.
"""

import json
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import stepdown as sd  # noqa: E402 -- source-checkout bootstrap
from benchmarks.datasets import load  # noqa: E402
from benchmarks.hardware import machine  # noqa: E402
from stepdown.normalize import normalize  # noqa: E402


def compiled(train, truth, seed, budget, model):
    return sd.compile_step(
        "extras",
        train,
        fallback=truth.__getitem__,
        target_error=budget,
        confidence=0.95,
        shadow_rate=0,
        seed=seed,
        embedding_model=model,
    )


def quantiles(times):
    times = sorted(times)
    return {
        f"p{q}_ms": round(1000 * times[min(len(times) - 1, len(times) * q // 100)], 2)
        for q in (50, 95, 99)
    }


def main():
    model, output = sys.argv[1], Path(sys.argv[2])
    out = {
        "stepdown": sd.__version__,
        "python": platform.python_version(),
        "cpu": machine()["cpu"],
        "logical_cpus": os.cpu_count(),
        "tfidf_only": {},
    }
    for name in ("banking77", "clinc150"):
        train, test, _ = load(name)
        truth = dict(train + test)
        for budget in (0.01, 0.03):
            cells = []
            for seed in range(3):
                answers = compiled(train, truth, seed, budget, "").route_batch([x for x, _ in test])
                local = [
                    (a.answer, truth[x])
                    for a, (x, _) in zip(answers, test, strict=True)
                    if a.tier != "fallback"
                ]
                cells.append(
                    {
                        "seed": seed,
                        "coverage": round(len(local) / len(test), 4),
                        "disagreement": round(sum(a != b for a, b in local) / len(local), 4)
                        if local
                        else None,
                    }
                )
            out["tfidf_only"][f"{name} budget={budget}"] = cells
            print(name, budget, cells, flush=True)
    train, test, _ = load("banking77")
    truth, seen = dict(train + test), {normalize(x) for x, _ in train}
    out["exact_cache"] = {
        "test_hit_rate": sum(normalize(x) in seen for x, _ in test) / len(test),
        "distinct_logged_inputs": round(len(seen) / len(train), 4),
    }
    step = compiled(train, truth, 0, 0.01, model)
    texts = [x for x, _ in test][:1000]
    for text in texts[:50]:
        step.route(text)
    times, local = [], 0
    for text in texts:
        start = time.perf_counter()
        result = step.route(text)
        times.append(time.perf_counter() - start)
        local += result.tier != "fallback"
    out["latency_banking77"] = {
        **quantiles(times),
        "requests": len(texts),
        "local_share": local / len(texts),
        "threads": os.environ.get("STEPDOWN_ONNX_THREADS", "default (2)"),
        "note": "route() wall time, one request at a time; the fallback is an in-memory lookup",
    }
    output.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out["latency_banking77"]), json.dumps(out["exact_cache"]))


if __name__ == "__main__":
    main()
