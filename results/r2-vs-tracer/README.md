> Historical: frozen core efdb948. Old stable-order TRACER IID seed labels
> repeat one effective split. See the [seed audit](../dev/r2-tracer-seed-audit/summary.md).
> The [current-main comparison](../r2-vs-tracer-main-dc2acf0/accepted-error.md)
> and [novel-class panel](../r2-vs-tracer-main-dc2acf0/novel-class.md) are separate.

# TRACER versus Stepdown

**Dev only, label-as-teacher; $0 API spend.**

1. **[Novel-class failures, per seed](novel-class.md)** ([counts and metadata](novel-class.json)):
   unseen-class and subset-to-full, Banking77 and CLINC150, seeds 0/1/2,
   matched error targets 1%/3%. Shows local coverage on novel inputs, wrong local
   answers per novel input, and conditional error among accepted novel inputs.
   Both stress cases use novel-input denominators. Missing counts stay pending.
2. **[Actual accepted-test error versus target](accepted-error.md)**
   ([counts and metadata](accepted-error.json)): overall conditional error,
   coverage and observed target exceedances for the original panels, including
   mixed novel/known inputs in subset-to-full. This does not substitute for the
   novel-input breakdown above.

No-GBT and tuned no-GBT profiles remain separate from unmodified defaults.
The novel report names any replay used to recover missing per-input breakdowns;
matching full-panel aggregates does not prove original prediction identity.
