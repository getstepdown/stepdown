# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "x86_64", "available_onnx_providers": ["AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Intel(R) Xeon(R) Processor @ 2.30GHz", "gpu": "not detected", "hostname": "redacted-host", "logical_cpus": 2, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39", "python": "3.13.18", "system": "Linux", "threads": {"LOKY_MAX_CPU_COUNT": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "STEPDOWN_ONNX_THREADS": "1"}}`; providers: ['CPUExecutionProvider']

Official full CLINC split includes OOS class-prior shift; not strict IID

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 15080 | 0.01 | stepdown | 3 | 0.4025 ± 0.0064 | 0.0069 ± 0.0005 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.3944 ± 0.0062 | 0.3944 ± 0.0062 |
| iid | 15080 | 0.03 | stepdown | 3 | 0.4025 ± 0.0064 | 0.0069 ± 0.0005 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.3944 ± 0.0062 | 0.3944 ± 0.0062 |
| unseen-class | 11981 | 0.01 | stepdown | 1 | 0.0043 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0042 ± 0.0000 | 0.0042 ± 0.0000 |
| unseen-class | 11981 | 0.03 | stepdown | 1 | 0.0043 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0042 ± 0.0000 | 0.0042 ± 0.0000 |
| unseen-class | 11982 | 0.01 | stepdown | 1 | 0.0108 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0105 ± 0.0000 | 0.0105 ± 0.0000 |
| unseen-class | 11982 | 0.03 | stepdown | 1 | 0.0108 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0105 ± 0.0000 | 0.0105 ± 0.0000 |
| unseen-class | 11986 | 0.01 | stepdown | 1 | 0.0161 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0158 ± 0.0000 | 0.0158 ± 0.0000 |
| unseen-class | 11986 | 0.03 | stepdown | 1 | 0.0161 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0158 ± 0.0000 | 0.0158 ± 0.0000 |

Checkpoint (dev only): clinc150, >=10k logs, epsilon 1%: coverage 0.4025 ± 0.0064
