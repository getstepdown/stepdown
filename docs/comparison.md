# Stepdown, TRACER and BARGAIN

TRACER and BARGAIN are close prior art. We claim no first-of-kind status or
performance advantage without a matched experiment. The
[matched comparison](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md)
reports coverage and actual accepted-test error at each target. Label-teacher
runs are development results.

| System | Mechanism | What to compare carefully |
|---|---|---|
| Stepdown | Readable exact/rule tier, local classifier, calibrated gate, shadow monitor | Same-distribution conditional cheap-path disagreement; shift remains unguaranteed |
| TRACER 0.3.3 | Surrogate model search, parity gate, fallback, refitting | Current version uses parity bounds; paper and older descriptions may differ |
| BARGAIN 0.1.3 | Adaptive oracle sampling chooses a proxy cascade threshold | Total batch agreement, with oracle sampling on the processed batch; not conditional cheap-only agreement |
| Exact/semantic cache | Reuse stored answers | Simpler for repeats; threshold/error and stale labels still matter |
| Ungated classifier | Answer everything locally | Maximum coverage can conceal severe errors on missing classes |

[TRACER's authors](https://tracerml.ai/research/tracer-oss/) report 83.2% Banking77
coverage at 95.9% teacher agreement using their teacher and setup. Those numbers
are not directly comparable with Stepdown's label-teacher checkpoint. TRACER's
broader model search and adaptive refitting are real advantages for users who
want an existing trace-based router. Our comparison preserves its default search,
also reports its 0.90 default target, and offers one training-only tuning pass.

[BARGAIN](https://github.com/ucbepic/BARGAIN) supports custom offline proxy and
oracle functions beyond DocETL's binary adapters. It therefore cannot be dismissed
as requiring paid API calls. Its batch-oriented total accuracy objective can
accept more proxy traffic than a conditional accepted-path constraint; that is
a difference in objectives, not proof of a stronger or weaker algorithm.

We use common BGE-small features to isolate routing differences, document the
paper's stronger encoder, include encoder bytes in deployment comparisons, and
measure real accepted error beside coverage. A TRACER win at equal measured error
is reported alongside Stepdown's results. The
[in-scope/OOS split](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md)
and [novel-class panel](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md)
show where coverage comes with errors on shifted inputs.
