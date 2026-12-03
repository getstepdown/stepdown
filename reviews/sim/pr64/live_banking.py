"""PR #64 review: is gemini-3.5-flash-lite more accurate one-at-a-time than in batches of 20?
Same prompt, schema, temperature and thinking level as benchmarks/teachers/gemini.py.
Free tier only: refuses unless the key matches the fingerprint the benchmark run confirmed as Free Tier
(billing disabled). Stops on any billing/permission response or daily quota. Never prints the key."""
import json, os, sys, random, time, sqlite3, math
from pathlib import Path
W, DATA, OUT, CONFIRM = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
sys.path[:0] = [W + "/src", W]
from benchmarks.datasets import load
from benchmarks.teachers import gemini as g
MODEL = "gemini-3.5-flash-lite"; GAP = 4.5
key = os.environ.get("GEMINI_API_KEY", "")
if not key: sys.exit("GEMINI_API_KEY not set; nothing sent")
if os.getenv("STEPDOWN_MAX_USD", "0") != "0": sys.exit("STEPDOWN_MAX_USD must be 0")
if json.loads(CONFIRM.read_text())["key_fingerprint"] != g.digest(key):
    sys.exit("Key is not the one confirmed as Free Tier with billing disabled; nothing sent")
db = sqlite3.connect(OUT / "live-cache.sqlite3")
db.execute("create table if not exists r (k text primary key, code int, body text)")
class T(g.GeminiTeacher):  # reuse payload() only; no journal
    def __init__(self, labels): self.labels = sorted(labels)
last = [0.0]
def call(payload, rep=0):
    k = g.digest([MODEL, payload, rep]); row = db.execute("select code,body from r where k=?", (k,)).fetchone()
    if row and row[0] == 200: return json.loads(row[1])
    for attempt in range(8):
        time.sleep(max(0, last[0] + GAP - time.time())); last[0] = time.time()
        try: code, body, _ = g.request_content(payload, MODEL)
        except g.StopRun: time.sleep(30); continue
        low = body.lower()
        if code == 429:
            try: ids = [v.get("quotaId") for d in json.loads(body)["error"].get("details", []) for v in d.get("violations", [])]
            except Exception: ids = []
            print(f"429 quotaIds={ids}", file=sys.stderr, flush=True)
            if any("perday" in str(i).lower() for i in ids): sys.exit("Daily free quota reached; stopped (rerun tomorrow resumes from cache)")
            if not any("freetier" in str(i).lower() for i in ids): sys.exit(f"429 without a FreeTier quota id {ids}; stopped")
            time.sleep(60 * (attempt + 1)); continue
        if code in (402, 403) or any(w in low for w in ("billing", "paid tier", "paid_tier", "payment")):
            sys.exit(f"HTTP {code} billing/permission response; stopped")
        if code in (500, 502, 503, 504): time.sleep(30 * (attempt + 1)); continue
        db.execute("insert or replace into r values (?,?,?)", (k, code, body)); db.commit()
        if code != 200: sys.exit(f"HTTP {code}; stopped")
        return json.loads(body)
    sys.exit("Too many transient failures; stopped (rerun resumes from cache)")
def parse(resp, n, labels):
    c = resp["candidates"][0]
    v = json.loads("".join(p.get("text", "") for p in c["content"]["parts"] if not p.get("thought")))
    assert len(v) == n; return [sorted(labels)[i] for i in v]

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
name = "banking77"
train, test, labels = load(name, data_dir=DATA)
cached = json.load(open(OUT / f"{name}-labels.json"))
allx = sorted(cached); truth = {x: cached[x][0] for x in allx}
rng = random.Random(7)
# ~50 near-identical pairs (TF-IDF cosine >= 0.9), then random fill to 300
V = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform(allx)
d, idx = NearestNeighbors(n_neighbors=2, metric="cosine").fit(V).kneighbors(V)
pairs = sorted({tuple(sorted((allx[i], allx[j]))) for i, (dd, j) in enumerate(zip(d[:, 1], idx[:, 1])) if 1 - dd >= 0.9})
rng.shuffle(pairs); chosen, seen = [], set()
for a, b in pairs:
    if a in seen or b in seen: continue
    chosen.append((a, b)); seen |= {a, b}
    if len(chosen) == 50: break
xs = sorted(seen); rest = [x for x in allx if x not in seen]; xs += rng.sample(rest, 300 - len(xs)); rng.shuffle(xs)
ys = [truth[x] for x in xs]; N = len(xs)
t = T(labels)
def batched(size, rep=0):
    out = []
    for s in range(0, N, size):
        out += parse(call(t.payload(xs[s:s+size]), rep), len(xs[s:s+size]), labels)
        print(f"b{size} rep{rep} {s+size}/{N}", file=sys.stderr, flush=True)
    return out
b100 = batched(100); b20 = batched(20)
single = []
for i, x in enumerate(xs):
    single += parse(call(t.payload([x])), 1, labels)
    print(f"single {i+1}/{N}", file=sys.stderr, flush=True)
R = 100  # repeat subset: same input, same setup, asked again
single_rep = [parse(call(t.payload([x]), 1), 1, labels)[0] for x in xs[:R]]
b20_rep = batched(20, 1)
b100_rep = batched(100, 1)
cached100 = [cached[x][1] for x in xs]
arms = dict(single=single, batch20=b20, batch100=b100, pr64_cached_batch100=cached100)
pos = {x: i for i, x in enumerate(xs)}
def err(p): return round(sum(a != y for a, y in zip(p, ys)) / N, 4)
def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z*z/n; c = (p + z*z/(2*n)) / den; h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return [round(c - h, 4), round(c + h, 4)]
def mcnemar(p, q):
    b = sum(a == y != c for a, c, y in zip(p, q, ys)); c_ = sum(c == y != a for a, c, y in zip(p, q, ys)); n = b + c_
    pv = min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(b, c_) + 1)) / 2 ** n) if n else 1.0
    return dict(only_first_right=b, only_second_right=c_, p=round(pv, 4))
def pairflip(p): return round(sum(p[pos[a]] != p[pos[b]] for a, b in chosen) / len(chosen), 4)
rep = dict(n=N, near_identical_pairs=len(chosen),
  error={k: dict(rate=err(v), ci95=wilson(sum(a != y for a, y in zip(v, ys)), N)) for k, v in arms.items()},
  mcnemar=dict(single_vs_batch20=mcnemar(single, b20), single_vs_batch100=mcnemar(single, b100), batch20_vs_batch100=mcnemar(b20, b100)),
  same_input_changed=dict(
    single_repeat=dict(n=R, rate=round(sum(a != b for a, b in zip(single[:R], single_rep)) / R, 4)),
    batch20_repeat=dict(n=N, rate=round(sum(a != b for a, b in zip(b20, b20_rep)) / N, 4)),
    batch100_repeat=dict(n=N, rate=round(sum(a != b for a, b in zip(b100, b100_rep)) / N, 4)),
    single_vs_batch20=round(sum(a != b for a, b in zip(single, b20)) / N, 4),
    single_vs_batch100=round(sum(a != b for a, b in zip(single, b100)) / N, 4),
    batch100_live_vs_pr64_cached=round(sum(a != b for a, b in zip(b100, cached100)) / N, 4)),
  near_identical_pair_flip=dict(truth=pairflip(ys), **{k: pairflip(v) for k, v in arms.items()}),
  requests=dict(single=N + R, batch20=2 * math.ceil(N / 20), batch100=2 * math.ceil(N / 100)))
json.dump(dict(xs=xs, ys=ys, pairs=chosen, single_rep=single_rep, b20_rep=b20_rep, b100_rep=b100_rep, **arms), open(OUT / "live-banking77-raw.json", "w"))
json.dump(rep, open(OUT / "live-report.json", "w"), indent=1); print(json.dumps(rep, indent=1))
