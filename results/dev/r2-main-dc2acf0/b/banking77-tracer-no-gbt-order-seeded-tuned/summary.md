# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.12.16", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`; providers: ['CPUExecutionProvider']

Official held-out split

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| iid | 9978 | 0.01 | tracer-no-gbt-order-seeded-tuned | 3 | 0.4069 ± 0.3570 | 0.0099 ± 0.0032 | 0.0000 ± 0.0000 | 1/2 | [0.013, 0.987] | 0.4069 ± 0.3570 | 0.4069 ± 0.3570 |
| iid | 9978 | 0.03 | tracer-no-gbt-order-seeded-tuned | 3 | 0.7628 ± 0.1039 | 0.0196 ± 0.0061 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.7628 ± 0.1039 | 0.7628 ± 0.1039 |
| subset-to-full | 7796 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7796 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.6649 ± 0.0000 | 0.0635 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.6649 ± 0.0000 | 0.6649 ± 0.0000 |
| subset-to-full | 7824 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.6737 ± 0.0000 | 0.0800 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.6737 ± 0.0000 | 0.6737 ± 0.0000 |
| subset-to-full | 7824 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.7821 ± 0.0000 | 0.1353 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.7821 ± 0.0000 | 0.7821 ± 0.0000 |
| subset-to-full | 7849 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 7849 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.7873 ± 0.0000 | 0.1241 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.7873 ± 0.0000 | 0.7873 ± 0.0000 |
| unseen-class | 7796 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7796 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.1516 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.1516 ± 0.0000 | 0.1516 ± 0.0000 |
| unseen-class | 7824 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.2188 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.2188 ± 0.0000 | 0.2188 ± 0.0000 |
| unseen-class | 7824 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.4016 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.4016 ± 0.0000 | 0.4016 ± 0.0000 |
| unseen-class | 7849 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| unseen-class | 7849 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.3719 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.3719 ± 0.0000 | 0.3719 ± 0.0000 |
