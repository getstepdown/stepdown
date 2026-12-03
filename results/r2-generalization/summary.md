# Round-two generalization — development only

Status: **in progress** until every requested matrix and scale job is present.
Teacher: dataset labels; no LLM-headline claim. API spend $0. AG News is
excluded because its source license remains unknown. No matrix cell is inferred.

| Study | Dataset | Status | Table |
|---|---|---|---|
| banking77-full | banking77 | completed selected configs | [full report](../dev/r2-generalization/banking77-full/summary.md) |

## Scale study: observed accepted-test disagreement above epsilon

These are **finite-test exceedances**, not identified population-bound violations.
The CP interval is descriptive: seeds reuse a fixed corpus and held-out test set.
No accepted traffic gives undefined error; its seeds are excluded from the conditional
denominator and explicitly counted below. Lexical-only scale results cannot certify
the embedding configuration. A population failure probability <=delta is not established.

| Dataset | epsilon | Seeds | Accepted seeds | Exceedances | Rate | Descriptive CP95 | Coverage mean ± std |
|---|---:|---:|---:|---:|---:|---|---|

## First completed full-size study: Banking77, five seeds

**The five-seed 1% checkpoint misses 50% mean coverage.** The first three seeds
reproduce the earlier favorable result; seeds 3 and 4 expose power instability.
The official source has 10,003 training rows; core-normalized test overlap removal
leaves 9,978. These are full cleaned logs, not a claim of >=10k retained logs.
No encoder/model/gate constant was tuned on these test results. API spend $0.

| Scenario | epsilon | Actual logged range | Coverage mean ± std | Accepted-test disagreement mean ± std | Seeds with accepted traffic | Lowest fallback |
|---|---:|---|---|---|---:|---:|
| iid | 1.0% | 9978–9978 | 46.16% ± 17.13% | 0.65% ± 0.30% | 5/5 | 39.25% |
| iid | 3.0% | 9978–9978 | 66.64% ± 1.48% | 1.82% ± 0.12% | 5/5 | 32.27% |
| unseen-class | 1.0% | 7796–7912 | 1.03% ± 1.17% | 100.00% ± 0.00% | 4/5 | 97.03% |
| unseen-class | 3.0% | 7796–7912 | 2.75% ± 1.25% | 100.00% ± 0.00% | 5/5 | 95.62% |
| subset-to-full | 1.0% | 7796–7912 | 35.77% ± 20.06% | 1.36% ± 0.64% | 4/5 | 53.67% |
| subset-to-full | 3.0% | 7796–7912 | 53.03% ± 1.61% | 2.80% ± 0.72% | 5/5 | 45.55% |

Every accepted unseen-class answer in this run disagrees with its teacher.
The >=95% fallback guard passes all five seeds, but the accepted shifted answers
are still wrong; passing the guard is not a shift guarantee. Subset-to-full
errors above the budget are retained. Zero-acceptance seeds have undefined cheap
error and are excluded only from the conditional-error mean, with their count
shown. The full-size stress pools vary by held-out classes, so the table combines
the predeclared `all` setting while showing actual log ranges; the source report
also lists each actual size. This is not the requested full matrix or 50-seed study.

[All methods, plots and per-seed aggregates](../dev/r2-generalization/banking77-full/summary.md).
