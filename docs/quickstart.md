# Quickstart

## 1. Install

Python 3.10–3.13, in a virtual environment:

```sh
pip install "stepdown[embed]"
```

The `[embed]` extra adds the embedding tier (a local BGE-small model run with
ONNX on the CPU). All the headline results use it. Plain `pip install stepdown`
works too, but uses TF-IDF features only and certifies much less on real intent
data: at a 1% budget it certified nothing in 5 of 6 Banking77 and CLINC150 runs
([numbers](results.md#without-the-embedding-tier)).

## 2. Try it on a toy step

No model download or API key needed:

```python
import stepdown as sd

def teacher(text: str) -> str:  # stands in for your existing LLM call
    return "billing" if "refund" in text.lower() else "shipping"

step = sd.Step("ticket-intent", teacher, store=".stepdown/tickets.jsonl")
step.record([(f"refund order {i}", "billing") if i % 2 else (f"track package {i}", "shipping") for i in range(600)])
compiled = step.compile(target_error=0.10, confidence=0.95, shadow_rate=0)
result = compiled.route("refund order 9999")
print(result.answer, result.tier)     # billing code: answered locally
print(compiled.report.to_markdown())  # coverage per route and the certified bound
```

The toy teacher is trivially learnable, so everything is answered locally. On
real logs, expect partial coverage, and possibly none.

## 3. Fetch the embedding model once

```sh
stepdown download-model
```

This fetches a pinned BGE-small model (128 MiB) from Hugging Face, checks its
SHA-256 sums and stores it in your user cache folder. It is the only Stepdown
command that downloads anything. Compiling and serving stay offline.

On a machine without internet access, run it elsewhere with `--dir`, copy the
folder over, and pass its path as `--embedding-model`.

## 4. Audit, then compile your own logs

Every command reads JSONL, CSV, and exports from OpenAI, Anthropic, Langfuse,
LangSmith and OpenTelemetry ([formats](audit.md)). Redact sensitive fields first.
The format and common column names (`text`, `label` and similar) are detected. If
yours are different, name them with `--input-field` and `--output-field`. If the
export holds several tasks, `compile` lists them and you pick one with `--task`.

```sh
stepdown audit export.jsonl --embedding-model bge-small \
  --teacher-cost-per-call 0.002 --monthly-calls 1000000 --out audit
stepdown compile --logs export.jsonl --name ticket-intent --target-error 0.01 \
  --embedding-model bge-small --out build
stepdown report build/ticket-intent
```

The audit estimates coverage and savings at each budget and checks how
consistently your LLM labels similar inputs. Leave out the two price options to
see coverage only. The compile report lists each
route, what it accepted on held-out logs, and its certified upper bound.

In Python, pass `embedding_model="bge-small"` to `step.compile(...)`,
then save and load the result:

```python
compiled.save("build/ticket-intent")
restored = sd.load("build/ticket-intent", fallback=teacher)
label = restored("Where is my refund?")
```

If your LLM client is async, pass the `async def` function in the same places and
await the route:

```python
restored = sd.load("build/ticket-intent", fallback=ask_llm)  # async def ask_llm(text)
result = await restored.aroute("Where is my refund?")
```

## Before you deploy

* Low coverage at a tight budget may be the right answer. Don't loosen the
  budget just to get a bigger number.
* The budget bounds disagreement with your LLM, not its accuracy, and assumes
  future requests look like your logs. See [The guarantee](guarantee.md) and
  [Choosing the budget](choosing-epsilon.md).
* Keep preprocessing (including redaction) the same at serving time.
* Keep logs, caches and artifacts out of git; they contain your data.

More: [examples](https://github.com/getstepdown/stepdown/tree/main/examples) ·
[API and CLI reference](reference.md) · [Limitations](limitations.md).
