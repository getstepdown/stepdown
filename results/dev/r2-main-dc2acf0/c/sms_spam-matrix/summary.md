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
| iid | 1000 | 0.01 | naive-0.9 | 3 | 0.6116 ± 0.0000 | 0.0047 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6116 ± 0.0000 | 0.6116 ± 0.0000 |
| iid | 1000 | 0.01 | semantic-cache | 3 | 0.0106 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0106 ± 0.0000 | 0.0106 ± 0.0000 |
| iid | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1043 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 1000 | 0.03 | naive-0.9 | 3 | 0.6116 ± 0.0000 | 0.0047 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6116 ± 0.0000 | 0.6116 ± 0.0000 |
| iid | 1000 | 0.03 | semantic-cache | 3 | 0.0106 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0106 ± 0.0000 | 0.0106 ± 0.0000 |
| iid | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1043 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 1000 | 0.03 | stepdown | 3 | 0.5620 ± 0.0524 | 0.0045 ± 0.0017 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.5508 ± 0.0514 | 0.5508 ± 0.0514 |
| iid | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.01 | naive-0.9 | 3 | 0.7362 ± 0.0000 | 0.0052 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.7362 ± 0.0000 | 0.7362 ± 0.0000 |
| iid | 3000 | 0.01 | semantic-cache | 3 | 0.0126 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0126 ± 0.0000 | 0.0126 ± 0.0000 |
| iid | 3000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.0435 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 3000 | 0.01 | stepdown | 3 | 0.3948 ± 0.3436 | 0.0015 ± 0.0022 | 0.0000 ± 0.0000 | 0/2 | [0.000, 0.842] | 0.3870 ± 0.3367 | 0.3870 ± 0.3367 |
| iid | 3000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 3000 | 0.03 | naive-0.9 | 3 | 0.7362 ± 0.0000 | 0.0052 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.7362 ± 0.0000 | 0.7362 ± 0.0000 |
| iid | 3000 | 0.03 | semantic-cache | 3 | 0.0126 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0126 ± 0.0000 | 0.0126 ± 0.0000 |
| iid | 3000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.0435 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 3000 | 0.03 | stepdown | 3 | 0.6345 ± 0.0382 | 0.0051 ± 0.0008 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6218 ± 0.0375 | 0.6218 ± 0.0375 |
| iid | 3000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 4121 | 0.01 | naive-0.9 | 3 | 0.7855 ± 0.0000 | 0.0049 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.7855 ± 0.0000 | 0.7855 ± 0.0000 |
| iid | 4121 | 0.01 | semantic-cache | 3 | 0.0261 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0261 ± 0.0000 | 0.0261 ± 0.0000 |
| iid | 4121 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.0367 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 4121 | 0.01 | stepdown | 3 | 0.5762 ± 0.0131 | 0.0045 ± 0.0049 | 0.0000 ± 0.0000 | 1/3 | [0.008, 0.906] | 0.5646 ± 0.0129 | 0.5646 ± 0.0129 |
| iid | 4121 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| iid | 4121 | 0.03 | naive-0.9 | 3 | 0.7855 ± 0.0000 | 0.0049 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.7855 ± 0.0000 | 0.7855 ± 0.0000 |
| iid | 4121 | 0.03 | semantic-cache | 3 | 0.0261 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0261 ± 0.0000 | 0.0261 ± 0.0000 |
| iid | 4121 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.0367 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| iid | 4121 | 0.03 | stepdown | 3 | 0.6164 ± 0.0216 | 0.0058 ± 0.0020 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.6041 ± 0.0212 | 0.6041 ± 0.0212 |
| iid | 4121 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | stepdown | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | semantic-cache | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 1000 | 0.03 | stepdown | 3 | 0.6470 ± 0.0618 | 0.1075 ± 0.0089 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.6341 ± 0.0606 | 0.6341 ± 0.0606 |
| subset-to-full | 1000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | semantic-cache | 3 | 0.0010 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0010 ± 0.0000 | 0.0010 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.01 | stepdown | 3 | 0.6879 ± 0.0048 | 0.0927 ± 0.0025 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.6742 ± 0.0047 | 0.6742 ± 0.0047 |
| subset-to-full | 3000 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | semantic-cache | 3 | 0.0010 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0010 ± 0.0000 | 0.0010 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3000 | 0.03 | stepdown | 3 | 0.6879 ± 0.0048 | 0.0927 ± 0.0025 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.6742 ± 0.0047 | 0.6742 ± 0.0047 |
| subset-to-full | 3000 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.01 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.01 | semantic-cache | 3 | 0.0029 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0029 ± 0.0000 | 0.0029 ± 0.0000 |
| subset-to-full | 3591 | 0.01 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.01 | stepdown | 3 | 0.7317 ± 0.0031 | 0.0955 ± 0.0024 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.7171 ± 0.0030 | 0.7171 ± 0.0030 |
| subset-to-full | 3591 | 0.01 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.03 | naive-0.9 | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.03 | semantic-cache | 3 | 0.0029 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0/3 | [0.000, 0.708] | 0.0029 ± 0.0000 | 0.0029 ± 0.0000 |
| subset-to-full | 3591 | 0.03 | small-model | 3 | 1.0000 ± 0.0000 | 0.1140 ± 0.0000 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 1.0000 ± 0.0000 | 1.0000 ± 0.0000 |
| subset-to-full | 3591 | 0.03 | stepdown | 3 | 0.7317 ± 0.0031 | 0.0955 ± 0.0024 | 0.0000 ± 0.0000 | 3/3 | [0.292, 1.000] | 0.7171 ± 0.0030 | 0.7171 ± 0.0030 |
| subset-to-full | 3591 | 0.03 | teacher-only | 3 | 0.0000 ± 0.0000 | undefined | 0.0000 ± 0.0000 | undefined (0 accepted) | undefined | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |

**N/A:** unseen-class seed=0: N/A: withholding one of two classes leaves a single-label training log; held out=['spam']; all seeds hid the same class=True. Excluded from scores and plots.

**N/A:** unseen-class seed=1: N/A: withholding one of two classes leaves a single-label training log; held out=['spam']; all seeds hid the same class=True. Excluded from scores and plots.

**N/A:** unseen-class seed=2: N/A: withholding one of two classes leaves a single-label training log; held out=['spam']; all seeds hid the same class=True. Excluded from scores and plots.
