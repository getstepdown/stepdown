# Changelog

## 0.5.0

- Add `stepdown recheck` and `sd.recheck`: test an artifact against answers from a new
  prompt or model, before you relabel a log and compile again. The verdict is `holds`,
  `broken` or `unclear`, from one exact binomial test, with the number of answers still
  needed and the labels that changed most. The command exits with 0 only on `holds`.

## 0.4.0

- **Fixed:** an `async def` LLM function was never awaited, so requests sent to the
  LLM got a coroutine object as their answer. `sd.step`, `compile` and `sd.load` now
  accept async functions; use `await compiled.aroute(text)`. Calling the sync `route`
  raises a clear error instead.
- **Fixed:** if a spot check failed because the LLM was down, `route` and
  `route_batch` raised the error and lost the certified local answer. They now
  return the answer, log a warning and count it in `compiled.monitor.failed_checks`.
- Compile, `why`, `eval` and `audit` read the same exports: OpenAI, Anthropic, Langfuse,
  LangSmith, OpenTelemetry, CSV and JSONL. All accept `--format`, `--input-field`,
  `--output-field`, `--label-map`, `--lenient` and related options. Common column names such as
  `text` and `label` are found on their own, with a note naming the columns used.
  `--task` picks one task from a mixed export.
- Keep label probabilities when importing JSONL logs.
- `stepdown audit` works without prices. It then reports coverage and leaves out
  savings.
- `compile` prints one line with the result and what to do next. `compile` and `why`
  warn about labels that differ only in spelling and about logs that look like free
  text.
- Add `stepdown --version`.
- `stepdown serve` answers `GET /health` and accepts async fallback functions.
- `route_batch` accepts any iterable. Requests that are not strings raise a clear error.

## 0.3.0

- Add `stepdown download-model` and `sd.download_model()`. They fetch the pinned
  embedding model once, check its SHA-256 sums, and make it available as
  `--embedding-model bge-small`. This replaces the `curl` steps. Nothing else
  downloads anything.
- Test the embedding tier with the real model on every change, and test the
  published package every week, so a breaking dependency release is noticed.
- Measure coverage, unseen categories, log size, TF-IDF only and latency again on this
  version. Coverage is within 0.3 points of the old numbers per seed. The docs now also
  say that TF-IDF only went over a 3% budget on CLINC150; earlier versions of the
  results page left that out.
- Correct the docs on artifact files, shared monitor state and sidecar tokens, and
  deploy them on every change.
- Ship the embedding model's MIT license text with every saved artifact.

## 0.2.0

- **Fixed:** the embedding tier failed on every new install, because `tokenizers`
  1.0 removed methods it uses. `stepdown[embed]` now requires `tokenizers<1`.
- Train the local model on logged label probabilities. Return
  `sd.Answer(label, probabilities)` from a teacher, or convert an API response with
  `sd.from_top_logprobs`. Confidence is rescaled on training rows so thresholds
  still track agreement. Certification uses the logged answers only. Turn it off
  with `use_probabilities=False` or `--ignore-probabilities`.
- Add `stepdown why` and `sd.diagnose_log`, which explain what limits coverage.
- Warn when a log looks class-balanced or capped per label. The certificate would
  describe that mix, not your traffic.
- Support scikit-learn 1.10 without deprecation warnings.
- Publish to PyPI from GitHub releases through trusted publishing.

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
