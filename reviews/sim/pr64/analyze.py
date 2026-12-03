import json, sqlite3, sys, hashlib, collections, statistics
from pathlib import Path
sys.path[:0] = [sys.argv[1] + "/src", sys.argv[1]]
from benchmarks.datasets import load
DATA = Path(sys.argv[2]); DB = Path(sys.argv[3])
def digest(v): return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
out = {}
for name in ("banking77", "clinc150"):
    train, test, labels = load(name, data_dir=DATA)
    truth = {}
    part = {}
    for x, y in train: truth.setdefault(x, y); part.setdefault(x, "train")
    for x, y in test: truth.setdefault(x, y); part.setdefault(x, "test")
    labs = sorted(labels)
    by_hash = {digest(x): x for x in truth}
    # per-request batch info from every journal that produced answers
    rec = {}  # text -> (label, batch_size, position, source, request_id)
    for src in ("gemini-free-20", "gemini-batch-probes", "gemini-free-100"):
        db = sqlite3.connect(DB / f"{src}-{name}.sqlite3")
        for rid, texts, state, resp in db.execute("select id,texts,state,response from requests where state in ('done','superseded') and response is not null"):
            try:
                r = json.loads(resp); c = r["candidates"][0]
                vals = json.loads("".join(p.get("text","") for p in c["content"]["parts"] if not p.get("thought")))
            except Exception: continue
            texts = json.loads(texts)
            if len(vals) != len(texts): continue
            for i, (t, v) in enumerate(zip(texts, vals)):
                rec.setdefault(t, (labs[v], len(texts), i, src, rid))
    final = {}
    db = sqlite3.connect(DB / f"gemini-free-100-{name}.sqlite3")
    for h, lab, rid in db.execute("select input_hash,label,request_id from answers"):
        if h in by_hash: final[by_hash[h]] = lab
    miss = [x for x in truth if x not in final]
    err = lambda xs: sum(final[x] != truth[x] for x in xs) / max(len(xs), 1)
    res = dict(n=len(truth), answered=len(final), missing=len(miss),
               err_train=err([x for x in final if part[x]=="train"]),
               err_test=err([x for x in final if part[x]=="test"]))
    # batch-size and position effects
    bs = collections.defaultdict(list); pos = collections.defaultdict(list)
    for x in final:
        if x in rec:
            lab, size, i, src, rid = rec[x]
            if lab != final[x]: continue
            bs[size].append(final[x] != truth[x])
            pos[min(i // 20, 4)].append(final[x] != truth[x])
    res["err_by_batch_size"] = {k: (len(v), round(sum(v)/len(v), 4)) for k, v in sorted(bs.items())}
    res["err_by_position_bucket_of_20"] = {k: (len(v), round(sum(v)/len(v), 4)) for k, v in sorted(pos.items())}
    # batch homogeneity: how many distinct true labels per batch
    perbatch = collections.defaultdict(list)
    for x in final:
        if x in rec: perbatch[rec[x][4]].append(x)
    dl = [len({truth[x] for x in xs}) for xs in perbatch.values() if len(xs) >= 50]
    res["distinct_true_labels_per_batch_median"] = statistics.median(dl) if dl else None
    # first 200 train rows label order
    res["train_first_100_distinct_labels"] = len({y for _, y in train[:100]})
    # confusion: concentration of errors
    conf = collections.Counter((truth[x], final[x]) for x in final if final[x] != truth[x])
    tot = sum(conf.values())
    top = conf.most_common()
    cum = 0; k20 = None
    for i, (_, c) in enumerate(top):
        cum += c
        if cum >= 0.5 * tot: k20 = i + 1; break
    res["error_pairs_total"] = tot; res["distinct_error_pairs"] = len(conf)
    res["pairs_covering_half_of_errors"] = k20
    res["top_confusions"] = [(a, b, c) for (a, b), c in top[:15]]
    # per-true-label error
    per = collections.defaultdict(list)
    for x in final: per[truth[x]].append(final[x] != truth[x])
    pl = sorted(((sum(v)/len(v), k) for k, v in per.items()), reverse=True)
    res["labels_err_over_50pct"] = sum(1 for e, _ in pl if e > .5)
    res["labels_err_under_5pct"] = sum(1 for e, _ in pl if e < .05)
    res["worst_labels"] = [(k, round(e, 3)) for e, k in pl[:10]]
    # label-conditional purity: share of each true label's rows going to its modal Gemini label
    modal = []
    for k in per:
        c = collections.Counter(final[x] for x in final if truth[x] == k)
        modal.append(c.most_common(1)[0][1] / sum(c.values()))
    res["mean_modal_share_per_true_label"] = round(statistics.mean(modal), 4)
    # predicted-label usage
    res["gemini_labels_used"] = len(set(final.values())); res["true_labels"] = len(set(truth.values()))
    out[name] = res
    json.dump({x: [truth[x], final.get(x), part[x], rec.get(x, (None,None,None,None,None))[1:4]] for x in truth}, open(sys.argv[4] + f"/{name}-labels.json", "w"))
print(json.dumps(out, indent=1))
