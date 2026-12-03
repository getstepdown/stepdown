# Known limitations

- **Distribution shift:** unfamiliar classes can resemble known ones. The
  [historical stress cases](benchmarks.md#failures-unseen-classes-and-subset-to-full-shift)
  show uncontrolled-model failures; the [round-two index](../results/r2-generalization/summary.md)
  retains any measured fallback-guard failures. Compile-time risk control does
  not cover shift. The independently reviewed CLINC150 seed-1 fallback failure
  remains a documented failure, not a passed cross-dataset safety claim.
- **Small data:** a compile can succeed while every tier abstains. The [sample
  requirement](guarantee.md) explains why; a minimum-row parser check is not a
  promise of enough evidence. Do not loosen a budget to manufacture a headline.
- **Teacher quality:** the [old local teacher pilot](../results/local-qwen-banking77-pilot/summary.md)
  has only 21/60 correct teacher labels. It is an adapter pilot and is not evidence
  about Stepdown's coverage or generalization. Larger local teachers must pass
  the separate quality gate before large-scale labeling.
- **Free text and structured fields:** finite structured outputs are supported
  through `output_schema`: enum/boolean object fields, finite tag sets and label
  catalogs. Combined routes are certified for whole-output disagreement by
  default; per-field budgets are optional. Free-text generation remains outside
  scope. GoEmotions has not yet been evaluated through this schema interface;
  its historical powerset benchmark remains unscored.
- **Adversarial text and correlation:** normalization, novelty and prompt
  instructions do not prove adversarial safety. Burst retries and session effects
  break simple independent-request assumptions. [Synthetic replay](traffic.md)
  is useful workload exploration, not IID certification evidence.
- **Operational limits:** synchronous shadows add work; monitor detection is
  delayed until enough evidence arrives. SQLite persistence through
  `compiled.persist_monitor(database)` preserves monitor samples, windows and
  disabled tiers across restarts and coordinates workers sharing that database.
  Attach it before observing traffic; without persistence, history is
  process-local. Deployment needs a clear fallback when a tier disables.
- **Portability/privacy:** current artifact formats store model state as numeric
  arrays and JSON. Joblib deserialization is needed only for legacy format 1,
  which requires explicit `legacy_joblib=True` and a trusted producer because it
  can execute code. Artifacts may still contain normalized inputs and per-request
  vectors; protect them even in an offline deployment.

The [matched TRACER comparison](../results/r2-vs-tracer-main-dc2acf0/accepted-error.md)
is complete for the documented three-seed, order-seeded no-GBT profiles on
Banking77 and CLINC150. Coverage and accepted-test error vary by setting; the
[in-scope/OOS split](../results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md)
separately labels reviewer refits and their one-row discrepancy. These are
label-teacher development results, not a universal competitive win.

Unseen-class fallback is an empirical **≥95% from about 10k logs** finding on
Banking77/CLINC150, not a population guarantee. Three-thousand-log cases can fall
to about 94%; products retains a rule-tier failure even at larger sizes.
Unseen-class scenarios with fewer than two remaining training classes are N/A.
GoEmotions remains unscored until its benchmark uses the structured schema.
