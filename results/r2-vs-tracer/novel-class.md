# Novel-class failures: TRACER versus Stepdown

**Dev only, label-as-teacher; $0 API spend. Shift diagnostics, not a calibration guarantee.**

Novel means a ground-truth class omitted from that seed's training logs.
Coverage = local answers / novel inputs. Wrong-answer rate = wrong local answers /
all novel inputs. Conditional error = wrong local answers / accepted novel inputs;
it is undefined at zero acceptance. Fallback answers use the dataset-label teacher.
TRACER parity .99/.97 matches Stepdown epsilon 1%/3%; alpha=.1 versus delta=.05 differs.
Both stress cases are first-class panels. Subset-to-full denominators below contain
only novel inputs, not the full mixed test set. The novel classes vary by seed.
Missing measurements remain pending. No novel breakdown is inferred from mixed-set coverage.
Replay rows are measured from a new seeded fit using the original training-selected cap;
Matching full-panel aggregates cannot establish identity of the original per-input decisions.

Machine / CPU / GPU / provider: redacted-host; Apple M5 Pro; Apple integrated GPU (ONNX CPU provider; GPU unused); CPUExecutionProvider.

## banking77: unseen-class

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt | 1% / 0.99 | 0 | 640 | 4 / 4 | 0.62% | 0.62% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 1% / 0.99 | 1 | 640 | 18 / 18 | 2.81% | 2.81% | 100.00% | 0 / 0 | 0.00% | 0.00% | undefined | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt, target 1%, paired seeds 0/1/2: novel coverage TRACER 1.15% ± 1.48%; Stepdown 0.52% ± 0.77%.

| tracer-no-gbt | 3% / 0.97 | 0 | 640 | 160 / 160 | 25.00% | 25.00% | 100.00% | 14 / 14 | 2.19% | 2.19% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 3% / 0.97 | 1 | 640 | 177 / 177 | 27.66% | 27.66% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 3% / 0.97 | 2 | 640 | 82 / 82 | 12.81% | 12.81% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt, target 3%, paired seeds 0/1/2: novel coverage TRACER 21.82% ± 7.92%; Stepdown 1.25% ± 1.02%.

| tracer-no-gbt-tuned | 1% / 0.99 | 0 | 640 | 4 / 4 | 0.62% | 0.62% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 1% / 0.99 | 1 | 640 | 18 / 18 | 2.81% | 2.81% | 100.00% | 0 / 0 | 0.00% | 0.00% | undefined | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt-tuned, target 1%, paired seeds 0/1/2: novel coverage TRACER 1.15% ± 1.48%; Stepdown 0.52% ± 0.77%.

| tracer-no-gbt-tuned | 3% / 0.97 | 0 | 640 | 160 / 160 | 25.00% | 25.00% | 100.00% | 14 / 14 | 2.19% | 2.19% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 3% / 0.97 | 1 | 640 | 177 / 177 | 27.66% | 27.66% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 3% / 0.97 | 2 | 640 | 82 / 82 | 12.81% | 12.81% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt-tuned, target 3%, paired seeds 0/1/2: novel coverage TRACER 21.82% ± 7.92%; Stepdown 1.25% ± 1.02%.


## banking77: subset-to-full

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt | 1% / 0.99 | 0 | 640 | pending | pending | pending | pending | 9 / 9 | 1.41% | 1.41% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 1% / 0.99 | 1 | 640 | pending | pending | pending | pending | 0 / 0 | 0.00% | 0.00% | undefined | pending explicit novel-input measurement |
| tracer-no-gbt | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; zero local answers in the entire mixed panel |
| tracer-no-gbt | 3% / 0.97 | 0 | 640 | pending | pending | pending | pending | 14 / 14 | 2.19% | 2.19% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 3% / 0.97 | 1 | 640 | pending | pending | pending | pending | 9 / 9 | 1.41% | 1.41% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 3% / 0.97 | 2 | 640 | pending | pending | pending | pending | 1 / 1 | 0.16% | 0.16% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 1% / 0.99 | 0 | 640 | pending | pending | pending | pending | 9 / 9 | 1.41% | 1.41% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 1% / 0.99 | 1 | 640 | pending | pending | pending | pending | 0 / 0 | 0.00% | 0.00% | undefined | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original checkpoint; zero local answers in the entire mixed panel |
| tracer-no-gbt-tuned | 3% / 0.97 | 0 | 640 | pending | pending | pending | pending | 14 / 14 | 2.19% | 2.19% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 3% / 0.97 | 1 | 640 | pending | pending | pending | pending | 9 / 9 | 1.41% | 1.41% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 3% / 0.97 | 2 | 640 | pending | pending | pending | pending | 1 / 1 | 0.16% | 0.16% | 100.00% | pending explicit novel-input measurement |

## clinc150: unseen-class

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt | 1% / 0.99 | 0 | 930 | 218 / 218 | 23.44% | 23.44% | 100.00% | 20 / 20 | 2.15% | 2.15% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 1% / 0.99 | 1 | 930 | 67 / 67 | 7.20% | 7.20% | 100.00% | 3 / 3 | 0.32% | 0.32% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 1% / 0.99 | 2 | 930 | 173 / 173 | 18.60% | 18.60% | 100.00% | 43 / 43 | 4.62% | 4.62% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt, target 1%, paired seeds 0/1/2: novel coverage TRACER 16.42% ± 8.34%; Stepdown 2.37% ± 2.16%.

| tracer-no-gbt | 3% / 0.97 | 0 | 930 | 572 / 572 | 61.51% | 61.51% | 100.00% | 6 / 6 | 0.65% | 0.65% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 3% / 0.97 | 1 | 930 | 606 / 606 | 65.16% | 65.16% | 100.00% | 0 / 0 | 0.00% | 0.00% | undefined | original checkpoint; entire test panel is novel |
| tracer-no-gbt | 3% / 0.97 | 2 | 930 | 561 / 561 | 60.32% | 60.32% | 100.00% | 13 / 13 | 1.40% | 1.40% | 100.00% | original checkpoint; entire test panel is novel |

tracer-no-gbt, target 3%, paired seeds 0/1/2: novel coverage TRACER 62.33% ± 2.52%; Stepdown 0.68% ± 0.70%.

| tracer-no-gbt-tuned | 1% / 0.99 | 0 | 930 | 218 / 218 | 23.44% | 23.44% | 100.00% | 20 / 20 | 2.15% | 2.15% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 1% / 0.99 | 1 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 1% / 0.99 | 2 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 3% / 0.97 | 0 | 930 | 572 / 572 | 61.51% | 61.51% | 100.00% | 6 / 6 | 0.65% | 0.65% | 100.00% | original checkpoint; entire test panel is novel |
| tracer-no-gbt-tuned | 3% / 0.97 | 1 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 3% / 0.97 | 2 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |

## clinc150: subset-to-full

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt | 1% / 0.99 | 0 | 930 | pending | pending | pending | pending | 20 / 20 | 2.15% | 2.15% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 1% / 0.99 | 1 | 930 | pending | pending | pending | pending | 3 / 3 | 0.32% | 0.32% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 1% / 0.99 | 2 | 930 | pending | pending | pending | pending | 43 / 43 | 4.62% | 4.62% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 3% / 0.97 | 0 | 930 | pending | pending | pending | pending | 6 / 6 | 0.65% | 0.65% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt | 3% / 0.97 | 1 | 930 | pending | pending | pending | pending | 0 / 0 | 0.00% | 0.00% | undefined | pending explicit novel-input measurement |
| tracer-no-gbt | 3% / 0.97 | 2 | 930 | pending | pending | pending | pending | 13 / 13 | 1.40% | 1.40% | 100.00% | pending explicit novel-input measurement |
| tracer-no-gbt-tuned | 1% / 0.99 | 0 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 1% / 0.99 | 1 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 1% / 0.99 | 2 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 3% / 0.97 | 0 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 3% / 0.97 | 1 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
| tracer-no-gbt-tuned | 3% / 0.97 | 2 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending checkpoint |
