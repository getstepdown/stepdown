# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "x86_64", "available_onnx_providers": ["AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Intel(R) Xeon(R) Processor @ 2.30GHz", "gpu": "not detected", "hostname": "redacted-host", "logical_cpus": 2, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39", "python": "3.13.18", "system": "Linux", "threads": {"LOKY_MAX_CPU_COUNT": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "STEPDOWN_ONNX_THREADS": "1"}}`; providers: ['CPUExecutionProvider', 'not-used']

Official held-out split; IID is an assumption

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.01 | stepdown | 3 | 0.1585 ± 0.2746 | 0.0061 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.1554 ± 0.2691 | 0.1554 ± 0.2691 |
| iid | 3000 | 0.03 | stepdown | 3 | 0.5494 ± 0.0193 | 0.0091 ± 0.0017 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5384 ± 0.0189 | 0.5384 ± 0.0189 |
