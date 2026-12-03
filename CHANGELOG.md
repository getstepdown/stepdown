# Changelog

## 0.1.0

- Added a local teacher wrapper and JSONL and SQLite logs.
- Added duplicate-aware splits, generated Python rules, a TF-IDF classifier,
  conformal novelty scoring, and fixed-sequence disagreement certification.
- Added runtime routing, fallback logging, shadow sampling, and tier disablement.
- Added versioned artifacts, compile reports, offline evaluation, and CLI commands.
- Import local provider exports, preserve task boundaries, and audit savings
  with privacy controls and data-sufficiency reports.
- Add offline installation diagnostics, actionable log errors, and opt-in
  statistical planning for small or repeat-heavy logs.
- Plan embedding novelty from training folds and cover CLINC150 in local
  regression tests.
- Certify enum and boolean JSON objects, tag sets, and finite catalogs.
- Add batched and async routing, durable shadow state, fallback controls,
  optional artifact signatures, and a localhost HTTP sidecar.
- Store model heads as JSON and numeric arrays in artifact format 2.
  Loading format 1 requires an explicit legacy opt-in and emits a warning.
- Keep audit embeddings and eligible training folds reusable and provide
  opt-in local disk caching and CPU thread controls.
- Normalize casefolded Unicode consistently. Loaded artifacts retain the
  normalization version they were compiled with.
- Add the optional Apple Silicon `[local-teacher]` extra.
- Gate phrase rules: a rule answers only when the local model agrees and the
  input is familiar for that label, and the code tier is re-certified on the
  gated answers. Compiling refuses logs with a single distinct answer.
- **Breaking:** saved models with enabled phrase rules from formats 2 and 3 no
  longer load. Recompile them from the original logs (gated rules use format 4).
  Exact-match-only and model-only artifacts load as before.
