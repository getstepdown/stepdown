# Real-LLM results

The [main results](results.md) use dataset labels in place of an LLM. Here the
teacher is a real model: **Gemini 3.5 Flash-Lite**, on the free tier, labelling
the logs and answering every fallback. Same harness, splits and seeds (3).

<figure class="figure" markdown>
![Answered locally: dataset labels vs a real LLM](assets/chart-teacher-light.svg#only-light){ .wide }
![Answered locally: dataset labels vs a real LLM](assets/chart-teacher-narrow-light.svg#only-light){ .narrow }
![Answered locally: dataset labels vs a real LLM](assets/chart-teacher-dark.svg#only-dark){ .wide }
![Answered locally: dataset labels vs a real LLM](assets/chart-teacher-narrow-dark.svg#only-dark){ .narrow }
</figure>

| Dataset | Budget | Answered locally | Disagreement with Gemini on local answers | Seeds over budget |
|---|---:|---:|---:|---:|
| Banking77 | 1% | 0% (nothing certified) | — | 0/3 |
| Banking77 | 3% | 18.6% (per seed 0 / 33.5 / 22.4) | 0.75% (2 seeds that certified) | 0/3 |
| CLINC150 | 1% | 18.7% ± 1.3 | 0.67% | 0/3 |
| CLINC150 | 3% | 27.4% ± 3.8 | 1.46% | 0/3 |

**The guarantee held in every cell.** Coverage was much lower than with dataset
labels (58–61% and 40%).
Source: [results](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md),
[review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md).

## Why coverage fell: the LLM disagrees with itself

Stepdown can only answer locally where the LLM gives the same answer to similar
requests. Gemini Flash-Lite often doesn't:

| Pairs of near-identical inputs (TF-IDF cosine ≥ 0.9) | Banking77 | CLINC150 |
|---|---:|---:|
| Dataset labels differ | 4.0% | 1.0% |
| Gemini labels differ | **14.5%** | **6.9%** |

Asked again at temperature 0, it changed its answer for 10–15% of the very
same inputs (partial live check, 210 rows).

A controlled experiment separates *wrong* from *inconsistent*. Two synthetic
teachers were built from Gemini's own error pattern on Banking77:

| Teacher | Wrong vs dataset labels | Answered locally at 1% | at 3% |
|---|---:|---:|---:|
| Dataset labels | 0% | 57.9% | 60.9% |
| Consistent: each class always gets Gemini's most common answer for it | 5.2% | 58.1% | 61.5% |
| Real Gemini | 22.1% | 0% | 18.6% |
| Random: Gemini's error pattern, drawn independently per request | 23.2% | 0% | 0% |

A teacher that is wrong but consistent is certified as well as the dataset
labels. One that contradicts itself can't be, by design. Better label
definitions, a stronger model or a more consistent prompt raise the ceiling;
Stepdown can't. Source: [review §3](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md#3-why-did-coverage-collapse).

## Accuracy against the dataset labels

Gemini Flash-Lite, prompted with bare label names, disagreed with the datasets'
own labels on 22.1% of Banking77 and 13.3% of CLINC150 test rows. Stepdown
measures agreement with your LLM, so local answers inherit its mistakes. On the
requests it did answer, local answers disagreed with the dataset labels on 2.9%
(Banking77, 3% budget) and 1.1% (CLINC150, 1% budget): the routes were switched
on where Gemini is consistent, which is also where it tends to be right.

## Was batching the cause?

The labels were collected 100 inputs per request. A partial live check on the
free tier (103 Banking77 rows) found one-at-a-time calls no more accurate: 26.2%
error, against 24.3% in batches of 20 and 28.2% in batches of 100 (paired test
p ≈ 0.73). Error was also flat across positions in a batch.
Source: [review §2](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md#2-how-much-of-the-22--13-error-is-our-setup).

## Check your own LLM first

`stepdown audit` reports how often your logged answers disagree on repeated and
near-identical inputs, before you compile anything. See [Audit your logs](RUNBOOK_AUDIT.md).
