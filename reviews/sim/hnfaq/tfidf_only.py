"""Banking77 and CLINC150 coverage without the [embed] extra (TF-IDF only), 3 seeds x 2 budgets, dataset labels as teacher."""
import json, sys
from pathlib import Path
import stepdown as sd
sys.path.insert(0, sys.argv[1])
from benchmarks.datasets import load
DATA = Path(sys.argv[2]); out = {}
for name in ("banking77", "clinc150"):
    train, test, labels = load(name, data_dir=DATA); truth = dict(train + test)
    for eps in (0.01, 0.03):
        covs = []
        for seed in range(3):
            c = sd.compile_step(f"t-{name}", train, fallback=lambda x: truth[x], target_error=eps, confidence=0.95, shadow_rate=0, seed=seed, embedding_model="")
            ans = c.route_batch([x for x, _ in test]); covs.append(round(sum(a.tier != "fallback" for a in ans) / len(test), 4))
        out[f"{name} eps={eps}"] = covs
print(json.dumps(out, indent=1))
