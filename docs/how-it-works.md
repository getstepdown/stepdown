# How it works

<figure class="figure" markdown>
![How Stepdown handles one request](assets/flow-light.svg#only-light){ .wide }
![How Stepdown handles one request](assets/flow-narrow-light.svg#only-light){ .narrow }
![How Stepdown handles one request](assets/flow-dark.svg#only-dark){ .wide }
![How Stepdown handles one request](assets/flow-narrow-dark.svg#only-dark){ .narrow }
</figure>

## 1. Log

Wrap the function that calls your LLM in `sd.Step`, or import an existing export
(OpenAI, Anthropic, Langfuse, LangSmith, OpenTelemetry, CSV or JSONL). Each record
is one (input, LLM answer) pair. Keep one task per step: one model, one prompt,
one label set. Optional redaction hooks rewrite inputs before they are stored.
See [preparing exports](audit.md) and the [API reference](reference.md#api).

## 2. Compile three routes

| Route | What it does | Its gate |
|---|---|---|
| **Exact match** | A table of normalised inputs seen in the logs, with the LLM's answer. | The input must match exactly after normalisation. |
| **Phrase rules** | Short phrases mined from the logs that predict one label. | The rule must fire, the classifier must agree, and the input must look familiar for that label. |
| **Small classifier** | Logistic regression on TF-IDF features, plus BGE-small embeddings with `stepdown[embed]`. Trains on [label probabilities](probabilities.md) when your log has them. | Confidence above a threshold, and a novelty check: the request must be close enough to logged examples of the predicted label. |

The novelty check ranks how far a request is from training examples of the
predicted label (nearest-neighbour distances) and turns that into a conformal
p-value. Unfamiliar requests go to the LLM even when the classifier is confident.
With TF-IDF features only, far fewer requests pass at tight budgets: see
[Results](results.md#without-the-embedding-tier).

## 3. Certify

The logs are split by request: 70% to train the routes, 30% held out. On the
held-out part, each candidate gate is tested in a fixed order chosen from the
training data alone (Learn-then-Test, fixed-sequence testing). A gate passes if
the Clopper–Pearson upper bound on its disagreement with the LLM is within the
budget. Testing stops at the first failure. Only passing routes are switched on.

The compile report lists every route, how many held-out requests it accepted,
its measured disagreement and its certified upper bound. If nothing passes, the
compiled step answers nothing locally and the report says why. Details and
assumptions: [The guarantee](guarantee.md).

## 4. Serve

Call `compiled.route(text)` in process, use `aroute` for async code, or run the
loopback sidecar with `stepdown serve`. Anything a route declines goes to your
LLM. With the embedding tier, a single request takes about 7 ms locally on a laptop and
16 ms on a cloud VM ([measurements](results.md#speed-and-a-plain-cache)).

## 5. Monitor

With a teacher attached, a share of local answers (`shadow_rate`, 2% by default)
is also sent to the LLM. The monitor checks each route, and each answer label,
over windows of these samples. It switches a route or label off once its
disagreement clearly exceeds its budget. Rare labels need many samples before
anything can be concluded. See [Monitoring and drift](monitoring.md).

## Where the pieces live

* Concepts and cost arithmetic: [Concepts](concepts.md).
* Choosing the budget and confidence: [Choosing the budget](choosing-epsilon.md).
* What gets saved to disk: [Artifacts](artifact.md) and [Architecture](architecture.md).
