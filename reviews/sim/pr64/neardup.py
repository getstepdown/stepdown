import json, sys, re, collections
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
OUT = sys.argv[1]
res = {}
for name in ("banking77", "clinc150"):
    lab = json.load(open(f"{OUT}/{name}-labels.json"))
    xs = sorted(lab); truth = [lab[x][0] for x in xs]; gem = [lab[x][1] for x in xs]
    # normalized exact duplicates
    norm = collections.defaultdict(list)
    for i, x in enumerate(xs): norm[re.sub(r"[^a-z0-9 ]", "", x.lower()).strip()].append(i)
    groups = [g for g in norm.values() if len(g) > 1]
    gd = sum(len({gem[i] for i in g}) > 1 for g in groups); td = sum(len({truth[i] for i in g}) > 1 for g in groups)
    V = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform(xs)
    nn = NearestNeighbors(n_neighbors=2, metric="cosine").fit(V)
    d, idx = nn.kneighbors(V)
    r = {"normalized_dup_groups": len(groups), "dup_groups_gemini_inconsistent": gd, "dup_groups_truth_inconsistent": td}
    for th in (0.9, 0.8, 0.7):
        pairs = {(min(i, j), max(i, j)) for i, (dd, j) in enumerate(zip(d[:, 1], idx[:, 1])) if 1 - dd >= th}
        same_t = [(i, j) for i, j in pairs if truth[i] == truth[j]]
        r[f"cos>={th}"] = dict(pairs=len(pairs),
            truth_differs=round(sum(truth[i] != truth[j] for i, j in pairs) / len(pairs), 4),
            gemini_differs=round(sum(gem[i] != gem[j] for i, j in pairs) / len(pairs), 4),
            gemini_differs_given_same_truth=round(sum(gem[i] != gem[j] for i, j in same_t) / len(same_t), 4),
            # both wrong in the same way = consistent error
            same_truth_pairs_with_any_gemini_error=round(sum(gem[i] != truth[i] or gem[j] != truth[j] for i, j in same_t) / len(same_t), 4),
            same_truth_pairs_both_wrong_same_label=round(sum(gem[i] == gem[j] != truth[i] for i, j in same_t) / len(same_t), 4))
    # how predictable are Gemini errors? error rate vs. per-true-label: a label-conditional-noise null
    res[name] = r
    ex = []
    for i, (dd, j) in enumerate(zip(d[:, 1], idx[:, 1])):
        if 1 - dd >= 0.9 and truth[i] == truth[j] and gem[i] != gem[j] and i < j: ex.append((xs[i], gem[i], xs[j], gem[j], truth[i]))
    res[name]["examples"] = ex[:6]
print(json.dumps(res, indent=1))
