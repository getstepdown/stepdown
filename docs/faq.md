# FAQ

Unless an answer says otherwise, numbers use dataset labels in place of an LLM,
3 seeds, with the embedding tier on. Sources are on [Results](results.md) and
[Real-LLM results](real-llm.md).

## Why not just cache the LLM's answers?

A cache only helps when the exact same text comes back. On Banking77, 99.7% of
logged inputs are distinct, so an exact-match cache would answer **0%** of the
test requests. Stepdown answered **57.9%** at a 1% budget. Stepdown's first
route is an exact-match table anyway, so word-for-word repeats are handled like
a cache, with a certified check on top.

## Why not fine-tune a small model?

Fine-tuning is the better choice if you want a small model to handle *every*
request and you can maintain it. Stepdown makes a narrower bet: answer locally
only where held-out data shows agreement with your LLM, and send the rest back.
A model that answers everything also answers requests from categories it never
saw, and those answers are all wrong. For scale: on Banking77 categories held
out of the logs, TRACER answered 30.8% locally and Stepdown 1.0%.

## How is this different from TRACER?

TRACER is the closest open-source tool, and on ordinary Banking77 traffic at a
3% budget it **covers more**: 83.5% vs 60.9%. Against its PyPI release (0.3.3),
Stepdown sent 99% of requests from unseen categories back to the LLM while
TRACER answered 30.8% of them (Banking77, 3%). On CLINC150 at 3%, TRACER
exceeded its own error target on all 3 seeds (3.0–4.2% in-scope) while Stepdown
stayed at 0.5–0.6%. TRACER's unreleased `main` adds a held-out bound, so this may
change with its next release. See [Comparison](comparison.md).

## Why not BARGAIN?

[BARGAIN](https://github.com/ucbepic/BARGAIN) certifies model cascades and is
relevant prior art. Its objective is total batch accuracy with oracle sampling
on the processed batch, which differs from Stepdown's per-answer disagreement
budget. There is no matched BARGAIN result here, and no performance claim.

## Why not RouteLLM, or another model router?

A router decides *which* LLM to call. Stepdown decides whether you need to call
one at all, answering with a lookup table, phrase rules or a small CPU
classifier. There is no head-to-head benchmark against RouteLLM. If you already
run several models, a router may be simpler.

## How does this compare with TensorZero, DSPy and OpenPipe?

They solve overlapping, broader problems: an LLM gateway and optimisation
([TensorZero](https://github.com/tensorzero/tensorzero)), programming and
optimising LM pipelines ([DSPy](https://dspy.ai/)), and data collection and
fine-tuning ([OpenPipe](https://github.com/OpenPipe/OpenPipe)). Stepdown is a
smaller piece: one fixed-label call compiled into local routes with abstention
and a stated risk budget. It can sit alongside them.

## The bound is against my LLM. What if the LLM is noisy, or just wrong?

The bound is on **disagreement with your LLM**, not accuracy. If your LLM is
wrong, local answers copy the mistake. A noisy LLM doesn't break the bound: its
noise shows up as disagreement on held-out logs, so fewer routes pass and more
traffic goes back to it. With Gemini Flash-Lite every in-distribution test
stayed within budget, and local answers disagreed with the dataset labels on
2.9% (Banking77, 3% budget), while Gemini itself disagreed on 22.1%.

## Why did coverage collapse with a real LLM?

Gemini Flash-Lite labelled 14.5% of near-duplicate Banking77 pairs differently
(4% in the dataset), and changed its answer on 10–15% of the very same inputs at
temperature 0. No local model can agree with a teacher that disagrees with
itself, so less was certified: 0–34% on Banking77 and 17–32% on CLINC150 across
seeds. A synthetic teacher that was 5% wrong but consistent got 58–61%, the same
as clean labels. So accuracy is not the limit. Consistency is part of it, but a
temperature-0 LLM can repeat itself perfectly and still be hard to copy: the
requests a local model gets wrong are mostly the ones where the LLM's own
probability was split. Run [`stepdown why`](why.md) to see which applies to you,
and [log probabilities](probabilities.md) to recover some coverage. See
[Real-LLM results](real-llm.md).

## Isn't this just kNN with extra steps?

The parts are deliberately standard: an exact-match table, mined phrase rules,
logistic regression on TF-IDF and BGE features, and a nearest-neighbour novelty
check. The useful part is the gating: each route is tested on held-out logs and
switched on only if a Clopper–Pearson bound, with fixed-sequence threshold
testing, fits your budget. A plain kNN classifier answers everything; this one
answers only where the evidence allows. See [The guarantee](guarantee.md).

## Is a confidence of 0.99 a guarantee?

No. Class probabilities can be miscalibrated, especially for unfamiliar inputs.
The guarantee comes from testing on held-out logs with a valid threshold
procedure, not from the classifier's confidence. The novelty gate is a further
filter, not an oracle for unseen intents.

## Does a 1% budget mean 1% lower accuracy?

It means at most 1% of **local** answers disagree with your LLM, at the stated
confidence. Your LLM's own accuracy is a separate number, and overall
disagreement also depends on how much is answered locally.

## What happens to my data?

The library runs in your process: no Stepdown server and no API calls of its
own, and `stepdown audit` runs on your CPU. Redaction hooks are built in for
email, phone, card and IBAN, or bring your own function. The audit report
anonymises labels and leaves out examples by default. Compiled artifacts can
contain normalised inputs and vectors, so treat them as sensitive as the logs.
See [Security and data](security.md).

## Does it work fully offline?

Yes for compiling and local answers. The one download is the embedding model, which
you fetch once with `stepdown download-model` or copy over from another machine. A remote LLM is still called when a route
declines and for shadow checks. A fully offline deployment needs a local
fallback or an explicit abstain policy.

## Why do I need about 10,000 logged calls?

To claim at most 1% disagreement at 95% confidence, a route needs about **300**
held-out answers with zero mistakes (0.99³⁰⁰ ≈ 0.05), more if any are wrong, and
30% of the logs are held out for this. With 1,000 logged calls nothing was
certified; at 3,000 and a 1% budget, 2 of 3 Banking77 seeds still certified
nothing. Fewer logs mean it answers less locally, not that it answers wrongly.

## What's the latency?

With one CPU thread and the embedding tier, one `route()` call on Banking77 took
15.7 ms median and 32.2 ms p99 on a cloud VM (0.3.0), and 6.9 ms median and 28.6 ms p99
on an Apple laptop (0.1.0). For fallbacks the LLM call
itself is not included. There are no published server or GPU numbers.

## Does it handle multi-label classification?

Not with a per-tag guarantee. A tag set can be declared as an output schema, but
it is certified as one whole answer. The practical workaround is one yes/no step
per tag.

## What about drift: new intents, a new model version, seasonal traffic?

Unfamiliar inputs mostly go to the LLM: ≥95% on Banking77 and CLINC150 from
about 10k logs. That is measured, not guaranteed; on a products dataset, 3 of 20
held-out category pairs leaked to a near-identical sibling category (92–94% sent
back). A shadow monitor compares a sample of local answers (2% by default) with
the LLM and switches off routes or labels whose disagreement clearly rises, but
rare labels need many requests: roughly 70k–360k in those sibling cases.
When you change the model or prompt, run [`stepdown recheck`](recheck.md) on a few
hundred new answers to see whether you must recompile. See [Monitoring](monitoring.md).

## Much of this was written with AI coding agents. Why trust it?

Trust should come from checks you can see, not from who typed the code: about
240 tests with 93% line coverage, type checking and linting on every change, a CI job
that runs the real embedding model, and a weekly install of the published package. The
benchmark scripts and results are in the repository, along with the reviews. Those reviews caught real bugs before release; for example, an early
version let phrase rules skip the novelty check, which answered new categories
wrongly. The source is under 40 files; read it.

## Are the headline numbers realistic for my setup?

Probably optimistic. They use dataset labels as the "LLM", which are more
consistent than a real model, and the embedding tier; without it, a 1% budget
certified nothing in 5 of 6 runs. Run `stepdown audit` on your own export before
expecting anything. See [Audit your logs](RUNBOOK_AUDIT.md).
