# Results

!!! warning "Read this first"
    These results use the datasets' **labels in place of an LLM**, on the official
    test splits, with 3 seeds. Unless a table says otherwise they use the
    **embedding tier** (`stepdown[embed]`, BGE-small). Results with a real LLM
    as the teacher are on [Real-LLM results](real-llm.md). They are benchmarks on
    public intent datasets, not production traffic. Coverage, unseen categories,
    log size, TF-IDF only and latency were measured again on **Stepdown 0.3.0**.
    The TRACER runs and the products study are older, from before 0.1.0.

## Coverage within the budget

<figure class="figure" markdown>
![Share of requests answered locally](assets/chart-coverage-light.svg#only-light){ .wide }
![Share of requests answered locally](assets/chart-coverage-narrow-light.svg#only-light){ .narrow }
![Share of requests answered locally](assets/chart-coverage-dark.svg#only-dark){ .wide }
![Share of requests answered locally](assets/chart-coverage-narrow-dark.svg#only-dark){ .narrow }
</figure>

| Dataset | Logged calls | Test rows | Budget | Answered locally (mean ± sd) | Disagreement on local answers | Seeds over budget |
|---|---:|---:|---:|---:|---:|---:|
| Banking77 (77 intents) | 9,978 | 3,080 | 1% | **57.9%** ± 1.7 | 0.90% | 0/3 |
| Banking77 | 9,978 | 3,080 | 3% | 60.9% ± 1.2 | 1.21% | 0/3 |
| CLINC150 (151 intents) | 15,080 | 5,500 | 1% | **40.2%** ± 0.6 | 0.69% | 0/3 |
| CLINC150 | 15,080 | 5,500 | 3% | 40.2% ± 0.6 | 0.69% | 0/3 |

CLINC150's test set includes 1,000 out-of-scope rows. Of the 4,500 in-scope rows,
Stepdown answers about 49%.
Source: 0.3.0 reports for [Banking77](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/banking77/summary.md) and
[CLINC150](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/clinc150/summary.md);
[in-scope vs out-of-scope errors](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md).

## Without the embedding tier

Plain `pip install stepdown` uses TF-IDF features only. Same data and seeds,
0.3.0, answered locally per seed (0 / 1 / 2):

| Dataset | Budget | TF-IDF only | With embeddings (mean) |
|---|---:|---|---:|
| Banking77 | 1% | 0 / 21.6 / 0% | 57.9% |
| Banking77 | 3% | 53.3 / 21.6 / 21.1% | 60.9% |
| CLINC150 | 1% | 0 / 0 / 0% | 40.2% |
| CLINC150 | 3% | 56.6 / 58.9 / 56.2% | 40.2% |

At a 1% budget, TF-IDF alone certified nothing in 5 of 6 runs.

**Its CLINC150 coverage at 3% came with a missed budget.** Test disagreement was 3.2%,
3.8% and 3.5%, over 3% on all 3 seeds. Out-of-scope requests are 18% of the test set
but 0.7% of the logs, so this is not traffic like the logs. On in-scope requests
disagreement was 1.7–2.0%; the rest came from 48–61 out-of-scope requests answered
locally, nearly all wrong. The embedding tier sends almost all of those back, and none
of its runs on this page went over budget on ordinary test traffic. On Banking77 at 1%, the one seed that
certified measured 1.2% on the test set (8 of 666).
Source: [script](https://github.com/getstepdown/stepdown/blob/main/benchmarks/release_extras.py),
[output](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/extras.json).

## How much data you need

Answered locally per seed (0 / 1 / 2), by number of logged calls:

| Dataset | Logged calls | 1% budget | 3% budget |
|---|---:|---|---|
| Banking77 | 1,000 | 0 / 0 / 0% | 0 / 0 / 0% |
| Banking77 | 3,000 | 0 / 47.6 / 0% | 53.0 / 54.9 / 56.9% |
| Banking77 | 9,978 | 59.2 / 56.0 / 58.6% | 60.4 / 60.0 / 62.2% |
| CLINC150 | 1,000 | 0 / 0 / 0% | 0 / 0 / 0% |
| CLINC150 | 3,000 | 36.6 / 0 / 0% | 40.1 / 45.9 / 41.3% |
| CLINC150 | 10,000 | 44.3 / 0 / 39.5% | 45.5 / 0 / 41.9% |
| CLINC150 | 15,080 | 40.2 / 39.6 / 40.9% | 40.2 / 39.6 / 40.9% |

A 0 means the first test in the fixed sequence failed, so nothing was switched
on. Plan on about 10,000 logged calls per step.
Source: 0.3.0 reports for [Banking77](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/banking77-sizes/summary.csv) and
[CLINC150](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/clinc150-sizes/summary.csv).

## Unseen categories

Some categories are held out of the logs entirely. Any local answer to such a
request is wrong, so the right behaviour is to send it to the LLM.

<figure class="figure" markdown>
![Requests from unseen categories sent back to the LLM](assets/chart-unseen-light.svg#only-light){ .wide }
![Requests from unseen categories sent back to the LLM](assets/chart-unseen-narrow-light.svg#only-light){ .narrow }
![Requests from unseen categories sent back to the LLM](assets/chart-unseen-dark.svg#only-dark){ .wide }
![Requests from unseen categories sent back to the LLM](assets/chart-unseen-narrow-dark.svg#only-dark){ .narrow }
</figure>

| Dataset | Budget | Stepdown answered locally | TRACER 0.3.3 answered locally |
|---|---:|---:|---:|
| Banking77 | 1% | 1.0% | 8.9% |
| Banking77 | 3% | 1.0% | 30.8% |
| CLINC150 | 1% | 1.0% | 17.9% |
| CLINC150 | 3% | 1.0% | 58.6% |

Mean of 3 seeds; TRACER's default order-seeded profile without gradient-boosted
trees. Stepdown's column is the same on 0.3.0. Source: [novel-class comparison](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md).

## Ordinary traffic against TRACER

* **Where TRACER does better:** on Banking77 at a 3% budget it answers 83.5%
  locally vs Stepdown's 60.9%, and stayed within its target on 2 of 3 seeds.
* **CLINC150 at 3%:** TRACER exceeded its own error target on 3 of 3 seeds
  (3.0–4.2% on in-scope rows). Stepdown stayed at 0.5–0.6%.

These are against TRACER's PyPI release, 0.3.3. Its unreleased `main` adds a
held-out bound. Source: [accepted error](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md),
[review](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#14-other-stage-b-observations);
protocol on [Comparison](comparison.md).

## Near-duplicate categories (products)

On a 10-category product dataset, held-out categories went back to the LLM
≥95% of the time on 17 of 20 held-out category pairs at both budgets. The 3
misses each held out fridge-freezers while fridges or freezers remained in the
logs: phrase rules sent those requests to the sibling category, and fallback
dropped to 92–94%. Gating phrase rules on familiarity fixed the original three
test pairs (95.1–100%), at a cost: ordinary-traffic coverage fell from about 79%
to 46.9%. Sources: [review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-53.md#4-do-the-20-pair-sibling-holdouts-now-pass-95),
[study](https://github.com/getstepdown/stepdown/blob/main/reviews/round3-familiarity.md#results-uci_products-dev-only-dataset-labels-as-teacher),
[earlier review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-44.md).

## Speed and a plain cache

* **Latency:** one `route()` call on Banking77, one thread, embedding tier. The LLM call
  itself is not included for fallbacks.

    | Machine | Version | Median | p95 | p99 |
    |---|---|---:|---:|---:|
    | Cloud VM, 2.3 GHz Intel Xeon | 0.3.0 | 15.7 ms | 23.3 ms | 32.2 ms |
    | Apple laptop | 0.1.0 | 6.9 ms | 16.9 ms | 28.6 ms |

* **Exact-match cache:** on Banking77, 99.7% of logged inputs are distinct, so a
  plain cache would answer 0% of the test requests.

Source: [0.3.0 output](https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/extras.json),
[0.1.0 output](https://github.com/getstepdown/stepdown/blob/main/reviews/sim/hnfaq/latency_cache.json).

## More

* Methodology, stress tests and review corrections: [Benchmark methodology](benchmarks.md).
* Every committed result: [`results/`](https://github.com/getstepdown/stepdown/tree/main/results).
