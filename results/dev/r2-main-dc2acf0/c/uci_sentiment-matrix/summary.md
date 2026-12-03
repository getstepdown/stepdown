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
| iid | 1000 | 0.01 | naive-0.9 | 3 | 0.0017 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0017 ± 0.0000 | 0.0017 ± 0.0000 |
| iid | 1000 | 0.01 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| iid | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1977 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | naive-0.9 | 3 | 0.0017 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0017 ± 0.0000 | 0.0017 ± 0.0000 |
| iid | 1000 | 0.03 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| iid | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1977 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 2383 | 0.01 | naive-0.9 | 3 | 0.0117 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0117 ± 0.0000 | 0.0117 ± 0.0000 |
| iid | 2383 | 0.01 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| iid | 2383 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1675 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 2383 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 2383 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 2383 | 0.03 | naive-0.9 | 3 | 0.0117 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0117 ± 0.0000 | 0.0117 ± 0.0000 |
| iid | 2383 | 0.03 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| iid | 2383 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1675 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 2383 | 0.03 | stepdown | 3 | 0.5762 ± 0.0507 | 0.0192 ± 0.0046 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5647 ± 0.0497 | 0.5647 ± 0.0497 |
| iid | 2383 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | semantic-cache | 3 | 0.0034 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0034 ± 0.0000 | 0.0034 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | stepdown | 3 | 0.3183 ± 0.0089 | 0.0877 ± 0.0099 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.3119 ± 0.0087 | 0.3119 ± 0.0087 |
| subset-to-full | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.01 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.01 | semantic-cache | 3 | 0.0050 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0050 ± 0.0000 | 0.0050 ± 0.0000 |
| subset-to-full | 1202 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.03 | semantic-cache | 3 | 0.0050 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0050 ± 0.0000 | 0.0050 ± 0.0000 |
| subset-to-full | 1202 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.5142 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1202 | 0.03 | stepdown | 3 | 0.5879 ± 0.0087 | 0.4710 ± 0.0044 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.5762 ± 0.0085 | 0.5762 ± 0.0085 |
| subset-to-full | 1202 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |

**N/A:** unseen-class seed=0: N/A: withholding one of two classes leaves a single-label training log; held out=['positive']; all seeds hid the same class=True. Excluded from scores and plots.

**N/A:** unseen-class seed=1: N/A: withholding one of two classes leaves a single-label training log; held out=['positive']; all seeds hid the same class=True. Excluded from scores and plots.

**N/A:** unseen-class seed=2: N/A: withholding one of two classes leaves a single-label training log; held out=['positive']; all seeds hid the same class=True. Excluded from scores and plots.
