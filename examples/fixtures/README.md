# Synthetic export fixtures

All request sentences, labels and refusals were written by our generator.
They contain **no third-party dataset text, real logs or model responses**.
`generate.py` rebuilds six 13-row JSONL files;
`--count 1800 --out /tmp/own-fixtures` expands them locally for compile examples.
JSON fixtures intentionally include missing fields, mixed system prompts,
uppercase/JSON labels, refusals and a duplicate. Anthropic also has a tool block.

These are minimal documented-format subsets, not complete SDK response schemas:

- OpenAI application-captured chat request + response choices:
  [official API reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).
- Anthropic paired request/content blocks:
  [Messages reference](https://platform.claude.com/docs/en/api/python/messages/create).
- Langfuse observation input/output fields:
  [official export reference](https://langfuse.com/docs/api-and-data-platform/features/export-to-blob-storage).
  This is a JSON subset, not a claim to reproduce every blob-export column/version.
- LangSmith run input/output maps:
  [official run format](https://docs.langchain.com/langsmith/run-data-format).
- OTel individual JSON span with GenAI attributes: input/output messages encoded
  in string-valued attributes. The fixture is not a complete OTLP envelope;
  validate field mappings against your own export.
- Native Stepdown input/output log pairs.

The 05–07 examples explicitly select the `ticket-v1` prompt group, count rejected
rows, normalize enum casing/JSON wrappers and use public record/compile.
`_audit_fixture.py` is fixture-only example code, not a replacement production
importer. All six fixtures have been checked with `stepdown audit`; the
LangSmith fixture needs `--output-field outputs.output`. See the
[audit runbook](../../docs/RUNBOOK_AUDIT.md) to reproduce the checks.
Helicone's documented export is linked in docs/audit.md;
we do not invent a schema or fixture for undocumented raw fields.
