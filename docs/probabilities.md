# Log label probabilities

Most LLM APIs can return how sure the model was, not only its answer. If you log
that, Stepdown trains its local model toward the probabilities. The certificate
does not change: it still compares local answers with your LLM's logged answers.

## Return an `Answer`

`sd.Answer` is a string with probabilities attached, so your existing code keeps
working.

```python
import stepdown as sd

def teacher(text: str) -> str:  # stands in for your existing LLM call
    if "refund" in text.lower():
        return sd.Answer("billing", {"billing": 0.95, "shipping": 0.05})
    return sd.Answer("shipping", {"shipping": 0.8, "billing": 0.2})

step = sd.Step("ticket-intent", teacher, store=".stepdown/tickets.jsonl")
step("Refund order 12")
```

For a bulk import, use an `Answer` as the label in `step.record([(text, answer)])`.
In a JSONL log, the probabilities are stored under `meta.label_probabilities`:

```json
{"input": "Refund order 12", "output": "billing", "meta": {"label_probabilities": {"billing": 0.95, "shipping": 0.05}}}
```

## Get probabilities from an API

Ask your provider for the top log probabilities of the first answer token, then
convert them:

```python
top = {"bill": -0.05, "ship": -3.0}  # token -> log probability, from the API response
probabilities = sd.from_top_logprobs(top, ["billing", "shipping"])
```

This works when labels differ in their first token. If two labels share it, such as
`card_lost` and `card_stolen`, the call raises an error. Ask the LLM to answer with
short codes (`A`, `B`, `C`) instead and map them back.

Rows without probabilities train on their answer, so you can start logging them at
any time. To compare, compile with `use_probabilities=False`, or
`stepdown compile --ignore-probabilities`.

## Does it help?

Share of requests answered locally, mean over 10 random splits of 16,521 MASSIVE
voice-assistant requests (18 labels, about 13,000 logged calls, embedding tier).
Four small open LLMs ran at temperature 0 as the teacher.

| Teacher | 1% budget: answers only | with probabilities | 3% budget: answers only | with probabilities |
|---|---:|---:|---:|---:|
| Qwen2.5-0.5B-Instruct | 6.0% | 20.9% | 17.6% | 21.0% |
| Qwen2.5-1.5B-Instruct | 3.2% | 14.2% | 22.2% | 21.6% |
| Qwen3-1.7B | 0% | 1.7% | 2.5% | 8.3% |
| SmolLM2-1.7B-Instruct | 0% | 0% | 5.3% | 7.8% |

The gain is largest at a strict budget and not guaranteed: one of the eight cells
got slightly worse, and single splits vary a lot. These are small models on one
task; larger models and hosted APIs were not tested. Compile both ways on your own
log and keep the better report only if you decide before looking at the certificate,
or split your confidence between the two: choosing after the fact weakens the bound.
