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
| tracer-no-gbt-order-seeded | 1% / 0.99 | 0 | 640 | 30 / 30 | 4.69% | 4.69% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 1 | 640 | 140 / 140 | 21.88% | 21.88% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 1%, paired seeds 0/1/2: novel coverage TRACER 8.85% ± 11.52%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded | 3% / 0.97 | 0 | 640 | 238 / 238 | 37.19% | 37.19% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 1 | 640 | 257 / 257 | 40.16% | 40.16% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 2 | 640 | 97 / 97 | 15.16% | 15.16% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 3%, paired seeds 0/1/2: novel coverage TRACER 30.83% ± 13.66%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 0 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 1 | 640 | 140 / 140 | 21.88% | 21.88% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 1%, paired seeds 0/1/2: novel coverage TRACER 7.29% ± 12.63%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 0 | 640 | 238 / 238 | 37.19% | 37.19% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 1 | 640 | 257 / 257 | 40.16% | 40.16% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 2 | 640 | 97 / 97 | 15.16% | 15.16% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 3%, paired seeds 0/1/2: novel coverage TRACER 30.83% ± 13.66%; Stepdown 1.04% ± 0.77%.


## banking77: subset-to-full

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt-order-seeded | 1% / 0.99 | 0 | 640 | 30 / 30 | 4.69% | 4.69% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 1 | 640 | 140 / 140 | 21.88% | 21.88% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 1%, paired seeds 0/1/2: novel coverage TRACER 8.85% ± 11.52%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded | 3% / 0.97 | 0 | 640 | 238 / 238 | 37.19% | 37.19% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 1 | 640 | 257 / 257 | 40.16% | 40.16% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 2 | 640 | 97 / 97 | 15.16% | 15.16% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 3%, paired seeds 0/1/2: novel coverage TRACER 30.83% ± 13.66%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 0 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 1 | 640 | 140 / 140 | 21.88% | 21.88% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 2 | 640 | 0 / 0 | 0.00% | 0.00% | undefined | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 1%, paired seeds 0/1/2: novel coverage TRACER 7.29% ± 12.63%; Stepdown 1.04% ± 0.77%.

| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 0 | 640 | 238 / 238 | 37.19% | 37.19% | 100.00% | 9 / 9 | 1.41% | 1.41% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 1 | 640 | 257 / 257 | 40.16% | 40.16% | 100.00% | 10 / 10 | 1.56% | 1.56% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 2 | 640 | 97 / 97 | 15.16% | 15.16% | 100.00% | 1 / 1 | 0.16% | 0.16% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 3%, paired seeds 0/1/2: novel coverage TRACER 30.83% ± 13.66%; Stepdown 1.04% ± 0.77%.


## clinc150: unseen-class

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt-order-seeded | 1% / 0.99 | 0 | 930 | 213 / 213 | 22.90% | 22.90% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 1 | 930 | 38 / 38 | 4.09% | 4.09% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 2 | 930 | 249 / 249 | 26.77% | 26.77% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 1%, paired seeds 0/1/2: novel coverage TRACER 17.92% ± 12.14%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded | 3% / 0.97 | 0 | 930 | 617 / 617 | 66.34% | 66.34% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 1 | 930 | 480 / 480 | 51.61% | 51.61% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 2 | 930 | 538 / 538 | 57.85% | 57.85% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 3%, paired seeds 0/1/2: novel coverage TRACER 58.60% ± 7.39%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 0 | 930 | 213 / 213 | 22.90% | 22.90% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 1 | 930 | 38 / 38 | 4.09% | 4.09% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 2 | 930 | 249 / 249 | 26.77% | 26.77% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 1%, paired seeds 0/1/2: novel coverage TRACER 17.92% ± 12.14%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 0 | 930 | 617 / 617 | 66.34% | 66.34% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 1 | 930 | 480 / 480 | 51.61% | 51.61% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 2 | 930 | 538 / 538 | 57.85% | 57.85% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 3%, paired seeds 0/1/2: novel coverage TRACER 58.60% ± 7.39%; Stepdown 1.04% ± 0.59%.


## clinc150: subset-to-full

| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | Stepdown conditional error | Measurement |
|---|---|---:|---:|---|---|---|---|---|---|---|---|---|
| tracer-no-gbt-order-seeded | 1% / 0.99 | 0 | 930 | 213 / 213 | 22.90% | 22.90% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 1 | 930 | 38 / 38 | 4.09% | 4.09% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 1% / 0.99 | 2 | 930 | 249 / 249 | 26.77% | 26.77% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 1%, paired seeds 0/1/2: novel coverage TRACER 17.92% ± 12.14%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded | 3% / 0.97 | 0 | 930 | 617 / 617 | 66.34% | 66.34% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 1 | 930 | 480 / 480 | 51.61% | 51.61% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded | 3% / 0.97 | 2 | 930 | 538 / 538 | 57.85% | 57.85% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded, target 3%, paired seeds 0/1/2: novel coverage TRACER 58.60% ± 7.39%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 0 | 930 | 213 / 213 | 22.90% | 22.90% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 1 | 930 | 38 / 38 | 4.09% | 4.09% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 1% / 0.99 | 2 | 930 | 249 / 249 | 26.77% | 26.77% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 1%, paired seeds 0/1/2: novel coverage TRACER 17.92% ± 12.14%; Stepdown 1.04% ± 0.59%.

| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 0 | 930 | 617 / 617 | 66.34% | 66.34% | 100.00% | 10 / 10 | 1.08% | 1.08% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 1 | 930 | 480 / 480 | 51.61% | 51.61% | 100.00% | 4 / 4 | 0.43% | 0.43% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |
| tracer-no-gbt-order-seeded-tuned | 3% / 0.97 | 2 | 930 | 538 / 538 | 57.85% | 57.85% | 100.00% | 15 / 15 | 1.61% | 1.61% | 100.00% | original per-input counts; paired input-order seed; internal RNG42 |

tracer-no-gbt-order-seeded-tuned, target 3%, paired seeds 0/1/2: novel coverage TRACER 58.60% ± 7.39%; Stepdown 1.04% ± 0.59%.
