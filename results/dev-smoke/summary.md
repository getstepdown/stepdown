# Benchmark summary

**DEV ONLY — not headline evidence.**

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Observed exceedance (eligible seeds) | Descriptive 95% interval | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---|---:|
| iid | 300 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 1.0000 ± 0.0000 |
| iid | 300 | 0.03 | semantic-cache | 3 | 0.5167 ± 0.0289 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5167 ± 0.0289 |
| iid | 300 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 1.0000 ± 0.0000 |
| iid | 300 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| iid | 300 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| subset-to-full | 300 | 0.03 | naive-0.9 | 3 | 0.6278 ± 0.0347 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6278 ± 0.0347 |
| subset-to-full | 300 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| subset-to-full | 300 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.3333 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 |
| subset-to-full | 300 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| subset-to-full | 300 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| unseen-class | 300 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| unseen-class | 300 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| unseen-class | 300 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 |
| unseen-class | 300 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
| unseen-class | 300 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 |
