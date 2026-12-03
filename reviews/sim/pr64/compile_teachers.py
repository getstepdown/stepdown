"""Same compile call as benchmarks/gemini_benchmark.py (IID cells), different teachers."""
import json, sys, random, collections, time
from pathlib import Path
W, DATA, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
sys.path[:0] = [W + "/src", W]
import stepdown as sd
from benchmarks.datasets import load
from benchmarks.metrics import measure
EMB = str(DATA / "embeddings/bge-small-5c38ec7c405e"); CACHE = str(OUT.parent / "encoding-cache")
only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
rows = []
for name in ("banking77", "clinc150"):
    train, test, labels = load(name, data_dir=DATA)
    lab = json.load(open(OUT / f"{name}-labels.json"))
    gem = {x: v[1] for x, v in lab.items()}
    truth = {x: v[0] for x, v in lab.items()}
    # per-true-label confusion distribution and modal Gemini label
    conf = collections.defaultdict(collections.Counter)
    for x in gem: conf[truth[x]][gem[x]] += 1
    modal = {k: c.most_common(1)[0][0] for k, c in conf.items()}
    rng = random.Random(12345)
    sampled = {}
    for x in sorted(gem):
        c = conf[truth[x]]; ks = list(c); ws = [c[k] for k in ks]
        sampled[x] = rng.choices(ks, ws)[0]
    teachers = {
        "truth": truth,
        "gemini": gem,
        "modal_remap": {x: modal[truth[x]] for x in gem},   # consistent: depends only on true label
        "confusion_sampled": sampled,                      # same confusions, drawn independently per row
    }
    for tname, T in teachers.items():
        if only and tname not in only: continue
        for seed in range(3):
            for eps in (0.01, 0.03):
                t0 = time.perf_counter()
                logged = [(x, T[x]) for x, _ in train]
                pol = sd.compile_step(f"{tname}-{name}", logged, fallback=T.__getitem__,
                    target_error=eps, confidence=0.95, calib_fraction=0.3, shadow_rate=0,
                    seed=seed, embedding_model=EMB, encoding_cache=CACHE)
                ans = pol.route_batch([x for x, _ in test])
                recs = [dict(answer=a.answer, tier=a.tier, latency_ms=0, teacher=T[x], truth=y)
                        for a, (x, y) in zip(ans, test)]
                m = measure(recs, eps, 0.05, 0, 0)
                acc = [(r, x) for r, (x, _) in zip(recs, test) if r["tier"] != "fallback"]
                row = dict(dataset=name, teacher=tname, seed=seed, eps=eps,
                    teacher_err_vs_truth=sum(T[x] != y for x, y in test) / len(test),
                    coverage=m["coverage"], disagree=m["cheap_disagreement"],
                    acc_truth_err=(sum(r["answer"] != r["truth"] for r, _ in acc) / len(acc)) if acc else None,
                    gemini_err_on_accepted=(sum(gem[x] != truth[x] for _, x in acc) / len(acc)) if acc else None,
                    tiers=dict(collections.Counter(r["tier"] for r in recs)),
                    thresholds=pol.report.thresholds, secs=round(time.perf_counter() - t0, 1))
                rows.append(row); print(json.dumps(row), flush=True)
json.dump(rows, open(OUT / ("compile-" + ("-".join(only) if only else "all") + ".json"), "w"), indent=1)
