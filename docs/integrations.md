# Integrations

A compiled step is a plain Python callable: `compiled(text)` returns a label,
and `compiled.route(text)` returns the label plus which route answered. That
makes it easy to drop into existing code. Each recipe below is a runnable
example in [`examples/`](https://github.com/getstepdown/stepdown/tree/main/examples)
that works offline with a fake teacher: no API keys, no model downloads.

| Where your LLM call lives | Recipe |
|---|---|
| OpenAI Responses API with a strict enum schema | [OpenAI](integration-openai.md) |
| Anthropic Messages API with structured outputs | [Anthropic](integration-anthropic.md) |
| A LangChain chain | [LangChain](integration-langchain.md) |
| A FastAPI service | [FastAPI](integration-fastapi.md) |
| Another language, over HTTP on localhost | [Local sidecar (curl, Node)](integration-sidecar.md) |
| A CSV processed in bulk | [Batch CSV](integration-batch.md) |
| A JSON object with several enum or boolean fields | [Structured outputs](integration-structured.md) |

## Importing logs you already have

`stepdown audit` and `stepdown.importers.load_logs` read local exports from
OpenAI, Anthropic, Langfuse, LangSmith, OpenTelemetry, CSV and JSONL. See
[Preparing exports](audit.md) and [Audit your logs](RUNBOOK_AUDIT.md).

## The pattern in every recipe

```python
import stepdown as sd

step = sd.Step("ticket-intent", call_my_llm, store=".stepdown/tickets.jsonl")
label = step(text)                    # logs (input, answer) while you collect data
compiled = step.compile(target_error=0.01, embedding_model="bge-small-en-v1.5")
label = compiled(text)                # local when a route accepts, your LLM otherwise
```

The provider adapters are tested with mocked clients only. Keep one model,
prompt and label set per step, and version them together.
