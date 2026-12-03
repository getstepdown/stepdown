# Benchmark summary

**DEV ONLY — not headline evidence.**

Teacher: `mlx-community/Qwen3-1.7B-4bit@3b1b1768f8f8cf8351c712464f906e86c2b8269e`. Kind: `local-open-weights`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 200 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| iid | 200 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| iid | 200 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.8333 ± 0.0000 | 0.6500 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | undefined |
| iid | 200 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| iid | 200 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| subset-to-full | 200 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| subset-to-full | 200 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| subset-to-full | 200 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.8278 ± 0.0096 | 0.6500 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | undefined |
| subset-to-full | 200 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| subset-to-full | 200 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.6500 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| unseen-class | 200 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.7452 ± 0.1803 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| unseen-class | 200 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.7452 ± 0.1803 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| unseen-class | 200 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.7933 ± 0.0929 | 0.7452 ± 0.1803 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | undefined |
| unseen-class | 200 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.7452 ± 0.1803 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
| unseen-class | 200 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.7452 ± 0.1803 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | undefined |
