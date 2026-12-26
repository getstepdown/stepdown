# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "x86_64", "available_onnx_providers": ["AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Intel(R) Xeon(R) Processor @ 2.30GHz", "gpu": "not detected", "hostname": "redacted-host", "logical_cpus": 2, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "Linux-6.18.44-fc-v5705-x86_64-with-glibc2.39", "python": "3.13.18", "system": "Linux", "threads": {"LOKY_MAX_CPU_COUNT": "1", "MKL_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "STEPDOWN_ONNX_THREADS": "1"}}`; providers: ['CPUExecutionProvider', 'not-used']

Official full CLINC split includes OOS class-prior shift; not strict IID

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
| iid | 3000 | 0.01 | stepdown | 3 | 0.1220 ± 0.2113 | 0.0089 ± 0.0000 | 0.0000 ± 0.0000 | 0/1 | [0.000, 0.975] | 0.1196 ± 0.2071 | 0.1196 ± 0.2071 |
| iid | 3000 | 0.03 | stepdown | 3 | 0.4241 ± 0.0309 | 0.0180 ± 0.0034 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.4156 ± 0.0302 | 0.4156 ± 0.0302 |
| iid | 10000 | 0.01 | stepdown | 3 | 0.2794 ± 0.2431 | 0.0061 ± 0.0035 | 0.0000 ± 0.0000 | 0/2 | [0.000, 0.842] | 0.2738 ± 0.2383 | 0.2738 ± 0.2383 |
| iid | 10000 | 0.03 | stepdown | 3 | 0.2916 ± 0.2531 | 0.0078 ± 0.0019 | 0.0000 ± 0.0000 | 0/2 | [0.000, 0.842] | 0.2857 ± 0.2481 | 0.2857 ± 0.2481 |

Checkpoint (dev only): clinc150, >=10k logs, epsilon 1%: coverage 0.2794 ± 0.2431
