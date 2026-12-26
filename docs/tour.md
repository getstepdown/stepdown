# A two-minute tour

**Stepdown answers repeat LLM classification calls locally, but only where your
own logs show it agrees with the LLM within an error budget you choose.** Here is
what happens, using the Banking77 dataset: 77 banking intents, 9,978 logged calls.

<figure class="figure" markdown>
![How Stepdown handles one request](assets/flow-light.svg#only-light){ .wide }
![How Stepdown handles one request](assets/flow-narrow-light.svg#only-light){ .narrow }
![How Stepdown handles one request](assets/flow-dark.svg#only-dark){ .wide }
![How Stepdown handles one request](assets/flow-narrow-dark.svg#only-dark){ .narrow }
</figure>

**0:00 The problem.** A support app asks an LLM "which of 77 intents is this
message?" thousands of times a day. Most messages look like ones it has already
answered, but every call is paid for and waited on.

**0:15 Log what you already have.** Stepdown needs (input, LLM answer) pairs:
wrap your LLM call in `sd.Step`, or import an export from OpenAI, Anthropic,
Langfuse, LangSmith, OpenTelemetry, CSV or JSONL. Nothing leaves your machine.

**0:30 Audit before you build.** `stepdown audit export.jsonl` estimates how much
it could answer locally, what that saves, and how consistent your LLM's labels
are. On Banking77 it reports about 57% at a 1% budget and about 59% at 3%.

<figure class="figure" markdown>
![Terminal demo: install, audit, compile, report](assets/demo.gif)
<figcaption>Real run, waits cut short.</figcaption>
</figure>

**0:50 Compile three routes.** An **exact-match** table for text seen before,
**phrase rules** mined from the logs, and a **small classifier** on TF-IDF and
BGE embedding features. Each comes with a gate: the classifier must be
confident, and the request must look like logged examples of the label it predicts.

**1:05 Certify, or refuse.** 30% of the logs are held back. Each route is tested
on them in a fixed order, and switched on only if a Clopper–Pearson upper bound
on its disagreement with the LLM fits the budget. Here: 57.50% of held-out
requests answered locally, 0.58% measured disagreement, certified upper bound
1.00%. If nothing passes, nothing is answered locally, and the report says so.
[How the bound works](guarantee.md).

**1:25 Serve.** `compiled.route(text)` answers in milliseconds when a route
accepts, and calls your LLM otherwise. A sample of local answers (2% by default)
is checked against the LLM, and a route or label whose disagreement clearly
rises is switched off. [Monitoring](monitoring.md).

**1:45 The honest part.** These numbers use the dataset's labels in place of an
LLM. With a real model (Gemini Flash-Lite) the budget still held, but coverage
fell to 0–34%, because that model labels near-identical requests differently
much more often. Stepdown can only answer where your LLM agrees with itself.
[Real-LLM results](real-llm.md). If your coverage is low, [`stepdown why`](why.md)
says what is in the way, and logging your LLM's
[label probabilities](probabilities.md) often helps.

## What it promises, in one table

| Promised (under the stated assumptions) | Not promised |
|---|---|
| Among local answers, disagreement with your LLM is at most the budget, at the stated confidence (95% by default). | That local answers are correct. If your LLM is wrong, so are they. |
| Each route was tested on held-out logs it never trained on. | Anything about traffic that doesn't look like your logs. |
| If no route passes, everything goes to the LLM. | That a failed certification means your task is impossible; it may need more logs or a more consistent LLM. |
| A sampled monitor checks local answers in production. | That the monitor catches small drifts quickly. Rare labels need many requests. |
