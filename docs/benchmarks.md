# Benchmark methodology and current results

The [real-LLM teacher results](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md) use
**Gemini 3.5 Flash-Lite** on Banking77 and CLINC150: full size, targets 1%/3%,
and three seeds, using a Free Tier project with billing disabled ($0 API spend).
The [per-seed data and protocol](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.json) record
model revisions, coverage, disagreement with the LLM, true-label error and
unseen-class fallback. These are measurements against frozen cached teacher
answers, not fresh independently sampled API calls. Conditional means state
when fewer than three seeds certified any answers. Latency is not reported
because batched routing timings are not per-request measurements.

Fast smoke results and the main TRACER comparison are **dev only,
label-as-teacher**. The separate [local-LLM pilot](https://github.com/getstepdown/stepdown/blob/main/benchmarks/LOCAL_TEACHER.md)
uses open weights and records its model name/revision.
[The round-two smoke report](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-smoke/summary.md) exercises the merged core with a certified local answer,
including compile, public evaluate, route and artifact save/load. Its synthetic
fixture is a plumbing/regression check, not a general accuracy claim.

The historical `dev-banking77` and `dev-clinc150` files were not committed.
Their stale links have been removed. Fresh round-two studies use the merged
request-level core and keep label-teacher results marked **dev only**.

## Current-main rerun and TRACER seed correction

The completed comparison pins **dc2acf02346d62e803d7d75ff403db31ae83cdf1**,
and reports [versioned results](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md)
and [per-seed novel-class failures](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md).
The comparison and generalization matrix are complete. The old comparison below
uses frozen core efdb948 and is historical, not evidence about current main.
The old 50-seed study is retained with that version; this refresh reruns the
comparison's Stepdown side (three seeds) and the remaining generalization matrix.

The [TRACER seed audit](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-tracer-seed-audit/summary.md)
([partition hashes](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-tracer-seed-audit/summary.json)) confirms
TRACER 0.3.3 accepts and records FitConfig.seed but does not forward it to the
fitter. Subsampling, splits and model RNGs remain at 42. With stable full-size
input order, the old IID rows repeat **one effective split**. Their zero standard
deviation does not demonstrate stability across three randomized fits, and
historical pooled counts now exclude duplicate repetitions. Outer novel-class
holdouts still change with seed, so the stress panels are not identical repeats.

New profiles use an explicitly named **paired input-order permutation** through
the public API; the vendor implementation remains unchanged and RNG42 stays
fixed. Three distinct train/validation/calibration membership hashes were
verified on both full datasets. Each result records the requested seed, internal
RNG, permutation mode and split hashes. This is not a claim that the broken
FitConfig.seed parameter works. Train features are encoded in stable order and
permuted afterward together with their traces, preserving cache reuse.

The versioned comparison uses Stepdown Banking77/CLINC150 at 1%/3%, seeds
0/1/2, all scenarios, and both order-seeded TRACER profiles. Runs use 15 fixed
threads on the same Mac with cached encodings and no provider calls. Novel-input
counts come directly from each TRACER configuration's per-input evaluation.


## Review corrections (current main, dev only, label-as-teacher)

CLINC150 coverage is **40.2% of all 5,500 test rows, about 49% of the
4,500 in-scope rows**, at both 1% and 3% targets (seeds 0/1/2). Older coverage
headlines are superseded. The [in-scope versus OOS error table](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md)
reports accepted counts and wrong-answer rates per seed beside TRACER. Stepdown
uses original request logs; TRACER uses separately labelled reviewer
refit. At 1%, seed 2, the refit accepted one fewer row than the original checkpoint;
its scope allocation is approximate evidence. Tuned-profile splits are unavailable.
TRACER still exceeds its target on in-scope inputs in 2/3 refits at 1% and 3/3 at 3%.

Two-class unseen-class scenarios are **N/A**, because hiding one class leaves a
single-label training log that cannot pass this task. All three seeds hid the same
class: **spam** for SMS and **positive** for sentiment. Those rows are archived
as unscored, excluded from aggregates and guards; subset-to-full remains scored.
GoEmotions is outside scored results: **multi-label not supported yet**. Its old
powerset results are [preserved as unscored artifacts](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-main-dc2acf0/unscored/goemotions-matrix/summary.md),
and zero coverage is neither a success nor a scored failure.

The empirical unseen-class fallback finding for Banking77 and CLINC150 is
**≥95% from about 10k logs**. At 3k logs, individual seeds fall to about 94%.
This is a measured operating range, not a certified shift guarantee. Products
still fails at larger sizes: its rule tier can answer novel classes before the
novelty gate. That failure remains visible and needs a core fix; the 10k finding
must not be generalized to every dataset.

## Failures: unseen classes and subset-to-full shift

The [full-size TRACER comparison: novel-class failures](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer/novel-class.md)
is a separate first-class panel for **both unseen-class and subset-to-full**,
with seeds 0/1/2 at matched error targets 1% and 3%, on Banking77 and CLINC150.
It reports novel-input counts, local coverage, wrong local answers divided by
all novel inputs, and conditional error among accepted novel inputs. Missing
measurements are marked pending; a partial panel is not a three-seed result.

Banking77 unseen-class at the 3% target already confirms the early observation
for the no-GBT TRACER profile (dev only, label-as-teacher):

| Seed | Novel inputs | TRACER local / wrong | TRACER coverage and wrong-answer rate | Stepdown local / wrong | Stepdown coverage and wrong-answer rate |
|---|---:|---:|---:|---:|---:|
| 0 | 640 | 160 / 160 | 25.00% | 14 / 14 | 2.19% |
| 1 | 640 | 177 / 177 | 27.66% | 9 / 9 | 1.41% |
| 2 | 640 | 82 / 82 | 12.81% | 1 / 1 | 0.16% |

Every local answer in these novel-class panels was wrong for **both** systems;
Stepdown reduces the observed failure frequency but does not eliminate it.
The [per-seed aggregate evidence](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer/novel-class.json)
separates profiles, datasets and targets. These observations do not establish a
population guarantee under shift. TRACER parity .97 maps to epsilon 3%; its
internal alpha=.1 differs from Stepdown delta=.05. The recovery skips GBT and
fits only the requested frontier; this is not an unmodified-default comparison.

The [completed novel-class panel](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md)
is the primary source for the order-seeded comparison. Older subset-to-full
checkpoints retained only mixed-population aggregates and cannot establish
novel-input acceptance. Replays are labelled separately: matching aggregate
counts alone cannot prove identical original per-input decisions. No raw text
is committed.


The [current merged-core smoke table](https://github.com/getstepdown/stepdown/blob/main/results/dev-smoke/summary.csv) uses a
synthetic fixture, 300 logged examples, epsilon 3%, and seeds 0/1/2. These are
**dev only, label-as-teacher** observations, not real-LLM evidence.

| Stress case | Method | Cheap coverage, mean ± std | Cheap disagreement, mean ± std | What failed |
|---|---|---:|---:|---|
| Unseen class: remove a class from logs, test that class | Small model, no fallback | 100% ± 0% | **100% ± 0%** | It answers every unfamiliar example incorrectly. |
| Subset-to-full: remove a class from logs, test all classes | Small model, no fallback | 100% ± 0% | **33.33% ± 0%** | Apparent full savings hide errors on the omitted class. |
| Unseen class | Stepdown | **0% ± 0%** | Undefined: no cheap answers | Safe fallback gives **no call replacement** in this configuration. |
| Subset-to-full | Stepdown | **0% ± 0%** | Undefined: no cheap answers | No useful cheap coverage; this is not a demonstrated savings result. |

The uncontrolled model exceeds the 3% budget in **3/3 seeds** in both stress
cases. That is an observed finite-test exceedance, not an estimate proving a
population-bound violation probability. Conversely, Stepdown's zero acceptance
must not be presented as a successful low-error replacement: its cheap error is
undefined and its fallback cost remains. The IID smoke case does not erase these
failures. The [full report](https://github.com/getstepdown/stepdown/blob/main/results/dev-smoke/summary.md) includes all methods.

Both stress cases change the input population. The compile-time calibration
claim does not cover that shift. This historical smoke table uses core
`97fe6df` and must not be attributed to the current core.

Datasets use official held-out test splits and immutable checksum-verified
sources. Banking77 and CLINC150 licenses and attribution are in
[LICENSES.md](https://github.com/getstepdown/stepdown/blob/main/benchmarks/datasets/LICENSES.md). AG News is skipped because rights
are unclear. CLINC includes OOS in the ordinary distribution, and a separate OOS
stress removes it from logs. Validation data is not used. Normalized test overlaps
are removed from train before seeded shuffling. Logged sizes are random samples,
not the first rows of class-sorted source files.

For each seed/log size/error budget, train from cached teacher outputs, compile
using the §6 public API, then route held-out test inputs. Reference labels stay
separate for teacher error and added ground-truth error. The same logged sample
is given to each baseline. The classifier baseline is TF-IDF word unigrams and
bigrams plus logistic regression. The naive threshold is fixed at 0.9. The cache
baseline uses TF-IDF cosine nearest-neighbor similarity 0.9: it is a lexical
proxy for a semantic cache, not an embedding benchmark. Neither threshold is
tuned on test data. Report this limitation beside comparisons.

Five methods are compared: teacher only, small model without fallback, naive
confidence, cache proxy and Stepdown. Stress tests include classes held out of
logs, the same subset evaluated on all classes and CLINC OOS. These are different
populations from calibration: **the compile-time guarantee does not apply**.

Outputs include coverage, conditional disagreement/UCB, accepted count, observed
seed exceedance of epsilon, added ground-truth error, modeled savings including
fallback and expected shadow costs, latency quantiles by tier, compile time,
artifact bytes and teacher repeat disagreement. Zero accepted samples have
undefined cheap error. Do not count them as evidence of a passing risk bound.
The seed exceedance interval is descriptive because datasets are shared across
seeds; it is not a certified population-bound violation rate.

Offline evaluation disables actual runtime shadows to preserve a frozen teacher
and counts their expected deployment cost analytically. The default per-call
cost is an explicit hypothetical deployment input, not a measured provider price.
Training-label expense is reported separately from ongoing deployment savings.
Inputs vary in tokens; deployment decisions need workload-weighted costs and
amortization. API latency is unavailable from batch labeling; cached lookup
quantiles are labeled accordingly and cannot substantiate API latency savings.

A random 2% of the unique inputs actually labeled gets two independent, cache-bypassed
replicate slots, compared to each other. Slots are persisted to avoid re-billing
reruns. This measures sampled repeat disagreement; it is not teacher accuracy.
Local runs use greedy constrained inference and record exact model revisions,
weight hashes and runtime versions. See the local guide for its reproducibility
limits. The Anthropic and OpenAI benchmark adapters remain mock-tested; the linked
Gemini study above provides separate real-teacher evidence.

Interpret results with their teacher source, core version, seed count, stress
cases, mean ± standard deviation, provenance and assumptions in view. A metadata
flag is a prerequisite filter, not a statistical certification. Do not copy the prototype's label-teacher numbers into headlines.
For a strong audit, run more independent replications and distinguish finite-test
noise from actual population-risk violations.

## Local-LLM pilot: a weak teacher and zero useful coverage

The [new Banking77 pilot](https://github.com/getstepdown/stepdown/blob/main/results/local-qwen-banking77-pilot/summary.md) names
`mlx-community/Qwen3-1.7B-4bit` at revision
`3b1b1768f8f8cf8351c712464f906e86c2b8269e`. It ran on the laptop using MLX,
with **$0 API spend**, 200 logs per configuration from a seeded 300-example
reservoir, 60 held-out official test examples, and seeds 0/1/2. Ground truth is
used only for evaluation. The model's constrained greedy labels are the teacher.

The local teacher gets **21/60 labels correct (35% accuracy)**. Stepdown answers
**0% cheaply** at the 3% disagreement budget in IID and both shift cases. The 200-log pilot is below the certification sample requirement by construction.
It tests the teacher adapter, and is not evidence about Stepdown coverage.
The [CSV](https://github.com/getstepdown/stepdown/blob/main/results/local-qwen-banking77-pilot/summary.csv) retains all baselines
and ground-truth errors. Dollar savings are undefined for a zero-API-cost teacher;
reports show local call avoidance instead. The small shared test set does not
establish population accuracy or a bound-violation probability.

This pilot records the pre-fix `97fe6df` core's source hash and certification unit.
The runner reads `CompileReport.certification_unit` rather than assuming group- or
request-weighted calibration. This small pilot does not support a coverage headline.

## Round-two evidence status

[Generalization matrix and scale studies](https://github.com/getstepdown/stepdown/blob/main/results/r2-generalization/summary.md)
and [matched competitor studies](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer/summary.md) explicitly mark
incomplete jobs. Missing cells are not zeros or inferred wins. The new smoke uses
1,800 logs and asserts nonzero IID coverage; the 300-log failure table above is
retained as historical core `97fe6df` evidence, not a claim about today's core.
The runner exits nonzero on unseen/OOS fallback below 95%, after saving results.
Every curve includes seed standard deviations. See [synthetic traffic](traffic.md)
for repeat-rate assumptions and [limitations](limitations.md) for known failures.

Run `python benchmarks/check_doc_numbers.py` to check local results citations.
It verifies paths, not numerical claims; numbers still require source-table review.
