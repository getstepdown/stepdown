<p align="center">
  <img src="assets/logo-light.svg#only-light" alt="Stepdown" width="340">
  <img src="assets/logo-dark.svg#only-dark" alt="Stepdown" width="340">
</p>

<p class="tagline">Your LLM keeps answering the same classification questions. Stepdown answers the repeats locally, within an error budget you set, and sends everything else back to the LLM.</p>

<figure class="figure" markdown>
![How Stepdown handles one request](assets/flow-light.svg#only-light){ .wide }
![How Stepdown handles one request](assets/flow-narrow-light.svg#only-light){ .narrow }
![How Stepdown handles one request](assets/flow-dark.svg#only-dark){ .wide }
![How Stepdown handles one request](assets/flow-narrow-dark.svg#only-dark){ .narrow }
</figure>

```console
$ pip install "stepdown[embed]"
$ stepdown download-model
$ stepdown audit export.jsonl --embedding-model bge-small \
    --teacher-cost-per-call 0.002 --monthly-calls 1000000 --out audit
$ stepdown compile --logs export.jsonl --name ticket-intent --target-error 0.01 \
    --embedding-model bge-small --out build
$ stepdown report build/ticket-intent
```

<figure class="figure" markdown>
![Terminal demo: install, audit, compile, report](assets/demo.gif)
<figcaption>A real run on 9,978 Banking77 logs, waits cut short. The compiled step answers 57.50% of held-out requests locally with a certified upper bound of 1.00% disagreement.</figcaption>
</figure>

Want to know how much of your LLM spend Stepdown could cut? [Get a free audit](cost-audit.md).

## What it does

| Stepdown does | Stepdown does not |
|---|---|
| Learns from logged (input, LLM answer) pairs and answers repeats with an exact-match table, phrase rules and a small classifier. | Replace your LLM. Anything a route declines goes to the LLM as before. |
| Switches a route on only if held-out logs show it disagrees with your LLM on at most your budget (e.g. 1%) at 95% confidence. | Promise ground-truth accuracy. The bound is about agreement with your LLM. |
| Sends unfamiliar requests back to the LLM, and spot-checks a sample of local answers in production. | Guarantee safety under distribution shift. Fallback on new categories is measured, not proved. |
| Runs in your process. No Stepdown server and no API calls of its own. | Give per-tag guarantees for multi-label tasks, or handle free text. |

## Results at a glance

<figure class="figure" markdown>
![Share of requests answered locally](assets/chart-coverage-light.svg#only-light){ .wide }
![Share of requests answered locally](assets/chart-coverage-narrow-light.svg#only-light){ .narrow }
![Share of requests answered locally](assets/chart-coverage-dark.svg#only-dark){ .wide }
![Share of requests answered locally](assets/chart-coverage-narrow-dark.svg#only-dark){ .narrow }
</figure>

These numbers use dataset labels in place of an LLM and the embedding tier.
With a real LLM (Gemini Flash-Lite), coverage was lower because the model
labels near-identical requests inconsistently: see [Real-LLM results](real-llm.md).
All numbers, with sources: [Results](results.md).

## Where to go next

* [Two-minute tour](tour.md): what happens to a request, step by step.
* [Quickstart](quickstart.md): install, fetch the embedding model, compile your own logs.
* [Audit your logs](RUNBOOK_AUDIT.md): one command that estimates coverage and savings on an export.
* [Why is my coverage low?](why.md) and [Log label probabilities](probabilities.md): how to answer more locally.
* [The guarantee](guarantee.md): Clopper–Pearson bounds, Learn-then-Test and the novelty gate.
* [Limitations](limitations.md) and [FAQ](faq.md).
