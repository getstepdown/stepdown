# CLINC150: in-scope versus out-of-scope errors

**Dev only, label-as-teacher; API $0.** No new fits were run for this report.

Stepdown: original current-main request logs. TRACER: the review's refit of the default order-seeded no-GBT profile (0.3.3). Refit hardware/thread metadata was not recorded. Original study machine/provider are retained in JSON; the refit is separate evidence, never pooled into the original study.

Five of six refit accepted/error totals match the original checkpoint. At 1%, seed 2 the refit accepts 3,626 versus the original 3,627; both have 72 errors. Its scope split is approximate evidence for the original run. Matching totals elsewhere do not prove identical predictions. Tuned-profile scope splits are unavailable; no refit was run tonight.

Error is wrong answers / accepted inputs within each scope; coverage uses all inputs in that scope (4,500 in-scope; 1,000 OOS). These are finite-test diagnostics, not population guarantees.

| Target error | Seed | Method / source | In-scope accepted / total | In-scope wrong / accepted (error) | OOS accepted / total | OOS wrong / accepted (error) |
|---|---:|---|---|---|---|---|
| 1% | 0 | Stepdown / original logs | 2208/4500 | 11/2208 (0.50%) | 3/1000 | 3/3 (100.00%) |
| 1% | 0 | TRACER / reviewer refit | 3923/4500 | 55/3923 (1.40%) | 249/1000 | 127/249 (51.00%) |
| 3% | 0 | Stepdown / original logs | 2208/4500 | 11/2208 (0.50%) | 3/1000 | 3/3 (100.00%) |
| 3% | 0 | TRACER / reviewer refit | 4370/4500 | 183/4370 (4.19%) | 508/1000 | 322/508 (63.39%) |
| 1% | 1 | Stepdown / original logs | 2177/4500 | 13/2177 (0.60%) | 3/1000 | 3/3 (100.00%) |
| 1% | 1 | TRACER / reviewer refit | 3920/4500 | 51/3920 (1.30%) | 172/1000 | 83/172 (48.26%) |
| 3% | 1 | Stepdown / original logs | 2177/4500 | 13/2177 (0.60%) | 3/1000 | 3/3 (100.00%) |
| 3% | 1 | TRACER / reviewer refit | 4364/4500 | 172/4364 (3.94%) | 468/1000 | 286/468 (61.11%) |
| 1% | 2 | Stepdown / original logs | 2247/4500 | 13/2247 (0.58%) | 3/1000 | 3/3 (100.00%) |
| 1% | 2 | TRACER / reviewer refit * | 3504/4500 | 25/3504 (0.71%) | 122/1000 | 47/122 (38.52%) |
| 3% | 2 | Stepdown / original logs | 2247/4500 | 13/2247 (0.58%) | 3/1000 | 3/3 (100.00%) |
| 3% | 2 | TRACER / reviewer refit | 4239/4500 | 129/4239 (3.04%) | 417/1000 | 267/417 (64.03%) |

TRACER's in-scope accepted error exceeds target in 2/3 refits at 1%, and 3/3 at 3%; OOS errors explain much, but not all, of its aggregate error. Stepdown accepts only three OOS inputs per seed, all wrong. Its coverage is **40.2% of all rows, about 49% of in-scope rows**, at both targets.
