# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "x86_64", "available_onnx_providers": ["AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Intel(R) Xeon(R) Processor @ 2.30GHz", "gpu": "not detected", "hostname": "redacted-host", "logical_cpus": 2, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39", "python": "3.13.18", "system": "Linux", "threads": {"LOKY_MAX_CPU_COUNT": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "STEPDOWN_ONNX_THREADS": "1"}}`; providers: ['CPUExecutionProvider']

Official held-out split; IID is an assumption

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 9978 | 0.01 | stepdown | 3 | 0.5792 ± 0.0171 | 0.0090 ± 0.0009 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5676 ± 0.0167 | 0.5676 ± 0.0167 |
| iid | 9978 | 0.03 | stepdown | 3 | 0.6089 ± 0.0116 | 0.0121 ± 0.0012 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5967 ± 0.0114 | 0.5967 ± 0.0114 |
| unseen-class | 7796 | 0.01 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7796 | 0.03 | stepdown | 1 | 0.0016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0015 ± 0.0000 | 0.0015 ± 0.0000 |
| unseen-class | 7824 | 0.01 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7824 | 0.03 | stepdown | 1 | 0.0156 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0153 ± 0.0000 | 0.0153 ± 0.0000 |
| unseen-class | 7849 | 0.01 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
| unseen-class | 7849 | 0.03 | stepdown | 1 | 0.0141 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0138 ± 0.0000 | 0.0138 ± 0.0000 |
