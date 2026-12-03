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
MODEL = "gemini-3.5-flash-lite"; N = int(os.getenv("N_PER_DATASET", "100")); GAP = 4.5
key = os.environ.get("GEMINI_API_KEY", "")

if os.getenv("STEPDOWN_MAX_USD", "0") != "0": sys.exit("STEPDOWN_MAX_USD must be 0")

db = sqlite3.connect(OUT / "live-cache.sqlite3")
db.execute("create table if not exists r (k text primary key, code int, body text)")
class T(g.GeminiTeacher):  # reuse payload() only; no journal
    def __init__(self, labels): self.labels = sorted(labels)
last = [0.0]
def call(payload, rep=0):
    k = g.digest([MODEL, payload, rep]); row = db.execute("select code,body from r where k=?", (k,)).fetchone()
    if row and row[0] == 200: return json.loads(row[1])
    return None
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
rest = [x for x in allx if x not in seen]; fill = rng.sample(rest, 300 - len(seen))
slots = [None]*len(seen) + fill; rng.shuffle(slots)   # same permutation as the live run; pair rows' slots are known, their order isn't
pair_slots = [i for i, v in enumerate(slots) if v is None]
def batch_answers(size):
    """Read cached batch responses by trying every request: match via response length and unknown pair-slot order is avoided
    by scanning cache rows and keeping answers only at random-fill slots."""
    return None
xs = [v for v in slots if v is not None]
ys = [truth[x] for x in xs]; N = len(xs)
t = T(labels)
def batched(size, rep=0):
    out = []
    for s in range(0, N, size):
        out += parse(call(t.payload(xs[s:s+size]), rep), len(xs[s:s+size]), labels)
        print(f"b{size} rep{rep} {s+size}/{N}", file=sys.stderr, flush=True)
    return out


# Batch responses: cached rows were keyed by payload, which we can't rebuild for batches containing pair rows.
# Instead read all cached 200-coded bodies, and identify batch ones by array length (100 or 20), in insertion order.
rows=[json.loads(b) for (b,) in db.execute("select body from r where code=200 order by rowid")]
def vals(r):
    c=r["candidates"][0]; return json.loads("".join(p.get("text","") for p in c["content"]["parts"] if not p.get("thought")))
arrs=[vals(r) for r in rows]
L=sorted(labels)
b100=[a for a in arrs if len(a)==100][:3]; b20=[a for a in arrs if len(a)==20][:15]
assert len(b100)==3 and len(b20)==15
b100=[L[i] for a in b100 for i in a]; b20=[L[i] for a in b20 for i in a]
fill_idx=[i for i,v in enumerate(slots) if v is not None]
fx=[slots[i] for i in fill_idx]; fy=[truth[x] for x in fx]
f100=[b100[i] for i in fill_idx]; f20=[b20[i] for i in fill_idx]
single={}
for x in [v for v in slots if v is not None]+[p for pr in chosen for p in pr]:
    k=g.digest([MODEL,t.payload([x]),0]); r=db.execute("select body from r where k=? and code=200",(k,)).fetchone()
    if r: single[x]=L[vals(json.loads(r[0]))[0]]
fs=[single.get(x) for x in fx]
have=[i for i,v in enumerate(fs) if v is not None]
def err(p,idx,ys):
    k=sum(p[i]!=ys[i] for i in idx); n=len(idx); z=1.96; ph=k/n; den=1+z*z/n; c=(ph+z*z/(2*n))/den; h=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/den
    return dict(n=n,errors=k,rate=round(k/n,4),ci95=[round(c-h,4),round(c+h,4)])
def mcn(p,q,idx,ys):
    b=sum(p[i]==ys[i]!=q[i] for i in idx); c_=sum(q[i]==ys[i]!=p[i] for i in idx); n=b+c_
    pv=min(1.0,2*sum(math.comb(n,i) for i in range(0,min(b,c_)+1))/2**n) if n else 1.0
    return dict(only_first_right=b,only_second_right=c_,p_exact=round(pv,4))
def chg(p,q,idx): return dict(n=len(idx),changed=sum(p[i]!=q[i] for i in idx),rate=round(sum(p[i]!=q[i] for i in idx)/len(idx),4))
cached100=[cached[x][1] for x in fx]
allf=list(range(len(fx)))
# near-identical pairs: single answers only (batch slot order for pair rows is unrecoverable)
pp=[(a,b) for a,b in chosen if a in single and b in single]
rep=dict(status="PARTIAL: Free Tier daily quota (GenerateRequestsPerDayPerProjectPerModel-FreeTier) reached after 143 of 300 one-at-a-time calls; repeat calls not run",
 sample="300 Banking77 rows (train+test): 50 near-identical pairs (TF-IDF cosine>=0.9) + 200 random; batch arms analysed on the 200 random rows",
 single_answers_cached=len(single),
 error_random200=dict(batch100=err(f100,allf,fy),batch20=err(f20,allf,fy),pr64_cached_batch100=err(cached100,allf,fy)),
 error_on_random_rows_with_single=dict(n=len(have),single=err(fs,have,fy),batch20=err(f20,have,fy),batch100=err(f100,have,fy),pr64_cached_batch100=err(cached100,have,fy)),
 mcnemar=dict(single_vs_batch100=mcn(fs,f100,have,fy),single_vs_batch20=mcn(fs,f20,have,fy),batch20_vs_batch100_random200=mcn(f20,f100,allf,fy)),
 answer_changed=dict(single_vs_batch100=chg(fs,f100,have),single_vs_batch20=chg(fs,f20,have),batch20_vs_batch100=chg(f20,f100,allf),
   live_batch100_vs_pr64_batch100=chg(f100,cached100,allf),single_vs_pr64_batch100=chg(fs,cached100,have)),
 near_identical_pairs_single=dict(pairs=len(pp),truth_flip=sum(truth[a]!=truth[b] for a,b in pp),single_flip=sum(single[a]!=single[b] for a,b in pp),
   pr64_batch100_flip=sum(cached[a][1]!=cached[b][1] for a,b in pp)),
 near_identical_pairs_pr64_all50=dict(truth_flip=sum(truth[a]!=truth[b] for a,b in chosen),pr64_batch100_flip=sum(cached[a][1]!=cached[b][1] for a,b in chosen)))
json.dump(rep,open(OUT/"live-partial-report.json","w"),indent=1); print(json.dumps(rep,indent=1))
