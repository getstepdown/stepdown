# Overnight results — dev only, label-as-teacher

Machine: `{"architecture": "arm64", "available_onnx_providers": ["CoreMLExecutionProvider", "AzureExecutionProvider", "CPUExecutionProvider"], "cpu": "Apple M5 Pro", "gpu": "Apple integrated GPU (ONNX CPU provider; GPU unused)", "hostname": "redacted-host", "logical_cpus": 15, "machine_id": "redacted-id", "onnxruntime_version": "1.32.0", "platform": "macOS-26.7-arm64-i386-64bit", "python": "3.11.17", "system": "Darwin", "threads": {"LOKY_MAX_CPU_COUNT": "15", "MKL_NUM_THREADS": "15", "OMP_NUM_THREADS": "15", "OPENBLAS_NUM_THREADS": "15", "STEPDOWN_ONNX_THREADS": "15"}}`

Stage timings below sum all attempts, including crashes and retries.
Historical stable-order TRACER IID seed labels repeat one fixed internal split; zero std is not three-seed stability. Order-seeded profiles are separate.

| Stage | Outcome | Attempt wall seconds |
|---|---|---:|
| b | completed | 8612 |
| c | completed with scientific failures | 12636 |

Scoring correction: two-class unseen-class cases are N/A (all seeds hid the same class: spam / positive). GoEmotions is unscored: multi-label not supported yet. Original process exit codes below remain historical; invalid cases are not scored failures.


Observed accepted-test exceedances are finite-test diagnostics, not proven
population-bound violations. CP intervals are descriptive over seeds sharing
a fixed test set; no acceptance gives undefined conditional error.

| Study / method | epsilon | Seeds | Threads | Coverage mean ± std | Accepted-test error mean | Exceedances / accepted seeds | Descriptive CP95 |
|---|---:|---:|---:|---|---:|---|---|
| banking77-stepdown/stepdown/9978 | 0.01 | 3 | 15 | 0.5791 ± 0.0163 | 0.0088 | 0/3 | [0.0000, 0.7076] |
| banking77-stepdown/stepdown/9978 | 0.03 | 3 | 15 | 0.6092 ± 0.0095 | 0.0119 | 0/3 | [0.0000, 0.7076] |
| banking77-tracer-no-gbt-order-seeded-default/tracer-no-gbt-order-seeded/9978 | 0.01 | 3 | 15 | 0.5650 ± 0.0971 | 0.0098 | 1/3 | [0.0084, 0.9057] |
| banking77-tracer-no-gbt-order-seeded-default/tracer-no-gbt-order-seeded/9978 | 0.03 | 3 | 15 | 0.8353 ± 0.0374 | 0.0260 | 1/3 | [0.0084, 0.9057] |
| banking77-tracer-no-gbt-order-seeded-tuned/tracer-no-gbt-order-seeded-tuned/9978 | 0.01 | 3 | 15 | 0.4069 ± 0.3570 | 0.0099 | 1/2 | [0.0126, 0.9874] |
| banking77-tracer-no-gbt-order-seeded-tuned/tracer-no-gbt-order-seeded-tuned/9978 | 0.03 | 3 | 15 | 0.7628 ± 0.1039 | 0.0196 | 0/3 | [0.0000, 0.7076] |
| clinc150-stepdown/stepdown/15080 | 0.01 | 3 | 15 | 0.4025 ± 0.0064 | 0.0069 | 0/3 | [0.0000, 0.7076] |
| clinc150-stepdown/stepdown/15080 | 0.03 | 3 | 15 | 0.4025 ± 0.0064 | 0.0069 | 0/3 | [0.0000, 0.7076] |
| clinc150-tracer-no-gbt-order-seeded-default/tracer-no-gbt-order-seeded/15080 | 0.01 | 3 | 15 | 0.7207 ± 0.0535 | 0.0321 | 3/3 | [0.2924, 1.0000] |
| clinc150-tracer-no-gbt-order-seeded-default/tracer-no-gbt-order-seeded/15080 | 0.03 | 3 | 15 | 0.8707 ± 0.0213 | 0.0945 | 3/3 | [0.2924, 1.0000] |
| clinc150-tracer-no-gbt-order-seeded-tuned/tracer-no-gbt-order-seeded-tuned/15080 | 0.01 | 3 | 15 | 0.6824 ± 0.1195 | 0.0306 | 3/3 | [0.2924, 1.0000] |
| clinc150-tracer-no-gbt-order-seeded-tuned/tracer-no-gbt-order-seeded-tuned/15080 | 0.03 | 3 | 15 | 0.8707 ± 0.0213 | 0.0945 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/teacher-only/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/1000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.5302 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/semantic-cache/1000 | 0.01 | 3 | 15 | 0.0032 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/stepdown/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/teacher-only/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/1000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.5302 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/semantic-cache/1000 | 0.03 | 3 | 15 | 0.0032 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/stepdown/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/teacher-only/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/3000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.2698 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/semantic-cache/3000 | 0.01 | 3 | 15 | 0.0136 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/stepdown/3000 | 0.01 | 3 | 15 | 0.1561 ± 0.2703 | 0.0062 | 0/1 | [0.0000, 0.9750] |
| banking77-matrix/teacher-only/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/3000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.2698 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/semantic-cache/3000 | 0.03 | 3 | 15 | 0.0136 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/stepdown/3000 | 0.03 | 3 | 15 | 0.5474 ± 0.0197 | 0.0091 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/teacher-only/9978 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/9978 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.1468 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/9978 | 0.01 | 3 | 15 | 0.0221 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/semantic-cache/9978 | 0.01 | 3 | 15 | 0.0357 ± 0.0000 | 0.0545 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/stepdown/9978 | 0.01 | 3 | 15 | 0.5791 ± 0.0163 | 0.0088 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/teacher-only/9978 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| banking77-matrix/small-model/9978 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.1468 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/naive-0.9/9978 | 0.03 | 3 | 15 | 0.0221 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| banking77-matrix/semantic-cache/9978 | 0.03 | 3 | 15 | 0.0357 ± 0.0000 | 0.0545 | 3/3 | [0.2924, 1.0000] |
| banking77-matrix/stepdown/9978 | 0.03 | 3 | 15 | 0.6092 ± 0.0095 | 0.0119 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/teacher-only/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/1000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.6236 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/semantic-cache/1000 | 0.01 | 3 | 15 | 0.0022 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/stepdown/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/teacher-only/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/1000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.6236 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/semantic-cache/1000 | 0.03 | 3 | 15 | 0.0022 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/stepdown/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/teacher-only/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/3000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.3813 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/semantic-cache/3000 | 0.01 | 3 | 15 | 0.0065 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/stepdown/3000 | 0.01 | 3 | 15 | 0.1220 ± 0.2113 | 0.0089 | 0/1 | [0.0000, 0.9750] |
| clinc150-matrix/teacher-only/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/3000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.3813 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/semantic-cache/3000 | 0.03 | 3 | 15 | 0.0065 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/stepdown/3000 | 0.03 | 3 | 15 | 0.4241 ± 0.0309 | 0.0180 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/teacher-only/10000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/10000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.2820 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/10000 | 0.01 | 3 | 15 | 0.0105 ± 0.0000 | 0.0172 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/semantic-cache/10000 | 0.01 | 3 | 15 | 0.0164 ± 0.0000 | 0.0222 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/stepdown/10000 | 0.01 | 3 | 15 | 0.2794 ± 0.2431 | 0.0061 | 0/2 | [0.0000, 0.8419] |
| clinc150-matrix/teacher-only/10000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/10000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.2820 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/10000 | 0.03 | 3 | 15 | 0.0105 ± 0.0000 | 0.0172 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/semantic-cache/10000 | 0.03 | 3 | 15 | 0.0164 ± 0.0000 | 0.0222 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/stepdown/10000 | 0.03 | 3 | 15 | 0.2916 ± 0.2531 | 0.0078 | 0/2 | [0.0000, 0.8419] |
| clinc150-matrix/teacher-only/15080 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/15080 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.2625 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/15080 | 0.01 | 3 | 15 | 0.0362 ± 0.0000 | 0.0201 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/semantic-cache/15080 | 0.01 | 3 | 15 | 0.0202 ± 0.0000 | 0.0450 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/stepdown/15080 | 0.01 | 3 | 15 | 0.4025 ± 0.0064 | 0.0069 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/teacher-only/15080 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| clinc150-matrix/small-model/15080 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.2625 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/naive-0.9/15080 | 0.03 | 3 | 15 | 0.0362 ± 0.0000 | 0.0201 | 0/3 | [0.0000, 0.7076] |
| clinc150-matrix/semantic-cache/15080 | 0.03 | 3 | 15 | 0.0202 ± 0.0000 | 0.0450 | 3/3 | [0.2924, 1.0000] |
| clinc150-matrix/stepdown/15080 | 0.03 | 3 | 15 | 0.4025 ± 0.0064 | 0.0069 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/teacher-only/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/1000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.1043 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/1000 | 0.01 | 3 | 15 | 0.6116 ± 0.0000 | 0.0047 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/1000 | 0.01 | 3 | 15 | 0.0106 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/teacher-only/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/1000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.1043 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/1000 | 0.03 | 3 | 15 | 0.6116 ± 0.0000 | 0.0047 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/1000 | 0.03 | 3 | 15 | 0.0106 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/1000 | 0.03 | 3 | 15 | 0.5620 ± 0.0524 | 0.0045 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/teacher-only/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/3000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.0435 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/3000 | 0.01 | 3 | 15 | 0.7362 ± 0.0000 | 0.0052 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/3000 | 0.01 | 3 | 15 | 0.0126 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/3000 | 0.01 | 3 | 15 | 0.3948 ± 0.3436 | 0.0015 | 0/2 | [0.0000, 0.8419] |
| sms_spam-matrix/teacher-only/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/3000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.0435 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/3000 | 0.03 | 3 | 15 | 0.7362 ± 0.0000 | 0.0052 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/3000 | 0.03 | 3 | 15 | 0.0126 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/3000 | 0.03 | 3 | 15 | 0.6345 ± 0.0382 | 0.0051 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/teacher-only/4121 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/4121 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.0367 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/4121 | 0.01 | 3 | 15 | 0.7855 ± 0.0000 | 0.0049 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/4121 | 0.01 | 3 | 15 | 0.0261 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/4121 | 0.01 | 3 | 15 | 0.5762 ± 0.0131 | 0.0045 | 1/3 | [0.0084, 0.9057] |
| sms_spam-matrix/teacher-only/4121 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| sms_spam-matrix/small-model/4121 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.0367 | 3/3 | [0.2924, 1.0000] |
| sms_spam-matrix/naive-0.9/4121 | 0.03 | 3 | 15 | 0.7855 ± 0.0000 | 0.0049 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/semantic-cache/4121 | 0.03 | 3 | 15 | 0.0261 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| sms_spam-matrix/stepdown/4121 | 0.03 | 3 | 15 | 0.6164 ± 0.0216 | 0.0058 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/teacher-only/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/1000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.1100 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/1000 | 0.01 | 3 | 15 | 0.0497 ± 0.0000 | 0.0325 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/semantic-cache/1000 | 0.01 | 3 | 15 | 0.0050 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/stepdown/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/teacher-only/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/1000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.1100 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/1000 | 0.03 | 3 | 15 | 0.0497 ± 0.0000 | 0.0325 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/semantic-cache/1000 | 0.03 | 3 | 15 | 0.0050 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/stepdown/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/teacher-only/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/3000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.0813 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/3000 | 0.01 | 3 | 15 | 0.2949 ± 0.0000 | 0.0088 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/3000 | 0.01 | 3 | 15 | 0.0097 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/stepdown/3000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/teacher-only/3000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/3000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.0813 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/3000 | 0.03 | 3 | 15 | 0.2949 ± 0.0000 | 0.0088 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/3000 | 0.03 | 3 | 15 | 0.0097 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/stepdown/3000 | 0.03 | 3 | 15 | 0.6205 ± 0.0012 | 0.0054 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/teacher-only/10000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/10000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.0619 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/10000 | 0.01 | 3 | 15 | 0.5493 ± 0.0000 | 0.0056 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/10000 | 0.01 | 3 | 15 | 0.0726 ± 0.0000 | 0.1844 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/stepdown/10000 | 0.01 | 3 | 15 | 0.7371 ± 0.0028 | 0.0058 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/teacher-only/10000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/10000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.0619 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/10000 | 0.03 | 3 | 15 | 0.5493 ± 0.0000 | 0.0056 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/10000 | 0.03 | 3 | 15 | 0.0726 ± 0.0000 | 0.1844 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/stepdown/10000 | 0.03 | 3 | 15 | 0.7371 ± 0.0028 | 0.0058 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/teacher-only/24791 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/24791 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.0540 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/24791 | 0.01 | 3 | 15 | 0.6693 ± 0.0000 | 0.0024 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/24791 | 0.01 | 3 | 15 | 0.1715 ± 0.0000 | 0.1129 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/stepdown/24791 | 0.01 | 3 | 15 | 0.7887 ± 0.0010 | 0.0057 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/teacher-only/24791 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_products-matrix/small-model/24791 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.0540 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/naive-0.9/24791 | 0.03 | 3 | 15 | 0.6693 ± 0.0000 | 0.0024 | 0/3 | [0.0000, 0.7076] |
| uci_products-matrix/semantic-cache/24791 | 0.03 | 3 | 15 | 0.1715 ± 0.0000 | 0.1129 | 3/3 | [0.2924, 1.0000] |
| uci_products-matrix/stepdown/24791 | 0.03 | 3 | 15 | 0.8100 ± 0.0178 | 0.0058 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/teacher-only/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/small-model/1000 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.1977 | 3/3 | [0.2924, 1.0000] |
| uci_sentiment-matrix/naive-0.9/1000 | 0.01 | 3 | 15 | 0.0017 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/semantic-cache/1000 | 0.01 | 3 | 15 | 0.0034 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/stepdown/1000 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/teacher-only/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/small-model/1000 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.1977 | 3/3 | [0.2924, 1.0000] |
| uci_sentiment-matrix/naive-0.9/1000 | 0.03 | 3 | 15 | 0.0017 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/semantic-cache/1000 | 0.03 | 3 | 15 | 0.0034 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/stepdown/1000 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/teacher-only/2383 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/small-model/2383 | 0.01 | 3 | 15 | 1.0000 ± 0.0000 | 0.1675 | 3/3 | [0.2924, 1.0000] |
| uci_sentiment-matrix/naive-0.9/2383 | 0.01 | 3 | 15 | 0.0117 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/semantic-cache/2383 | 0.01 | 3 | 15 | 0.0034 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/stepdown/2383 | 0.01 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/teacher-only/2383 | 0.03 | 3 | 15 | 0.0000 ± 0.0000 | undefined | 0/0 | undefined |
| uci_sentiment-matrix/small-model/2383 | 0.03 | 3 | 15 | 1.0000 ± 0.0000 | 0.1675 | 3/3 | [0.2924, 1.0000] |
| uci_sentiment-matrix/naive-0.9/2383 | 0.03 | 3 | 15 | 0.0117 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/semantic-cache/2383 | 0.03 | 3 | 15 | 0.0034 ± 0.0000 | 0.0000 | 0/3 | [0.0000, 0.7076] |
| uci_sentiment-matrix/stepdown/2383 | 0.03 | 3 | 15 | 0.5762 ± 0.0507 | 0.0192 | 0/3 | [0.0000, 0.7076] |

Active ONNX providers observed in completed reports: ['CPUExecutionProvider', 'not-used']

## Errors and scientific failures

2026-11-25T02:43:29Z stage b: COMPLETE; scientific failures=[]
2026-11-25T06:14:06Z stage c: COMPLETE; scientific failures=['banking77-matrix', 'clinc150-matrix', 'sms_spam-matrix', 'uci_sentiment-matrix', 'uci_products-matrix']
