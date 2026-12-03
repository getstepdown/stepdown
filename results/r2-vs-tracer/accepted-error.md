# TRACER versus Stepdown: actual accepted-test error

Stage (b): **in progress / incomplete**.
Core commit: historical frozen core; not current main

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
| banking77 / tracer-default | 1% | 1/3 (1 effective split) | 57.89% (one split) | 0.73% (one split) | 0/1 | 57.21% ± 0.00% | 0.68% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 1% | 3/3 (1 effective split) | 57.89% (one split) | 0.73% (one split) | 0/1 | 37.23% ± 32.27% | 0.64% ± 0.06% | 0/2 |
| banking77 / tracer-no-gbt-tuned | 1% | 3/3 (1 effective split) | 57.89% (one split) | 0.73% (one split) | 0/1 | 37.23% ± 32.27% | 0.64% ± 0.06% | 0/2 |
| banking77 / tracer-default | 3% | 1/3 (1 effective split) | 84.22% (one split) | 2.12% (one split) | 0/1 | 57.76% ± 0.00% | 1.57% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 3% | 3/3 (1 effective split) | 84.22% (one split) | 2.12% (one split) | 0/1 | 58.34% ± 0.68% | 1.60% ± 0.02% | 0/3 |
| banking77 / tracer-no-gbt-tuned | 3% | 3/3 (1 effective split) | 84.22% (one split) | 2.12% (one split) | 0/1 | 58.34% ± 0.68% | 1.60% ± 0.02% | 0/3 |
| banking77 / tracer-default | 10% | 1/3 (1 effective split) | 99.58% (one split) | 7.89% (one split) | 0/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt | 10% | 3/3 (1 effective split) | 99.58% (one split) | 7.89% (one split) | 0/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 3/3 (1 effective split) | 99.58% (one split) | 7.89% (one split) | 0/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 3/3 (1 effective split) | 73.53% (one split) | 3.04% (one split) | 1/1 | 42.15% ± 0.51% | 0.62% ± 0.02% | 0/3 |
| clinc150 / tracer-no-gbt-tuned | 1% | 3/3 (1 effective split) | 73.53% (one split) | 3.04% (one split) | 1/1 | 42.15% ± 0.51% | 0.62% ± 0.02% | 0/3 |
| clinc150 / tracer-no-gbt | 3% | 3/3 (1 effective split) | 86.49% (one split) | 7.97% (one split) | 1/1 | 36.90% ± 0.81% | 0.90% ± 0.09% | 0/3 |
| clinc150 / tracer-no-gbt-tuned | 3% | 3/3 (1 effective split) | 86.49% (one split) | 7.97% (one split) | 1/1 | 36.90% ± 0.81% | 0.90% ± 0.09% | 0/3 |
| clinc150 / tracer-no-gbt | 10% | 3/3 (1 effective split) | 98.87% (one split) | 15.91% (one split) | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt-tuned | 10% | 3/3 (1 effective split) | 98.87% (one split) | 15.91% (one split) | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
## clinc-oos — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| clinc150 / tracer-no-gbt | 1% | 3/3 | 10.10% ± 0.00% | 100.00% ± 0.00% | 3/3 | 0.27% ± 0.12% | 100.00% ± 0.00% | 3/3 |
| clinc150 / tracer-no-gbt | 3% | 3/3 | 43.60% ± 0.00% | 100.00% ± 0.00% | 3/3 | 0.33% ± 0.06% | 100.00% ± 0.00% | 3/3 |
| clinc150 / tracer-no-gbt | 10% | 3/3 | 64.00% ± 0.00% | 100.00% ± 0.00% | 3/3 | not scheduled / pending | not scheduled / pending | 0/0 |
## subset-to-full — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| banking77 / tracer-no-gbt | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 38.70% ± 0.00% | 0.76% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 38.70% ± 0.00% | 0.76% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 68.02% ± 0.00% | 5.78% ± 0.00% | 1/1 | 42.14% ± 0.00% | 1.69% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 68.02% ± 0.00% | 5.78% ± 0.00% | 1/1 | 42.14% ± 0.00% | 1.69% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 98.05% ± 0.00% | 25.89% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 98.05% ± 0.00% | 25.89% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt | 1% | 1/3 | 30.32% ± 0.00% | 2.46% ± 0.00% | 1/1 | 0.00% ± 0.00% | undefined | 0/0 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 30.32% ± 0.00% | 2.46% ± 0.00% | 1/1 | 0.00% ± 0.00% | undefined | 0/0 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 69.71% ± 0.00% | 9.97% ± 0.00% | 1/1 | 47.69% ± 0.00% | 2.59% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 69.71% ± 0.00% | 9.97% ± 0.00% | 1/1 | 47.69% ± 0.00% | 2.59% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 97.27% ± 0.00% | 25.60% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 97.27% ± 0.00% | 25.60% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt | 1% | 1/3 | 19.68% ± 0.00% | 0.83% ± 0.00% | 0/1 | 47.44% ± 0.00% | 1.57% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 19.68% ± 0.00% | 0.83% ± 0.00% | 0/1 | 47.44% ± 0.00% | 1.57% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 71.30% ± 0.00% | 9.24% ± 0.00% | 1/1 | 51.40% ± 0.00% | 2.53% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 71.30% ± 0.00% | 9.24% ± 0.00% | 1/1 | 51.40% ± 0.00% | 2.53% ± 0.00% | 0/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 95.23% ± 0.00% | 23.08% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 95.23% ± 0.00% | 23.08% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 59.27% ± 0.00% | 4.57% ± 0.00% | 1/1 | 32.09% ± 0.00% | 0.45% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 85.67% ± 0.00% | 23.88% ± 0.00% | 1/1 | 22.71% ± 0.00% | 0.48% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 98.87% ± 0.00% | 32.48% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 66.82% ± 0.00% | 9.77% ± 0.00% | 1/1 | 34.49% ± 0.00% | 1.74% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 84.18% ± 0.00% | 21.86% ± 0.00% | 1/1 | 26.93% ± 0.00% | 1.22% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 97.49% ± 0.00% | 30.90% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 59.64% ± 0.00% | 7.77% ± 0.00% | 1/1 | 36.07% ± 0.00% | 3.02% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 81.71% ± 0.00% | 20.58% ± 0.00% | 1/1 | 27.20% ± 0.00% | 1.80% ± 0.00% | 0/1 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 99.20% ± 0.00% | 31.05% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
## unseen-class — shift diagnostic

| Dataset / profile | Max accepted error | Seeds | TRACER coverage | TRACER actual error | Above target | Stepdown coverage | Stepdown actual error | Above target |
|---|---:|---|---|---|---|---|---|---|
| banking77 / tracer-no-gbt | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 0.00% ± 0.00% | undefined | 0/0 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 12.81% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 12.81% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.16% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 92.19% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 92.19% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt | 1% | 1/3 | 2.81% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.00% ± 0.00% | undefined | 0/0 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 2.81% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.00% ± 0.00% | undefined | 0/0 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 27.66% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 27.66% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 88.12% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 88.12% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt | 1% | 1/3 | 0.62% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 1% | 1/3 | 0.62% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.41% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 3% | 1/3 | 25.00% ± 0.00% | 100.00% ± 0.00% | 1/1 | 2.19% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt-tuned | 3% | 1/3 | 25.00% ± 0.00% | 100.00% ± 0.00% | 1/1 | 2.19% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| banking77 / tracer-no-gbt | 10% | 1/3 | 77.97% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| banking77 / tracer-no-gbt-tuned | 10% | 1/3 | 77.97% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 7.20% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.32% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 65.16% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.00% ± 0.00% | undefined | 0/0 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 99.46% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 23.44% ± 0.00% | 100.00% ± 0.00% | 1/1 | 2.15% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-tuned | 1% | 1/3 | 23.44% ± 0.00% | 100.00% ± 0.00% | 1/1 | 2.15% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 61.51% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.65% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt-tuned | 3% | 1/3 | 61.51% ± 0.00% | 100.00% ± 0.00% | 1/1 | 0.65% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 96.88% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt-tuned | 10% | 1/3 | 96.88% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |
| clinc150 / tracer-no-gbt | 1% | 1/3 | 18.60% ± 0.00% | 100.00% ± 0.00% | 1/1 | 4.62% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 3% | 1/3 | 60.32% ± 0.00% | 100.00% ± 0.00% | 1/1 | 1.40% ± 0.00% | 100.00% ± 0.00% | 1/1 |
| clinc150 / tracer-no-gbt | 10% | 1/3 | 99.89% ± 0.00% | 100.00% ± 0.00% | 1/1 | not scheduled / pending | not scheduled / pending | 0/0 |

## Pooled accepted errors / accepted count

| Dataset / profile / scenario | Error budget | TRACER | Stepdown |
|---|---:|---|---|
| banking77 / tracer-default / iid | 1% | 13/1783 | 12/1762 |
| banking77 / tracer-no-gbt / iid | 1% | 13/1783 | 22/3440 |
| banking77 / tracer-no-gbt-tuned / iid | 1% | 13/1783 | 22/3440 |
| banking77 / tracer-default / iid | 3% | 55/2594 | 28/1779 |
| banking77 / tracer-no-gbt / iid | 3% | 55/2594 | 86/5391 |
| banking77 / tracer-no-gbt-tuned / iid | 3% | 55/2594 | 86/5391 |
| banking77 / tracer-default / iid | 10% | 242/3067 | 0/0 |
| banking77 / tracer-no-gbt / iid | 10% | 242/3067 | 0/0 |
| banking77 / tracer-no-gbt-tuned / iid | 10% | 242/3067 | 0/0 |
| clinc150 / tracer-no-gbt / iid | 1% | 123/4044 | 43/6955 |
| clinc150 / tracer-no-gbt-tuned / iid | 1% | 123/4044 | 43/6955 |
| clinc150 / tracer-no-gbt / iid | 3% | 379/4757 | 55/6088 |
| clinc150 / tracer-no-gbt-tuned / iid | 3% | 379/4757 | 55/6088 |
| clinc150 / tracer-no-gbt / iid | 10% | 865/5438 | 0/0 |
| clinc150 / tracer-no-gbt-tuned / iid | 10% | 865/5438 | 0/0 |
| clinc150 / tracer-no-gbt / clinc-oos | 1% | 303/303 | 8/8 |
| clinc150 / tracer-no-gbt / clinc-oos | 3% | 1308/1308 | 10/10 |
| clinc150 / tracer-no-gbt / clinc-oos | 10% | 1920/1920 | 0/0 |
| banking77 / tracer-no-gbt / subset-to-full | 1% | 0/0 | 9/1192 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 1% | 0/0 | 9/1192 |
| banking77 / tracer-no-gbt / subset-to-full | 3% | 121/2095 | 22/1298 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 3% | 121/2095 | 22/1298 |
| banking77 / tracer-no-gbt / subset-to-full | 10% | 782/3020 | 0/0 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 10% | 782/3020 | 0/0 |
| banking77 / tracer-no-gbt / subset-to-full | 1% | 23/934 | 0/0 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 1% | 23/934 | 0/0 |
| banking77 / tracer-no-gbt / subset-to-full | 3% | 214/2147 | 38/1469 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 3% | 214/2147 | 38/1469 |
| banking77 / tracer-no-gbt / subset-to-full | 10% | 767/2996 | 0/0 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 10% | 767/2996 | 0/0 |
| banking77 / tracer-no-gbt / subset-to-full | 1% | 5/606 | 23/1461 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 1% | 5/606 | 23/1461 |
| banking77 / tracer-no-gbt / subset-to-full | 3% | 203/2196 | 40/1583 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 3% | 203/2196 | 40/1583 |
| banking77 / tracer-no-gbt / subset-to-full | 10% | 677/2933 | 0/0 |
| banking77 / tracer-no-gbt-tuned / subset-to-full | 10% | 677/2933 | 0/0 |
| clinc150 / tracer-no-gbt / subset-to-full | 1% | 149/3260 | 8/1765 |
| clinc150 / tracer-no-gbt / subset-to-full | 3% | 1125/4712 | 6/1249 |
| clinc150 / tracer-no-gbt / subset-to-full | 10% | 1766/5438 | 0/0 |
| clinc150 / tracer-no-gbt / subset-to-full | 1% | 359/3675 | 33/1897 |
| clinc150 / tracer-no-gbt / subset-to-full | 3% | 1012/4630 | 18/1481 |
| clinc150 / tracer-no-gbt / subset-to-full | 10% | 1657/5362 | 0/0 |
| clinc150 / tracer-no-gbt / subset-to-full | 1% | 255/3280 | 60/1984 |
| clinc150 / tracer-no-gbt / subset-to-full | 3% | 925/4494 | 27/1496 |
| clinc150 / tracer-no-gbt / subset-to-full | 10% | 1694/5456 | 0/0 |
| banking77 / tracer-no-gbt / unseen-class | 1% | 0/0 | 1/1 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 1% | 0/0 | 1/1 |
| banking77 / tracer-no-gbt / unseen-class | 3% | 82/82 | 1/1 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 3% | 82/82 | 1/1 |
| banking77 / tracer-no-gbt / unseen-class | 10% | 590/590 | 0/0 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 10% | 590/590 | 0/0 |
| banking77 / tracer-no-gbt / unseen-class | 1% | 18/18 | 0/0 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 1% | 18/18 | 0/0 |
| banking77 / tracer-no-gbt / unseen-class | 3% | 177/177 | 9/9 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 3% | 177/177 | 9/9 |
| banking77 / tracer-no-gbt / unseen-class | 10% | 564/564 | 0/0 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 10% | 564/564 | 0/0 |
| banking77 / tracer-no-gbt / unseen-class | 1% | 4/4 | 9/9 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 1% | 4/4 | 9/9 |
| banking77 / tracer-no-gbt / unseen-class | 3% | 160/160 | 14/14 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 3% | 160/160 | 14/14 |
| banking77 / tracer-no-gbt / unseen-class | 10% | 499/499 | 0/0 |
| banking77 / tracer-no-gbt-tuned / unseen-class | 10% | 499/499 | 0/0 |
| clinc150 / tracer-no-gbt / unseen-class | 1% | 67/67 | 3/3 |
| clinc150 / tracer-no-gbt / unseen-class | 3% | 606/606 | 0/0 |
| clinc150 / tracer-no-gbt / unseen-class | 10% | 925/925 | 0/0 |
| clinc150 / tracer-no-gbt / unseen-class | 1% | 218/218 | 20/20 |
| clinc150 / tracer-no-gbt-tuned / unseen-class | 1% | 218/218 | 20/20 |
| clinc150 / tracer-no-gbt / unseen-class | 3% | 572/572 | 6/6 |
| clinc150 / tracer-no-gbt-tuned / unseen-class | 3% | 572/572 | 6/6 |
| clinc150 / tracer-no-gbt / unseen-class | 10% | 901/901 | 0/0 |
| clinc150 / tracer-no-gbt-tuned / unseen-class | 10% | 901/901 | 0/0 |
| clinc150 / tracer-no-gbt / unseen-class | 1% | 173/173 | 43/43 |
| clinc150 / tracer-no-gbt / unseen-class | 3% | 561/561 | 13/13 |
| clinc150 / tracer-no-gbt / unseen-class | 10% | 929/929 | 0/0 |
