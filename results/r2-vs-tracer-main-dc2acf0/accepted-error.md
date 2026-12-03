# TRACER versus Stepdown: actual accepted-test error

Stage (b): **complete**.
Core commit: dc2acf02346d62e803d7d75ff403db31ae83cdf1

**DEV ONLY — dataset labels as teacher; API $0.** Results update from completed checkpoints only.
[Per-seed novel-class coverage and wrong-answer rates for both stress cases](novel-class.md).
A partial panel is not a completed three-seed comparison. The full default TRACER run
was stopped in a pathological gradient-boosting fit; its completed seed-0 IID results
are preserved separately. Recovery profiles use documented skip_candidates=('gbt',)
and a requested-target-only frontier; they are not called unmodified defaults.

Error means teacher disagreement **among accepted test requests**, not total-output error.
Mean ± sample std is across defined per-seed rates; zero-acceptance error is undefined.
Stepdown uses the exact same completed seeds, outer pools and requested error budget.
The pooled numerator/denominator is included for auditing. TRACER's parity .99/.97
maps to error 1%/3%. Its .90 default diagnostic has no scheduled Stepdown 10% comparator.
TRACER 0.3.3 internally uses alpha=.1; Stepdown uses delta=.05; confidence levels differ.
CLINC's official full test includes an OOS class-prior shift and is not strict IID.
TRACER 0.3.3 ignores FitConfig.seed: historical stable-order IID repetitions are one effective split, not three seeds. Stress holdouts can still vary. New order-seeded profiles explicitly permute paired inputs; model RNG stays 42.

## iid (official split; CLINC OOS-prior shift)

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| banking77 / tracer-no-gbt-order-seeded | 1% | 3/3 | 56.50% ± 9.71% | 0.98% ± 0.23% | 1/3 | 57.91% ± 1.63% | 0.88% ± 0.10% | 0/3 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 3/3 | 40.69% ± 35.70% | 0.99% ± 0.32% | 1/2 | 57.91% ± 1.63% | 0.88% ± 0.10% | 0/3 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 3/3 | 83.53% ± 3.74% | 2.60% ± 0.65% | 1/3 | 60.92% ± 0.95% | 1.19% ± 0.13% | 0/3 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 3/3 | 76.28% ± 10.39% | 1.96% ± 0.61% | 0/3 | 60.92% ± 0.95% | 1.19% ± 0.13% | 0/3 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 3/3 | 72.07% ± 5.35% | 3.21% ± 1.19% | 3/3 | 40.25% ± 0.64% | 0.69% ± 0.05% | 0/3 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 3/3 | 68.24% ± 11.95% | 3.06% ± 1.43% | 3/3 | 40.25% ± 0.64% | 0.69% ± 0.05% | 0/3 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 3/3 | 87.07% ± 2.13% | 9.45% ± 0.92% | 3/3 | 40.25% ± 0.64% | 0.69% ± 0.05% | 0/3 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 3/3 | 87.07% ± 2.13% | 9.45% ± 0.92% | 3/3 | 40.25% ± 0.64% | 0.69% ± 0.05% | 0/3 |
## clinc-oos — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| clinc150 / tracer-no-gbt-order-seeded | 1% | 3/3 | 6.83% ± 4.99% | 100.00% ± 0.00% | 3/3 | 0.30% ± 0.00% | 100.00% ± 0.00% | 3/3 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 3/3 | 6.83% ± 4.99% | 100.00% ± 0.00% | 3/3 | 0.30% ± 0.00% | 100.00% ± 0.00% | 3/3 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 3/3 | 30.40% ± 2.07% | 100.00% ± 0.00% | 3/3 | 0.30% ± 0.00% | 100.00% ± 0.00% | 3/3 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 3/3 | 30.40% ± 2.07% | 100.00% ± 0.00% | 3/3 | 0.30% ± 0.00% | 100.00% ± 0.00% | 3/3 |
## subset-to-full — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 43.21% ± 0.00% | 0.83% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 43.21% ± 0.00% | 0.83% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 66.49% ± 0.00% | 6.35% ± 0.00% | 1/1 | 43.21% ± 0.00% | 0.83% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 66.49% ± 0.00% | 6.35% ± 0.00% | 1/1 | 43.21% ± 0.00% | 0.83% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 67.37% ± 0.00% | 8.00% ± 0.00% | 1/1 | 48.44% ± 0.00% | 1.81% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 67.37% ± 0.00% | 8.00% ± 0.00% | 1/1 | 48.44% ± 0.00% | 1.81% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 78.21% ± 0.00% | 13.53% ± 0.00% | 1/1 | 48.96% ± 0.00% | 1.86% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 78.21% ± 0.00% | 13.53% ± 0.00% | 1/1 | 48.96% ± 0.00% | 1.86% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 34.03% ± 0.00% | 3.44% ± 0.00% | 1/1 | 49.38% ± 0.00% | 1.78% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 49.38% ± 0.00% | 1.78% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 78.73% ± 0.00% | 12.41% ± 0.00% | 1/1 | 49.38% ± 0.00% | 1.78% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 78.73% ± 0.00% | 12.41% ± 0.00% | 1/1 | 49.38% ± 0.00% | 1.78% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 56.89% ± 0.00% | 3.42% ± 0.00% | 1/1 | 31.44% ± 0.00% | 0.69% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 56.89% ± 0.00% | 3.42% ± 0.00% | 1/1 | 31.44% ± 0.00% | 0.69% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 80.58% ± 0.00% | 19.54% ± 0.00% | 1/1 | 31.44% ± 0.00% | 0.69% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 80.58% ± 0.00% | 19.54% ± 0.00% | 1/1 | 31.44% ± 0.00% | 0.69% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 65.33% ± 0.00% | 9.21% ± 0.00% | 1/1 | 31.93% ± 0.00% | 1.31% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 65.33% ± 0.00% | 9.21% ± 0.00% | 1/1 | 31.93% ± 0.00% | 1.31% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 85.36% ± 0.00% | 23.28% ± 0.00% | 1/1 | 31.93% ± 0.00% | 1.31% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 85.36% ± 0.00% | 23.28% ± 0.00% | 1/1 | 31.93% ± 0.00% | 1.31% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 63.62% ± 0.00% | 9.60% ± 0.00% | 1/1 | 32.25% ± 0.00% | 1.69% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 63.62% ± 0.00% | 9.60% ± 0.00% | 1/1 | 32.25% ± 0.00% | 1.69% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 80.38% ± 0.00% | 20.00% ± 0.00% | 1/1 | 32.25% ± 0.00% | 1.69% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 80.38% ± 0.00% | 20.00% ± 0.00% | 1/1 | 32.25% ± 0.00% | 1.69% ± 0.00% | 0/1 |
## unseen-class — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 15.16% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 15.16% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 21.88% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.56% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 21.88% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.56% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 40.16% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.56% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 40.16% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.56% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 1% | 1/3 | 4.69% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded | 3% | 1/3 | 37.19% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 37.19% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 4.09% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.43% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 4.09% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.43% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 51.61% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.43% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 51.61% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.43% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 22.90% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.08% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 22.90% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.08% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 66.34% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.08% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 66.34% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.08% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 1% | 1/3 | 26.77% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.61% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 1% | 1/3 | 26.77% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.61% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded | 3% | 1/3 | 57.85% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.61% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-order-seeded-tuned | 3% | 1/3 | 57.85% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.61% ± 0.00% | 100.00% ± 0.00% | 1/1 |

[CLINC150 in-scope versus out-of-scope error split](scope-breakdown.md).

## Pooled accepted errors / accepted count

| Dataset / profile / scenario | Error budget | TRACER | Stepdown |
|---|---:|---|---|
| banking77 / tracer-no-gbt-order-seeded / iid | 1% | 52/5221 | 47/5351 |
| banking77 / tracer-no-gbt-order-seeded-tuned / iid | 1% | 38/3760 | 47/5351 |
| banking77 / tracer-no-gbt-order-seeded / iid | 3% | 202/7718 | 67/5629 |
| banking77 / tracer-no-gbt-order-seeded-tuned / iid | 3% | 142/7048 | 67/5629 |
| clinc150 / tracer-no-gbt-order-seeded / iid | 1% | 388/11891 | 46/6641 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / iid | 1% | 362/11260 | 46/6641 |
| clinc150 / tracer-no-gbt-order-seeded / iid | 3% | 1359/14366 | 46/6641 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / iid | 3% | 1359/14366 | 46/6641 |
| clinc150 / tracer-no-gbt-order-seeded / clinc-oos | 1% | 205/205 | 9/9 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / clinc-oos | 1% | 205/205 | 9/9 |
| clinc150 / tracer-no-gbt-order-seeded / clinc-oos | 3% | 912/912 | 9/9 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / clinc-oos | 3% | 912/912 | 9/9 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 0/0 | 11/1331 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 0/0 | 11/1331 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 130/2048 | 11/1331 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 130/2048 | 11/1331 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 166/2075 | 27/1492 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 166/2075 | 27/1492 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 326/2409 | 28/1508 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 326/2409 | 28/1508 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 36/1048 | 27/1521 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 0/0 | 27/1521 |
| banking77 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 301/2425 | 27/1521 |
| banking77 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 301/2425 | 27/1521 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 107/3129 | 12/1729 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 107/3129 | 12/1729 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 866/4432 | 12/1729 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 866/4432 | 12/1729 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 331/3593 | 23/1756 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 331/3593 | 23/1756 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 1093/4695 | 23/1756 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 1093/4695 | 23/1756 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 1% | 336/3499 | 30/1774 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 1% | 336/3499 | 30/1774 |
| clinc150 / tracer-no-gbt-order-seeded / subset-to-full | 3% | 884/4421 | 30/1774 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / subset-to-full | 3% | 884/4421 | 30/1774 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 1% | 0/0 | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 0/0 | 1/1 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 3% | 97/97 | 1/1 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 97/97 | 1/1 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 1% | 140/140 | 10/10 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 140/140 | 10/10 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 3% | 257/257 | 10/10 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 257/257 | 10/10 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 1% | 30/30 | 9/9 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 0/0 | 9/9 |
| banking77 / tracer-no-gbt-order-seeded / unseen-class | 3% | 238/238 | 9/9 |
| banking77 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 238/238 | 9/9 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 1% | 38/38 | 4/4 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 38/38 | 4/4 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 3% | 480/480 | 4/4 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 480/480 | 4/4 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 1% | 213/213 | 10/10 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 213/213 | 10/10 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 3% | 617/617 | 10/10 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 617/617 | 10/10 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 1% | 249/249 | 15/15 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 1% | 249/249 | 15/15 |
| clinc150 / tracer-no-gbt-order-seeded / unseen-class | 3% | 538/538 | 15/15 |
| clinc150 / tracer-no-gbt-order-seeded-tuned / unseen-class | 3% | 538/538 | 15/15 |
