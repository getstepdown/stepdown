# Benchmark summary

**DEV ONLY — not headline evidence.**

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 1800 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1800 | 0.03 | semantic-cache | 3 | 0.5500 ± 0.0500 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5500 ± 0.0500 | 0.5500 ± 0.0500 |
| iid | 1800 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1800 | 0.03 | stepdown | 3 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.9800 ± 0.0000 | 0.9800 ± 0.0000 |
| iid | 1800 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1800 | 0.03 | naive-0.9 | 3 | 0.6667 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6667 ± 0.0000 | 0.6667 ± 0.0000 |
| subset-to-full | 1800 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1800 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.3333 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1800 | 0.03 | stepdown | 3 | 0.6667 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6533 ± 0.0000 | 0.6533 ± 0.0000 |
| subset-to-full | 1800 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1800 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1800 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1800 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 1800 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1800 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
