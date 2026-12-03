# Benchmark summary

**DEV ONLY — not headline evidence.**

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.12.16", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`; providers: ['CPUExecutionProvider']

Official CLINC split with OOS-prior shift; not strict IID

Teacher: `dataset-labels-dev-only`. Kind: `dataset-labels`.
API spend: $0.00. Local hardware, electricity and operator time are not priced.
A pilot is not a release-quality generalization claim.

Savings are a deployment cost model. Latency uses cached offline teacher lookups.
Observed exceedance is a finite-test diagnostic, not a population-bound violation.
The same test set and overlapping logs make seeds dependent; intervals are descriptive.

| Scenario | Logs | ε | Method | Seeds | Coverage mean ± std | Cheap error mean ± std | Teacher error vs truth | Observed exceedance (eligible seeds) | Descriptive 95% interval | Calls avoided mean ± std | Savings mean ± std |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| clinc-oos | 14980 | 0.01 | tracer-no-gbt-order-seeded-tuned | 3 | 0.0683 ± 0.0499 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.0683 ± 0.0499 | 0.0683 ± 0.0499 |
| clinc-oos | 14980 | 0.03 | tracer-no-gbt-order-seeded-tuned | 3 | 0.3040 ± 0.0207 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.3040 ± 0.0207 | 0.3040 ± 0.0207 |
| iid | 15080 | 0.01 | tracer-no-gbt-order-seeded-tuned | 3 | 0.6824 ± 0.1195 | 0.0306 ± 0.0143 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.6824 ± 0.1195 | 0.6824 ± 0.1195 |
| iid | 15080 | 0.03 | tracer-no-gbt-order-seeded-tuned | 3 | 0.8707 ± 0.0213 | 0.0945 ± 0.0092 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.8707 ± 0.0213 | 0.8707 ± 0.0213 |
| subset-to-full | 11981 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.5689 ± 0.0000 | 0.0342 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.5689 ± 0.0000 | 0.5689 ± 0.0000 |
| subset-to-full | 11981 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.8058 ± 0.0000 | 0.1954 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.8058 ± 0.0000 | 0.8058 ± 0.0000 |
| subset-to-full | 11982 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.6533 ± 0.0000 | 0.0921 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.6533 ± 0.0000 | 0.6533 ± 0.0000 |
| subset-to-full | 11982 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.8536 ± 0.0000 | 0.2328 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.8536 ± 0.0000 | 0.8536 ± 0.0000 |
| subset-to-full | 11986 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.6362 ± 0.0000 | 0.0960 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.6362 ± 0.0000 | 0.6362 ± 0.0000 |
| subset-to-full | 11986 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.8038 ± 0.0000 | 0.2000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.8038 ± 0.0000 | 0.8038 ± 0.0000 |
| unseen-class | 11981 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.0409 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.0409 ± 0.0000 | 0.0409 ± 0.0000 |
| unseen-class | 11981 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.5161 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.5161 ± 0.0000 | 0.5161 ± 0.0000 |
| unseen-class | 11982 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.2290 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.2290 ± 0.0000 | 0.2290 ± 0.0000 |
| unseen-class | 11982 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.6634 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.6634 ± 0.0000 | 0.6634 ± 0.0000 |
| unseen-class | 11986 | 0.01 | tracer-no-gbt-order-seeded-tuned | 1 | 0.2677 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.2677 ± 0.0000 | 0.2677 ± 0.0000 |
| unseen-class | 11986 | 0.03 | tracer-no-gbt-order-seeded-tuned | 1 | 0.5785 ± 0.0000 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 | 1/1 | [0.025, 1.000] | 0.5785 ± 0.0000 | 0.5785 ± 0.0000 |
