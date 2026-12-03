"""Share of Gemini errors that follow a misread label (true class whose modal Gemini answer is another label)."""
import json, sys, collections
OUT = sys.argv[1]
for n in ("banking77", "clinc150"):
    lab = json.load(open(f"{OUT}/{n}-labels.json"))
    for part in ("test", "all"):
        rows = [(v[0], v[1]) for v in lab.values() if part == "all" or v[2] == part]
        conf = collections.defaultdict(collections.Counter)
        for t, g in rows: conf[t][g] += 1
        modal = {t: c.most_common(1)[0][0] for t, c in conf.items()}
        err = [(t, g) for t, g in rows if t != g]
        follow = sum(1 for t, g in err if modal[t] != t and g == modal[t])
        print(n, part, "err %.4f" % (len(err) / len(rows)), "misread labels", sorted(t for t in conf if modal[t] != t),
              "errors following a misread label %.3f" % (follow / len(err)))
