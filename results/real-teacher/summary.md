# Gemini real-teacher benchmark

CPU: Apple M5 Pro; GPU: Apple integrated GPU (ONNX CPU provider; GPU unused). ONNX: CPUExecutionProvider.

Teacher: **gemini-3.5-flash-lite**, standard generateContent on a user-confirmed Free Tier project with billing disabled. API spend $0. Model revisions and prompt hashes are recorded per dataset.
Training scope: full; targets 1%/3%; seeds 0/1/2; delta 5%; test scope: full; 15 threads on one machine. Ground-truth labels are not used as teacher answers.
Coverage and disagreement refer to cheap accepted answers. True-label error is shown for accepted answers and for the complete system, including frozen teacher fallbacks. Zero acceptance has undefined conditional error. Conditional means state the number of contributing seeds when fewer than three have defined error.
Unseen-class pools exclude withheld classes from both dataset truth and Gemini training outputs. Fallback uses cached Gemini answers. CLINC150 official test includes OOS-prior shift and is not strict IID.
Teacher requests group at most 100 inputs per standard request, with separate train/test batches. These are measurements against a frozen batched-reference teacher, not a guarantee for fresh independently sampled API calls. No Batch API, paid tools, paid server-side caching, label-teacher substitution or model fallback is used.

| Dataset | Scenario | Target | Seeds | Coverage | Error vs Gemini (accepted) | True-label error (accepted) | True-label error (system) | Gemini error vs truth | Unseen fallback |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| banking77 | iid | 1% | 3/3 | 0.00% ± 0.00% | undefined / N/A | undefined / N/A | 22.14% ± 0.00% | 22.14% ± 0.00% | undefined / N/A |
| banking77 | iid | 3% | 3/3 | 18.65% ± 17.07% | 0.75% ± 0.04% (2 of 3 seeds) | 2.93% ± 0.66% (2 of 3 seeds) | 22.10% ± 0.04% | 22.14% ± 0.00% | undefined / N/A |
| banking77 | unseen-class | 1% | 3/3 | 0.00% ± 0.00% | undefined / N/A | undefined / N/A | 18.85% ± 2.93% | 18.85% ± 2.93% | 100.00% ± 0.00% |
| banking77 | unseen-class | 3% | 3/3 | 0.16% ± 0.16% | 0.00% ± 0.00% (2 of 3 seeds) | 100.00% ± 0.00% (2 of 3 seeds) | 18.85% ± 2.93% | 18.85% ± 2.93% | 99.84% ± 0.16% |
| clinc150 | iid | 1% | 3/3 | 18.72% ± 1.27% | 0.67% ± 0.22% | 1.06% ± 0.19% | 13.15% ± 0.05% | 13.25% ± 0.00% | undefined / N/A |
| clinc150 | iid | 3% | 3/3 | 27.39% ± 3.82% | 1.46% ± 0.47% | 1.26% ± 0.05% | 12.89% ± 0.17% | 13.25% ± 0.00% | undefined / N/A |
| clinc150 | unseen-class | 1% | 3/3 | 0.07% ± 0.12% | 100.00% ± 0.00% (1 of 3 seeds) | 100.00% ± 0.00% (1 of 3 seeds) | 10.79% ± 2.68% | 10.72% ± 2.64% | 99.93% ± 0.12% |
| clinc150 | unseen-class | 3% | 3/3 | 0.39% ± 0.33% | 84.13% ± 16.72% | 100.00% ± 0.00% | 11.04% ± 2.79% | 10.72% ± 2.64% | 99.61% ± 0.33% |

Unseen-class fallback below 95%: **0 seed/configuration cells**. This is an empirical shift diagnostic, not a certified guarantee.

Per-seed JSON files retain all measurements, source identity, hardware, active ONNX provider and thresholds. Local request/response journals and text caches remain under ignored data/, never in this PR.
