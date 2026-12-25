# Limitations

What Stepdown does not do, and where it has failed in testing. Numbers use dataset
labels in place of an LLM unless they say otherwise.

- **Small data.** With 1,000 logged calls Stepdown certified nothing on either
  dataset (0% answered locally). At 3,000 calls and a 1% budget, 2 of 3 seeds
  still certify nothing. Plan on ~10k logged calls per step. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#appendix-a-stepdown-numbers-on-main-dc2acf0-recomputed-from-per-request-records-2026-11-25)
- **Phrase rules now pass the same familiarity check, at a coverage cost.**
  A rule answers only if the local model agrees and the input looks familiar
  for that label. On a 10-category product dataset, requests from categories
  missing from the logs now fall back to the LLM ≥95% of the time on the three
  held-out category pairs the rule-gating change was tested on (95.1–100%). Before that change, about
  half were answered locally, all wrongly. The price: ordinary-traffic coverage
  fell from about 79% to about 47% (46.9% at both a 1% and a 3% budget).
  [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-44.md) · [3% update](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-53.md#1-does-model-expansion-certifies-at-1-lower-ε3-coverage)
- **Near-duplicate categories can still slip through.** Across 20 held-out
  category pairs, fallback stayed ≥95% on 17 at both a 1% and a 3% budget.
  The 3 misses each held out fridge-freezers while fridges or freezers remained.
  Phrase rules sent those requests to the remaining sibling category, and
  fallback dropped to 92–94%. With shadow checks on, the monitor turns off an
  answer label once enough sampled checks show it disagrees with the LLM more
  than the higher of the budget and that label's compile-time bound. At a 2% shadow rate, that took roughly 70k–360k requests
  in these cases.
  [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-53.md#4-do-the-20-pair-sibling-holdouts-now-pass-95) · [study](https://github.com/getstepdown/stepdown/blob/main/reviews/round3-familiarity.md#results-uci_products-dev-only-dataset-labels-as-teacher)
- **Per-label drift checks only catch large shifts when examples are sparse.**
  For text-to-label steps, the monitor switches a label off once its live
  disagreement clearly exceeds the higher of the error budget and that label's
  compile-time bound. Certification has about 20 examples per label on Banking77
  and CLINC150, so the median bound there is about 35%. Labels with three
  examples get about 95%, which in practice means they are never switched off.
  With hundreds of examples per label (products), bounds were 1.3–4.7%.
  After a tier is disabled, the surviving tier starts a fresh label window
  against its own bound for that label. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-56.md#12-looseness-smallest-n-labels)
- **New-category fallback is measured, not guaranteed.** On Banking77 and
  CLINC150, requests from categories missing from the logs fall back to the LLM
  ≥95% of the time from about 10k logged calls. At 3k, individual seeds drop to
  about 94%. [Source](benchmarks.md#review-corrections-current-main-dev-only-label-as-teacher)
- **Multi-label tasks aren't supported.** A tag set is treated as one whole
  label, with no per-tag guarantee. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#3-goemotions)
- **Coverage depends on how consistent and how sure your LLM is.** Stepdown can only answer
  locally where the LLM answers similar requests the same way. With Gemini
  Flash-Lite as teacher, coverage fell to 0–34% on Banking77 and 17–32% on
  CLINC150 across seeds, against 40–61% with dataset labels. The budget still held.
  Clearer label definitions, a stronger model or
  [logged probabilities](probabilities.md) can help; [`stepdown why`](why.md) shows
  what is in the way. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md#3-why-did-coverage-collapse)
- **Results are dev-only.** The main results use dataset labels as the teacher.
  The one real-LLM result is a cheap model on two public intent datasets, with
  frozen cached answers, not live traffic. [Source](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md)
- **The bound assumes future traffic looks like your logs.** It covers disagreement
  with your LLM, not ground-truth accuracy, and not shifted, adversarial or
  correlated traffic. The embedding path works best with English text.

## More detail

- **Distribution shift:** unfamiliar classes can resemble known ones. The
  [historical stress cases](benchmarks.md#failures-unseen-classes-and-subset-to-full-shift)
  show uncontrolled-model failures; the [round-two index](https://github.com/getstepdown/stepdown/blob/main/results/r2-generalization/summary.md)
  retains any measured fallback-guard failures. Compile-time risk control does
  not cover shift. The independently reviewed CLINC150 seed-1 fallback failure
  remains a documented failure, not a passed cross-dataset safety claim.
- **Small data:** a compile can succeed while every tier abstains. The [sample
  requirement](guarantee.md) explains why; a minimum-row parser check is not a
  promise of enough evidence. Do not loosen a budget to manufacture a headline.
- **Teacher quality:** the [old local teacher pilot](https://github.com/getstepdown/stepdown/blob/main/results/local-qwen-banking77-pilot/summary.md)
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

The [matched TRACER comparison](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md)
is complete for the documented three-seed, order-seeded no-GBT profiles on
Banking77 and CLINC150. Coverage and accepted-test error vary by setting; the
[in-scope/OOS split](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md)
separately labels reviewer refits and their one-row discrepancy. These are
label-teacher development results, not a universal competitive win.

Unseen-class fallback is an empirical **≥95% from about 10k logs** finding on
Banking77/CLINC150, not a population guarantee. Three-thousand-log cases can fall
to about 94%; products retains a rule-tier failure even at larger sizes.
Unseen-class scenarios with fewer than two remaining training classes are N/A.
GoEmotions remains unscored until its benchmark uses the structured schema.
