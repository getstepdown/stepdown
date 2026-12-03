# TRACER / BARGAIN offline comparison

Create an isolated Python 3.12 environment and install this directory's pinned
requirements. Read [TRACER README](https://github.com/adrida/tracer),
[API reference](https://github.com/adrida/tracer/blob/main/docs/api.md),
[MIT license](https://github.com/adrida/tracer/blob/main/LICENSE), and
[BARGAIN README/license](https://github.com/ucbepic/BARGAIN) before running.
`check_api.py` validates only documented APIs with synthetic data.

```sh
python benchmarks/competitors/tracer/run.py --dataset banking77 \
  --embedding-model /path/to/pinned/bge-small --sizes 1000,3000,all \
  --targets 0.99,0.97,0.90 --seeds 0,1,2 \
  --out results/dev/r2-vs-tracer/banking77-default
# Separate training-only cap selection (4k versus default 8k):
python benchmarks/competitors/tracer/run.py --dataset banking77 \
  --embedding-model /path/to/pinned/bge-small --sizes 1000,3000,all \
  --targets 0.99,0.97,0.90 --seeds 0,1,2 --tuning-pass \
  --out results/dev/r2-vs-tracer/banking77-tuned
python benchmarks/competitors/tracer/bargain.py --dataset banking77 \
  --out results/dev/r2-vs-tracer/banking77-bargain
```

Repeat for CLINC150. AG News is excluded for unclear rights. Common outer splits,
seeded logged order, teacher labels and BGE-small CLS features are used. TRACER's
internal model search, calibration and default frontier remain unchanged; its
recommended precomputed-feature API permits this common-feature control. This
is not an evaluation of the paper's stronger BGE-large setup, and cannot refute
its results. One optional tuning pass uses only a held-out portion of training
logs. No test labels select settings. Record that `FitConfig.seed` exists but the
0.3.3 fit implementation does not forward it into `fit_frontier`; the outer row
order still changes with each benchmark seed. Report this limitation.

Target mapping: Stepdown epsilon .01/.03 versus TRACER parity .99/.97. Also retain
TRACER's own .90 default. A declared target is not proof of matching actual test
error. Report measured cheap disagreement and coverage together, and count target
exceedances with explicit denominators. The current pinned TRACER implementation
uses parity bounds; do not characterize all versions as lacking guarantees.

Routing latency includes individual local embedding inference; shared initial
training-vector precomputation is additional setup, not included in TRACER fit
time. TRACER artifacts exclude the shared encoder, whose bytes are separately
recorded; Stepdown bundles it. Add the encoder when comparing deployment sizes.
Competitor artifacts and traces can contain source text and stay in ignored local
storage. No endpoint, credential, cloud watcher or live provider is used.

BARGAIN 0.1.3 supports documented custom Proxy/Oracle functions, so it **is**
runnable at $0 using a local classifier and cached dataset labels. Its accuracy
target applies to total batch output, and it adaptively samples that batch's
oracle. It is transductive, not an independent held-out accepted-path certificate.
Return-oracle-usage flags and actual calls include this sampling work. Report its
results in a separate section; its target is not equivalent to Stepdown epsilon.
