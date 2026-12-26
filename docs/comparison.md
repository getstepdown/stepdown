# Stepdown, TRACER and BARGAIN

TRACER and BARGAIN came first and are close to what Stepdown does. Stepdown does not
claim to be the first tool of its kind, or faster or better without a matched test.

| System | How it works | Read this before comparing numbers |
|---|---|---|
| Stepdown 0.3.0 | Exact table, phrase rules, small classifier. Each route is certified on held-out logs, and monitored in production. | The budget covers disagreement among **local** answers, on traffic like your logs. |
| TRACER 0.3.3 | Searches over small models, gates them on agreement, refits as traffic arrives. | Its paper, older versions and unreleased `main` use different bounds. |
| BARGAIN 0.1.3 | Asks the LLM about chosen items to set a cascade threshold for a batch. | Its target is accuracy over the **whole batch**, which can allow more local answers. |
| Exact or semantic cache | Reuses stored answers. | Simplest for repeats. A similarity threshold and stale answers still cause errors. |
| Small model without a gate | Answers everything locally. | 100% coverage, and every request from a new category is answered wrongly. |

## Results against TRACER

Same embedding features, seeds and test rows, dataset labels as the teacher, mean of
3 seeds. TRACER ran in its default profile without gradient-boosted trees.

* **TRACER covers more** on ordinary Banking77 traffic at a 3% budget: 83.5% against
  60.9%. It stayed within its target on 2 of 3 seeds.
* **On CLINC150 at 3%**, TRACER went over its own error target on all 3 seeds (3.0–4.2%
  on in-scope rows). Stepdown stayed at 0.5–0.6%.
* **On categories missing from the logs**, TRACER answered 8.9–58.6% locally, all wrong.
  Stepdown answered about 1%.

Tables: [accepted error](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md),
[unseen categories](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md),
[in-scope and out-of-scope](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md).
Setup and caveats: [methodology](benchmarks.md#the-tracer-comparison).

[TRACER's authors](https://tracerml.ai/research/tracer-oss/) report 83.2% coverage on
Banking77 at 95.9% agreement, with their own teacher and setup, so that number cannot be
set next to Stepdown's. TRACER also searches more model types and refits itself, which
Stepdown does not.

## BARGAIN

[BARGAIN](https://github.com/ucbepic/BARGAIN) works with your own local and LLM
functions, not only with paid APIs. It was not benchmarked here, so there is no claim
about which one answers more. Pick it if you process fixed batches and care about total
accuracy. Pick Stepdown if requests arrive one by one and you want a limit on how often a
local answer differs from your LLM.
