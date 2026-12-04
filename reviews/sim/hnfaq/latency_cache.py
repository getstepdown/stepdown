"""HN FAQ numbers: per-request local latency and the exact-cache baseline on Banking77.
Dataset labels as teacher (dev only), seed 0, 1% budget, released stepdown 0.1.0 package."""
import json, statistics, sys, time, platform
from pathlib import Path
import stepdown as sd
from stepdown.normalize import normalize
sys.path.insert(0, sys.argv[1])           # repo checkout, for benchmarks.datasets
from benchmarks.datasets import load
DATA = Path(sys.argv[2]); EMB = DATA / "embeddings/bge-small-5c38ec7c405e"
train, test, labels = load("banking77", data_dir=DATA)
seen = {normalize(x) for x, _ in train}
out = {"stepdown": sd.__version__, "python": platform.python_version(), "cpu": platform.processor() or platform.machine(),
       "n_train": len(train), "n_test": len(test),
       "exact_cache_hit_rate_test": sum(normalize(x) in seen for x, _ in test) / len(test),
       "distinct_train_inputs_share": len(seen) / len(train)}
truth = dict(train + test)
for name, emb in (("tfidf", ""), ("tfidf+bge", str(EMB))):
    c = sd.compile_step(f"lat-{name}", train, fallback=lambda x: truth[x], target_error=0.01, confidence=0.95,
                        shadow_rate=0, seed=0, embedding_model=emb)
    xs = [x for x, _ in test][:1000]
    for x in xs[:50]: c.route(x)            # warm-up
    lat = []
    local = 0
    for x in xs:
        t = time.perf_counter(); r = c.route(x); lat.append((time.perf_counter() - t) * 1000)
        local += r.tier != "fallback"
    lat.sort()
    out[name] = dict(coverage=c.report.coverage, routed=len(xs), local_share=local / len(xs),
        p50_ms=round(lat[len(lat)//2], 3), p95_ms=round(lat[int(len(lat)*.95)], 3), p99_ms=round(lat[int(len(lat)*.99)], 3),
        note="single-request route() wall time incl. fallback lookup (an in-memory dict, not an LLM call)")
print(json.dumps(out, indent=1))
