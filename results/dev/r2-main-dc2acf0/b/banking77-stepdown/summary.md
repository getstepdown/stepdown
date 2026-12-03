# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.11.17", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`; providers: ['CPUExecutionProvider']

Official held-out split; IID is an assumption

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 9978 | 0.01 | stepdown | 3 | 0.5791 ± 0.0163 | 0.0088 ± 0.0010 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5675 ± 0.0159 | 0.5675 ± 0.0159 |
| iid | 9978 | 0.03 | stepdown | 3 | 0.6092 ± 0.0095 | 0.0119 ± 0.0013 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5970 ± 0.0093 | 0.5970 ± 0.0093 |
| subset-to-full | 7796 | 0.01 | stepdown | 1 | 0.4321 ± 0.0000 | 0.0083 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4235 ± 0.0000 | 0.4235 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | stepdown | 1 | 0.4321 ± 0.0000 | 0.0083 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4235 ± 0.0000 | 0.4235 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | stepdown | 1 | 0.4844 ± 0.0000 | 0.0181 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.4747 ± 0.0000 | 0.4747 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | stepdown | 1 | 0.4896 ± 0.0000 | 0.0186 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4798 ± 0.0000 | 0.4798 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | stepdown | 1 | 0.4938 ± 0.0000 | 0.0178 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.4840 ± 0.0000 | 0.4840 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | stepdown | 1 | 0.4938 ± 0.0000 | 0.0178 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.4840 ± 0.0000 | 0.4840 ± 0.0000 |
| unseen-class | 7796 | 0.01 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7796 | 0.03 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7824 | 0.01 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7824 | 0.03 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7849 | 0.01 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
| unseen-class | 7849 | 0.03 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
