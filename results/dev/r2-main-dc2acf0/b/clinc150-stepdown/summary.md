# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.11.17", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`; providers: ['CPUExecutionProvider']

Official full CLINC split includes OOS class-prior shift; not strict IID

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| clinc-oos | 14980 | 0.01 | stepdown | 3 | 0.0030 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.0029 ± 0.0000 | 0.0029 ± 0.0000 |
| clinc-oos | 14980 | 0.03 | stepdown | 3 | 0.0030 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.0029 ± 0.0000 | 0.0029 ± 0.0000 |
| iid | 15080 | 0.01 | stepdown | 3 | 0.4025 ± 0.0064 | 0.0069 ± 0.0005 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.3944 ± 0.0062 | 0.3944 ± 0.0062 |
| iid | 15080 | 0.03 | stepdown | 3 | 0.4025 ± 0.0064 | 0.0069 ± 0.0005 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.3944 ± 0.0062 | 0.3944 ± 0.0062 |
| subset-to-full | 11981 | 0.01 | stepdown | 1 | 0.3144 ± 0.0000 | 0.0069 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.3081 ± 0.0000 | 0.3081 ± 0.0000 |
| subset-to-full | 11981 | 0.03 | stepdown | 1 | 0.3144 ± 0.0000 | 0.0069 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.3081 ± 0.0000 | 0.3081 ± 0.0000 |
| subset-to-full | 11982 | 0.01 | stepdown | 1 | 0.3193 ± 0.0000 | 0.0131 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.3129 ± 0.0000 | 0.3129 ± 0.0000 |
| subset-to-full | 11982 | 0.03 | stepdown | 1 | 0.3193 ± 0.0000 | 0.0131 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.3129 ± 0.0000 | 0.3129 ± 0.0000 |
| subset-to-full | 11986 | 0.01 | stepdown | 1 | 0.3225 ± 0.0000 | 0.0169 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.3161 ± 0.0000 | 0.3161 ± 0.0000 |
| subset-to-full | 11986 | 0.03 | stepdown | 1 | 0.3225 ± 0.0000 | 0.0169 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.3161 ± 0.0000 | 0.3161 ± 0.0000 |
| unseen-class | 11981 | 0.01 | stepdown | 1 | 0.0043 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0042 ± 0.0000 | 0.0042 ± 0.0000 |
| unseen-class | 11981 | 0.03 | stepdown | 1 | 0.0043 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0042 ± 0.0000 | 0.0042 ± 0.0000 |
| unseen-class | 11982 | 0.01 | stepdown | 1 | 0.0108 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0105 ± 0.0000 | 0.0105 ± 0.0000 |
| unseen-class | 11982 | 0.03 | stepdown | 1 | 0.0108 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0105 ± 0.0000 | 0.0105 ± 0.0000 |
| unseen-class | 11986 | 0.01 | stepdown | 1 | 0.0161 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0158 ± 0.0000 | 0.0158 ± 0.0000 |
| unseen-class | 11986 | 0.03 | stepdown | 1 | 0.0161 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0158 ± 0.0000 | 0.0158 ± 0.0000 |

Checkpoint (dev only): clinc150, >=10k logs, epsilon 1%: coverage 0.4025 ± 0.0064
