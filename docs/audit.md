# Audit your own classification logs locally

`stepdown audit` reads native, OpenAI, Anthropic, Langfuse, LangSmith and
OTel exports locally. See the [audit runbook](RUNBOOK_AUDIT.md) for installation,
encoder checks, field selection, dropped-row accounting and report interpretation.
The [synthetic fixtures](https://github.com/getstepdown/stepdown/blob/main/examples/fixtures/README.md) exercise these formats
without API keys. Examples 05–07 separately demonstrate explicit prompt selection,
recording and compilation using public APIs.

Preserve one text input and the actual teacher output per call, plus model,
prompt/system version, timestamp and any existing cost information. Separate
models/prompts/tasks before compiling. Do not silently combine labels that have
different meanings. Exclude refusals, incomplete responses and missing fields
with counts; retain duplicate requests at their production frequency. Keep a
source copy locally so you can audit every exclusion.

For an OpenAI-style app, capture the request messages and response choices in
your application log using the [official chat response format](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).
For the Responses API, preserve its [output message/content objects](https://developers.openai.com/api/reference/resources/responses/methods/create),
including status and refusals; the chat fixture is not a Responses fixture.
The [Anthropic Messages API](https://platform.claude.com/docs/en/api/python/messages/create)
returns content blocks and stop_reason. Save both request and response; tool-use
blocks are not plain classification labels. No keys are needed to process an
already captured file locally.

[Langfuse's documented export](https://langfuse.com/faq/all/export-single-trace-or-session)
provides JSON trace/session downloads and table exports. Very large input/output
fields can be omitted, so confirm they survived. Current API v2 observation
exports should request the I/O field group and follow pagination. We do not
fetch any account's logs or send them elsewhere.

[LangSmith bulk export](https://docs.langchain.com/langsmith/data-export) writes
Parquet to an S3-compatible destination and has plan restrictions. The
[run data format](https://docs.langchain.com/langsmith/run-data-format) documents
inputs, outputs, errors and model metadata; use those fields when converting an
existing export locally. No paid export plan is required or proposed here.
[Helicone documents an export CLI](https://www.helicone.ai/blog/export-logs) with
JSON, JSONL and CSV and an option to include bodies. Follow that provider's
current instructions; we have not verified its raw schema against an importer.

Redact sensitive text **before** recording or compiling. Inspect outputs and
metadata as well as inputs; a regular expression cannot guarantee removal of
names, secrets or all identifiers. Keep the same preprocessing at deployment,
because redaction changes the features the classifier sees. Artifacts can retain
normalized text and per-example features, and joblib is executable pickle; see
[security](security.md). Keep logs, caches and artifacts out of git.

Today you can follow `python examples/05_audit_openai_logs.py`,
`06_audit_anthropic_logs.py`, or `07_audit_langfuse_export.py` from the examples
directory with the full `examples/` path from repo root. To compile a native log
directly, run:

```sh
stepdown compile --logs redacted.jsonl --name my-step --target-error 0.01 --out build/
stepdown report build/my-step
```

This compiles existing labels locally, without a provider call. A calibration
report is not a held-out or production savings audit. Independent future-like
evaluation, shadow cost and representative repeat rates still matter.

The [synthetic audit validation](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-audit-validation/summary.md)
covers all six fixture formats. The LangSmith map fixture requires
`--output-field outputs.output`; default parsing fails with counted
structured-output errors. This checks the supplied fixture schemas, not every
version of a provider's production export. Follow the [runbook](RUNBOOK_AUDIT.md)
to audit your own redacted export with `stepdown audit`.
