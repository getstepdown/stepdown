# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.11.17", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`; providers: ['CPUExecutionProvider', 'not-used']

Official held-out split; IID is an assumption

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 1000 | 0.01 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.01 | semantic-cache | 3 | 0.0032 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0032 ± 0.0000 | 0.0032 ± 0.0000 |
| iid | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.5302 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | semantic-cache | 3 | 0.0032 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0032 ± 0.0000 | 0.0032 ± 0.0000 |
| iid | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.5302 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.01 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.01 | semantic-cache | 3 | 0.0136 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0136 ± 0.0000 | 0.0136 ± 0.0000 |
| iid | 3000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.2698 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 3000 | 0.01 | stepdown | 3 | 0.1561 ± 0.2703 | 0.0062 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.1529 ± 0.2649 | 0.1529 ± 0.2649 |
| iid | 3000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.03 | semantic-cache | 3 | 0.0136 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0136 ± 0.0000 | 0.0136 ± 0.0000 |
| iid | 3000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.2698 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 3000 | 0.03 | stepdown | 3 | 0.5474 ± 0.0197 | 0.0091 ± 0.0017 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5365 ± 0.0193 | 0.5365 ± 0.0193 |
| iid | 3000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 9978 | 0.01 | naive-0.9 | 3 | 0.0221 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0221 ± 0.0000 | 0.0221 ± 0.0000 |
| iid | 9978 | 0.01 | semantic-cache | 3 | 0.0357 ± 0.0000 | 0.0545 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.0357 ± 0.0000 | 0.0357 ± 0.0000 |
| iid | 9978 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1468 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 9978 | 0.01 | stepdown | 3 | 0.5791 ± 0.0163 | 0.0088 ± 0.0010 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5675 ± 0.0159 | 0.5675 ± 0.0159 |
| iid | 9978 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 9978 | 0.03 | naive-0.9 | 3 | 0.0221 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0221 ± 0.0000 | 0.0221 ± 0.0000 |
| iid | 9978 | 0.03 | semantic-cache | 3 | 0.0357 ± 0.0000 | 0.0545 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.0357 ± 0.0000 | 0.0357 ± 0.0000 |
| iid | 9978 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1468 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 9978 | 0.03 | stepdown | 3 | 0.6092 ± 0.0095 | 0.0119 ± 0.0013 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5970 ± 0.0093 | 0.5970 ± 0.0093 |
| iid | 9978 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | semantic-cache | 3 | 0.0042 ± 0.0006 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0042 ± 0.0006 | 0.0042 ± 0.0006 |
| subset-to-full | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.5698 ± 0.0121 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | semantic-cache | 3 | 0.0042 ± 0.0006 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0042 ± 0.0006 | 0.0042 ± 0.0006 |
| subset-to-full | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.5698 ± 0.0121 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | naive-0.9 | 3 | 0.0003 ± 0.0003 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/2 | [0.000, 0.842] | 0.0003 ± 0.0003 | 0.0003 ± 0.0003 |
| subset-to-full | 3000 | 0.01 | semantic-cache | 3 | 0.0118 ± 0.0005 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0118 ± 0.0005 | 0.0118 ± 0.0005 |
| subset-to-full | 3000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.3871 ± 0.0058 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | naive-0.9 | 3 | 0.0003 ± 0.0003 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/2 | [0.000, 0.842] | 0.0003 ± 0.0003 | 0.0003 ± 0.0003 |
| subset-to-full | 3000 | 0.03 | semantic-cache | 3 | 0.0118 ± 0.0005 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0118 ± 0.0005 | 0.0118 ± 0.0005 |
| subset-to-full | 3000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.3871 ± 0.0058 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | stepdown | 3 | 0.3133 ± 0.2716 | 0.0298 ± 0.0078 | 0.0000 ± 0.0000 | 1/2 | [0.013, 0.987] | 0.3070 ± 0.2661 | 0.3070 ± 0.2661 |
| subset-to-full | 3000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7796 | 0.01 | naive-0.9 | 1 | 0.0169 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0169 ± 0.0000 | 0.0169 ± 0.0000 |
| subset-to-full | 7796 | 0.01 | semantic-cache | 1 | 0.0244 ± 0.0000 | 0.0533 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0244 ± 0.0000 | 0.0244 ± 0.0000 |
| subset-to-full | 7796 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 0.3205 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7796 | 0.01 | stepdown | 1 | 0.4321 ± 0.0000 | 0.0083 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4235 ± 0.0000 | 0.4235 ± 0.0000 |
| subset-to-full | 7796 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | naive-0.9 | 1 | 0.0169 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0169 ± 0.0000 | 0.0169 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | semantic-cache | 1 | 0.0244 ± 0.0000 | 0.0533 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0244 ± 0.0000 | 0.0244 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 0.3205 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | stepdown | 1 | 0.4321 ± 0.0000 | 0.0083 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4235 ± 0.0000 | 0.4235 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | naive-0.9 | 1 | 0.0214 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0214 ± 0.0000 | 0.0214 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | semantic-cache | 1 | 0.0253 ± 0.0000 | 0.0641 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0253 ± 0.0000 | 0.0253 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 0.3114 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | stepdown | 1 | 0.4844 ± 0.0000 | 0.0181 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.4747 ± 0.0000 | 0.4747 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | naive-0.9 | 1 | 0.0214 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0214 ± 0.0000 | 0.0214 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | semantic-cache | 1 | 0.0253 ± 0.0000 | 0.0641 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0253 ± 0.0000 | 0.0253 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 0.3114 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | stepdown | 1 | 0.4896 ± 0.0000 | 0.0186 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4798 ± 0.0000 | 0.4798 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | naive-0.9 | 1 | 0.0149 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0149 ± 0.0000 | 0.0149 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | semantic-cache | 1 | 0.0244 ± 0.0000 | 0.0800 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0244 ± 0.0000 | 0.0244 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 0.3218 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | stepdown | 1 | 0.4938 ± 0.0000 | 0.0178 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.4840 ± 0.0000 | 0.4840 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | naive-0.9 | 1 | 0.0149 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.0149 ± 0.0000 | 0.0149 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | semantic-cache | 1 | 0.0244 ± 0.0000 | 0.0800 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0244 ± 0.0000 | 0.0244 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 0.3218 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | stepdown | 1 | 0.4938 ± 0.0000 | 0.0178 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4840 ± 0.0000 | 0.4840 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.01 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.01 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 1000 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.01 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.01 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 3000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.03 | naive-0.9 | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 3000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 3000 | 0.03 | stepdown | 3 | 0.0302 ± 0.0305 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 2/2 | [0.158, 1.000] | 0.0296 ± 0.0299 | 0.0296 ± 0.0299 |
| unseen-class | 3000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.01 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.01 | semantic-cache | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7796 | 0.01 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7796 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.03 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.03 | semantic-cache | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7796 | 0.03 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7796 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.01 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.01 | semantic-cache | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7824 | 0.01 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7824 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.03 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.03 | semantic-cache | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7824 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7824 | 0.03 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7824 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7849 | 0.01 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7849 | 0.01 | semantic-cache | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0016 ± 0.0000 | 0.0016 ± 0.0000 |
| unseen-class | 7849 | 0.01 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7849 | 0.01 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
| unseen-class | 7849 | 0.01 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7849 | 0.03 | naive-0.9 | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7849 | 0.03 | semantic-cache | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0016 ± 0.0000 | 0.0016 ± 0.0000 |
| unseen-class | 7849 | 0.03 | small-model | 1 | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| unseen-class | 7849 | 0.03 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
| unseen-class | 7849 | 0.03 | teacher-only | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |

**FAILED guard:** unseen-class seed=1 logs=3000 epsilon=0.03: fallback=93.9062% <95%
