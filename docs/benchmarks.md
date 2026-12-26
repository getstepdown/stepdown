# Benchmark methodology

How the numbers on [Results](results.md) and [Real-LLM results](real-llm.md) are
produced, what was tested outside the assumptions, and what failed.

## Current runs

| What | Version | Where |
|---|---|---|
| Coverage, disagreement and unseen categories, dataset labels as the teacher | 0.3.0 | [`results/v0.3.0`](https://github.com/getstepdown/stepdown/tree/main/results/v0.3.0) |
| Matched comparison with TRACER 0.3.3 | pre-0.1.0 build `dc2acf0` | [accepted error](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md), [unseen categories](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md) |
| Gemini 3.5 Flash-Lite as the teacher | pre-0.1.0 build | [results](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md) |
| Four open LLMs, with and without label probabilities | 0.2.0 | [table](probabilities.md#does-it-help) |

On 0.3.0, coverage at full size came out within 0.3 points per seed of the pre-0.1.0
build on both datasets, on a different machine (Intel Linux instead of an Apple
laptop). Unseen-category results are identical.

To run it yourself, with the pinned embedding model from `stepdown download-model`:

```sh
pip install -e '.[embed,bench]'
python benchmarks/run.py --dataset banking77 --methods stepdown --stable-log-order \
  --embedding-model ~/.cache/stepdown/models/bge-small-en-v1.5 \
  --scenarios iid,unseen-class --sizes all --epsilons 0.01,0.03 --seeds 0,1,2 \
  --out results/my-run
```

## Protocol

* **Data.** Official held-out test splits of Banking77 and CLINC150, downloaded from
  pinned revisions and checked by SHA-256. Licenses are in
  [LICENSES.md](https://github.com/getstepdown/stepdown/blob/main/benchmarks/datasets/LICENSES.md).
  CLINC150 includes its out-of-scope rows in both logs and test. Validation rows are
  not used, and test inputs that also appear in training are removed from training.
* **Teacher.** Dataset labels stand in for the LLM unless a page says otherwise. They
  are more consistent than a real LLM, so these numbers are optimistic.
* **Runs.** For each seed and budget: log the training rows, compile through the public
  API, then route every test request once. A seed changes the train/held-out split
  inside the compiler. All seeds share one test set, so they are not independent, and
  "0 of 3 seeds over budget" is a check, not a proof.
* **Reported.** Coverage, disagreement among local answers, accepted counts, and modelled
  savings that include fallback and shadow calls. With zero local answers,
  disagreement is undefined and does not count as a pass.
* **Shadow checks** are off during offline runs. Their expected cost is added on paper.
* **Baselines** in the full harness: LLM only, the small model without a gate, a fixed
  0.9 confidence threshold, and a TF-IDF nearest-neighbour cache at similarity 0.9.
  None of these thresholds is tuned on test data.

## Traffic outside the assumptions

The compile-time bound does **not** cover these cases. They are measured because
they happen.

* **Unseen categories.** Some categories are removed from the logs and only those are
  tested. Every local answer is wrong. On Banking77 and CLINC150 at least 95% of these
  requests go back to the LLM from about 10,000 logged calls; at 3,000, single seeds
  drop to about 94%.
* **Partly unseen traffic.** The same reduced logs, tested on all categories. At a 1%
  budget, Stepdown went over budget on 2 of 3 seeds on each dataset (1.3–1.8%
  disagreement), because the unseen part breaks the assumption. Pre-0.1.0 reports:
  [Banking77](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-main-dc2acf0/b/banking77-stepdown/summary.md),
  [CLINC150](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-main-dc2acf0/b/clinc150-stepdown/summary.md).
* **An ungated small model** answers 100% of unseen-category requests, all wrongly
  ([smoke report](https://github.com/getstepdown/stepdown/blob/main/results/dev-smoke/summary.md)).
* **Near-duplicate categories.** On a product dataset, 3 of 20 held-out category pairs
  fell to 92–94% ([limitations](limitations.md)).
* **Repeats and drift.** See [Synthetic traffic](traffic.md).

Datasets with two classes are not scored on unseen categories, since hiding one leaves
nothing to classify. GoEmotions is not scored: multi-label tasks are not supported.

## The TRACER comparison

Both systems use the same BGE-small features, the same three seeds and the same test
rows. TRACER runs without its gradient-boosted trees, once with its default settings
and once with one tuning pass on training data.

* **Seeds.** TRACER 0.3.3 accepts `FitConfig.seed` but does not pass it to the fitter
  ([audit](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-tracer-seed-audit/summary.md)).
  To get three different fits, the input order is shuffled per seed instead.
* **Budgets.** TRACER's parity target 0.97 is matched to a 3% budget. Its internal
  confidence setting (0.1) differs from Stepdown's (0.05).
* **Scope.** The [in-scope and out-of-scope split](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md)
  for CLINC150 comes from a separate refit of TRACER.
* An [older comparison](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer/novel-class.md)
  used an earlier Stepdown core and is kept for the record only.

## Real LLMs

The Gemini runs use cached answers collected 100 inputs per request on a free tier, at
$0. They measure agreement with those saved answers, not with fresh calls. The answers
themselves are not in the repository, so that study was not re-run on 0.3.0.
[Protocol and per-seed data](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.json).

An early [local pilot](https://github.com/getstepdown/stepdown/blob/main/results/local-qwen-banking77-pilot/summary.md)
with a 1.7B model got 21 of 60 labels right and logged only 200 calls. Nothing was
certified, as expected at that size. It tested the adapter and says nothing about coverage.

## Everything else

All committed results, including incomplete and superseded ones, are in
[`results/`](https://github.com/getstepdown/stepdown/tree/main/results). Commit hashes in
file names refer to pre-release history.
