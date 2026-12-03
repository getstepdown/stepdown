<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/logo-dark.svg">
    <img alt="Stepdown" src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/logo-light.svg" width="340">
  </picture>
</p>

<p align="center">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-orange.svg">
  <a href="pyproject.toml"><img alt="Python 3.10 | 3.11 | 3.12 | 3.13" src="https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-green.svg"></a>
</p>

<p align="center">
  <b>Your LLM keeps answering the same classification question. Stepdown answers the repeats locally, within an error budget you set, and sends everything else back to the LLM.</b><br>
  <a href="#quickstart">Quickstart</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#results">Benchmarks</a> ·
  <a href="docs/RUNBOOK_AUDIT.md">Audit your logs</a> ·
  <a href="#documentation">Docs</a>
</p>

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/hero-dark.svg">
    <img alt="Line charts: share of requests Stepdown answers locally versus number of logged calls, for Banking77 and CLINC150 at 1% and 3% error targets, with each seed shown" src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/hero-light.svg" width="100%">
  </picture><br>
  <sub>Banking77 and CLINC150, Stepdown on <code>main</code>, 3 seeds per point (seeds that certify nothing sit at 0%). <b>Dev only: dataset labels stand in for the LLM.</b> Numbers: <a href="reviews/stage-bc-dc2acf0.md#appendix-a-stepdown-numbers-on-main-dc2acf0-recomputed-from-per-request-records-2026-11-25">review appendix A</a>.</sub>
</p>

> [!IMPORTANT]
> **What is measured:** disagreement with the teacher (your LLM) among the requests Stepdown answers locally. It is certified on held-out logs at a stated confidence (95% by default), assuming future requests look like the logged ones.
>
> **What isn't:** accuracy against ground truth, and requests that differ from your logs. The main results use dataset labels as the teacher. The first real-LLM result, Gemini Flash-Lite on the free tier, is [below](#real-llm-teacher-gemini-flash-lite): the guarantee held, and coverage depended on how consistently the LLM answers similar requests. Stepdown is **alpha**: no production users yet, and APIs may change. Cloud-provider adapters are tested with mocks only.

**Contents:**
[Why Stepdown](#why-stepdown) ·
[Installation](#installation) ·
[Quickstart](#quickstart) ·
[How it works](#how-it-works) ·
[Results](#results) ·
[Limitations](#limitations) ·
[Documentation](#documentation) ·
[Reference](#reference) ·
[License](#license)

## Why Stepdown

Many products call an LLM for the same small decision thousands of times a day:
route this ticket, categorize this transaction, tag this email. Most of those
requests look like ones the LLM has already answered, but every call is still
paid for and waited on.

Stepdown compiles those logged calls into local code and a small model, then
decides **per request** whether it may answer locally:

- **A certified error budget.** You pick the budget, e.g. "disagree with my LLM
  on at most 1% of local answers, at 95% confidence". Stepdown tests every local
  route on held-out logs and only enables routes that pass. If nothing passes,
  it answers nothing locally and says so.
- **New inputs fall back to the LLM.** The local model checks whether a request
  resembles examples of the label it predicts. Unfamiliar requests go to the
  LLM, and a live monitor can switch a local route off if sampled disagreement
  rises.
- **Offline.** Compiling and serving run on your machine. No Stepdown server,
  and no API calls of its own.

## Installation

Python 3.10–3.13:

```sh
pip install stepdown                # library and CLI
pip install "stepdown[embed]"       # optional: offline embedding tier (see Reference)
```

To install from source instead:

```sh
git clone https://github.com/getstepdown/stepdown.git
cd stepdown
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -e .            # library and CLI
python -m pip install -e '.[embed]'   # optional: offline embedding tier
```

## Quickstart

```python
import stepdown as sd

def teacher(text: str) -> str:  # stands in for your existing LLM call
    return "billing" if "refund" in text.lower() else "shipping"

step = sd.Step("ticket-intent", teacher, store=".stepdown/tickets.jsonl")
step.record([(f"refund order {i}", "billing") if i % 2 else (f"track package {i}", "shipping") for i in range(600)])
compiled = step.compile(target_error=0.10, confidence=0.95, shadow_rate=0)
result = compiled.route("refund order 9999")
print(result.answer, result.tier)     # "billing" from a local tier, or the teacher's answer
print(compiled.report.to_markdown())  # coverage per tier and the certified bound
```

The toy teacher is trivially learnable, so everything is answered locally. On
real logs, expect partial coverage, and possibly none: see [Limitations](#limitations).
To try it on your own export without writing code, run `stepdown audit`
([runbook](https://github.com/getstepdown/stepdown/blob/main/docs/RUNBOOK_AUDIT.md)). More examples are in [`examples/`](https://github.com/getstepdown/stepdown/tree/main/examples).

## How it works

```mermaid
flowchart LR
    R([request]) --> E{exact match<br/>seen before?}
    E -- yes --> A([local answer])
    E -- no --> P{phrase rule matches,<br/>model agrees and<br/>input familiar?}
    P -- yes --> A
    P -- no --> M{local model:<br/>confident and<br/>input familiar?}
    M -- yes --> A
    M -- no --> L([LLM answers])
    A -. sampled shadow checks .-> S[[monitor: disables a<br/>route if disagreement rises]]
```

1. **Log.** Wrap the function that calls your LLM in `sd.Step`, or import an
   existing export (OpenAI, Anthropic, Langfuse, LangSmith, OpenTelemetry, CSV, JSONL).
2. **Compile.** Stepdown builds the routes: an exact-match table, mined phrase
   rules, and a TF-IDF (optionally plus BGE embeddings) classifier with a
   confidence and novelty gate.
3. **Certify.** It tests the routes on held-out logs with a fixed sequence of
   thresholds (Learn-then-Test with Clopper–Pearson bounds), and enables only
   routes whose upper error bound is within budget. The report says what passed and why.
4. **Serve.** In process, or with the loopback sidecar (`stepdown serve`).
   Anything a route declines goes to the LLM.

Details: [concepts](https://github.com/getstepdown/stepdown/blob/main/docs/concepts.md) · [what the error budget means](https://github.com/getstepdown/stepdown/blob/main/docs/guarantee.md) · [monitoring](https://github.com/getstepdown/stepdown/blob/main/docs/monitoring.md).

## Results

Dev only: **dataset labels stand in for the LLM**. Same official test splits, 3 seeds,
Stepdown `main` at `dc2acf0`. Each number links to its source.
Commit hashes refer to pre-release development history.

| Dataset | Logged calls | Error budget | Answered locally | Measured error on local answers | Seeds over budget |
|---|---:|---:|---:|---:|---:|
| Banking77 (77 intents) | 9,978 | 1% | **57.9%** ± 1.6 | 0.88% | 0/3 |
| Banking77 | 9,978 | 3% | 60.9% ± 1.0 | 1.19% | 0/3 |
| CLINC150 (151 intents) | 15,080 | 1% or 3% | **40.2%** of all rows ± 0.6 | 0.69% | 0/3 |

Source: [review appendix A](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#appendix-a-stepdown-numbers-on-main-dc2acf0-recomputed-from-per-request-records-2026-11-25),
recomputed from per-request records; they match the committed [Banking77](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-main-dc2acf0/b/banking77-stepdown/summary.md) and [CLINC150](https://github.com/getstepdown/stepdown/blob/main/results/dev/r2-main-dc2acf0/b/clinc150-stepdown/summary.md) reports. CLINC150's test includes 1,000 out-of-scope rows. Of the in-scope rows, Stepdown answers about 49%. [In-scope vs out-of-scope errors](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/scope-breakdown.md).

<details>
<summary>Banking77, including shifted-traffic stress tests</summary>

<p align="center">
  <a href="results/dev/r2-main-dc2acf0/c/banking77-matrix/summary.md"><img alt="Banking77: share of requests Stepdown answers locally versus logged calls, for ordinary traffic and two shifted-traffic stress tests, at 1% and 3% error budgets" src="https://raw.githubusercontent.com/getstepdown/stepdown/main/results/dev/r2-main-dc2acf0/c/banking77-matrix/coverage-vs-size.svg" width="90%"></a><br>
  <sub><b>Banking77, Stepdown on <code>main</code>, mean of 3 seeds. Dev only: dataset labels stand in for the LLM.</b>
  Y-axis: share of requests answered locally. <code>('iid', ε)</code> is ordinary traffic at a 1% or 3% error budget.
  <code>unseen-class</code> is requests from categories held out of the logs; these should fall back to the LLM, so near-zero is the intended result.
  <code>subset-to-full</code> is logs missing those categories, tested on all traffic.
  <a href="results/dev/r2-main-dc2acf0/c/banking77-matrix/summary.md">Full results</a>.</sub>
</p>

</details>

**Versus TRACER 0.3.3** (same splits, same embeddings; TRACER uses its own 90% confidence vs our 95%):

- **On never-seen categories on a banking-intent dataset** (Banking77, categories held out of the logs, 3% budget, 3 seeds), Stepdown answered 1.0% of them locally and TRACER 0.3.3 answered 30.8%. All of those local answers were wrong, by construction. [Source](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md); an earlier Stepdown build measured 1.25% vs 21.8% ([review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-35.md)).
- **On CLINC150**, TRACER 0.3.3 exceeded its own error target on 3/3 seeds at 3% (in-scope rows only: 3.0–4.2%), and Stepdown stayed under (0.5–0.6%). [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#13-is-clincs-tracer-exceedance-just-the-oos-prior-shift).
- **Where TRACER does better:** on Banking77 at a 3% budget it answers 83.5% locally vs our 60.9%, and it stayed within target on 2/3 seeds. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#14-other-stage-b-observations).

TRACER's GitHub `main` (not yet released) adds a held-out bound; these comparisons are against the PyPI release, 0.3.3. Full results: [accepted error](https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/accepted-error.md) · [comparison protocol](https://github.com/getstepdown/stepdown/blob/main/docs/comparison.md).

### Real-LLM teacher (Gemini Flash-Lite)

Same harness and splits, with `gemini-3.5-flash-lite` (free tier, $0) labelling the logs and answering fallbacks in place of the dataset labels. 3 seeds.

| Dataset | Error budget | Answered locally | Measured disagreement with Gemini on local answers | Seeds over budget |
|---|---:|---:|---:|---:|
| Banking77 | 1% | 0% (nothing certified) | — | 0/3 |
| Banking77 | 3% | 18.6% (0 / 33.5 / 22.4) | 0.75% (2 seeds that certified) | 0/3 |
| CLINC150 | 1% | 18.7% ± 1.3 | 0.67% | 0/3 |
| CLINC150 | 3% | 27.4% ± 3.8 | 1.46% | 0/3 |

> [!NOTE]
> **The guarantee held in every cell. Coverage was lower than with dataset labels (58–61% and 40%) because this model often labels near-identical requests differently:** 14.5% of near-duplicate Banking77 pairs, against 4% in the dataset labels. On repeat calls at temperature 0 it changed its answer for 10–15% of the very same inputs. A teacher that's wrong but consistent is certified as well as the dataset labels; one that contradicts itself can't be, by design. Batching inputs wasn't the cause: one-at-a-time calls weren't more accurate on a partial live check.
>
> Against the datasets' own labels, Gemini Flash-Lite was wrong on 22.1% of Banking77 and 13.3% of CLINC150 test rows, using bare label names as the prompt. Stepdown measures agreement with your LLM, so its local answers inherit the LLM's mistakes.

[Results](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md) · [review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md)

## Limitations

- **Small data.** With 1,000 logged calls Stepdown certified nothing on either
  dataset (0% answered locally). At 3,000 calls and a 1% budget, 2 of 3 seeds
  still certify nothing. Plan on ~10k logged calls per step. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#appendix-a-stepdown-numbers-on-main-dc2acf0-recomputed-from-per-request-records-2026-11-25)
- **Phrase rules now pass the same familiarity check, at a coverage cost.**
  A rule answers only if the local model agrees and the input looks familiar
  for that label. On a 10-category product dataset, requests from categories
  missing from the logs now fall back to the LLM ≥95% of the time on the three
  held-out category pairs the rule-gating change was tested on (95.1–100%). Before that change, about
  half were answered locally, all wrongly. The price: ordinary-traffic coverage
  fell from about 79% to about 47% (46.9% at both a 1% and a 3% budget).
  [Source review](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-44.md) · [3% update](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-53.md#1-does-model-expansion-certifies-at-1-lower-ε3-coverage)
- **Near-duplicate categories can still slip through.** Across 20 held-out
  category pairs, fallback stayed ≥95% on 17 at both a 1% and a 3% budget.
  The 3 misses each held out fridge-freezers while fridges or freezers remained.
  Phrase rules sent those requests to the remaining sibling category, and
  fallback dropped to 92–94%. With shadow checks on, the monitor turns off an
  answer label once enough sampled checks show it disagrees with the LLM more
  than the higher of the budget and that label's compile-time bound. At a 2% shadow rate, that took roughly 70k–360k requests
  in these cases.
  [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-53.md#4-do-the-20-pair-sibling-holdouts-now-pass-95) · [study](https://github.com/getstepdown/stepdown/blob/main/reviews/round3-familiarity.md#results-uci_products-dev-only-dataset-labels-as-teacher)
- **Per-label drift checks only catch large shifts when examples are sparse.**
  For text-to-label steps, the monitor switches a label off once its live
  disagreement clearly exceeds the higher of the error budget and that label's
  compile-time bound. Certification has about 20 examples per label on Banking77
  and CLINC150, so the median bound there is about 35%. Labels with three
  examples get about 95%, which in practice means they are never switched off.
  With hundreds of examples per label (products), bounds were 1.3–4.7%.
  After a tier is disabled, the surviving tier starts a fresh label window
  against its own bound for that label. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-56.md#12-looseness-smallest-n-labels)
- **New-category fallback is measured, not guaranteed.** On Banking77 and
  CLINC150, requests from categories missing from the logs fall back to the LLM
  ≥95% of the time from about 10k logged calls. At 3k, individual seeds drop to
  about 94%. [Source](https://github.com/getstepdown/stepdown/blob/main/docs/benchmarks.md#review-corrections-current-main-dev-only-label-as-teacher)
- **Multi-label tasks aren't supported.** A tag set is treated as one whole
  label, with no per-tag guarantee. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/stage-bc-dc2acf0.md#3-goemotions)
- **Coverage depends on how consistent your LLM is.** Stepdown can only answer
  locally where the LLM answers similar requests the same way. With Gemini
  Flash-Lite as teacher, coverage fell to 0–34% on Banking77 and 17–32% on
  CLINC150 across seeds, against 40–61% with dataset labels. The budget still held.
  A stronger model, defined labels or a more consistent prompt raise the ceiling;
  Stepdown can't. [Source](https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md#3-why-did-coverage-collapse)
- **Results are dev-only.** The main results use dataset labels as the teacher.
  The one real-LLM result is a cheap model on two public intent datasets, with
  frozen cached answers, not live traffic. [Source](https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md)
- **The bound assumes future traffic looks like your logs.** It covers disagreement
  with your LLM, not ground-truth accuracy, and not shifted, adversarial or
  correlated traffic. The embedding path works best with English text.

Full list: [docs/limitations.md](https://github.com/getstepdown/stepdown/blob/main/docs/limitations.md).

## Documentation

| | |
|---|---|
| [Quickstart](https://github.com/getstepdown/stepdown/blob/main/docs/quickstart.md) | Recording a step and compiling it |
| [Concepts](https://github.com/getstepdown/stepdown/blob/main/docs/concepts.md) | Teacher, tiers, coverage, disagreement |
| [What the error budget means](https://github.com/getstepdown/stepdown/blob/main/docs/guarantee.md) | The statistical claim and its assumptions |
| [Monitoring](https://github.com/getstepdown/stepdown/blob/main/docs/monitoring.md) | Shadow sampling and automatic disable |
| [Artifacts](https://github.com/getstepdown/stepdown/blob/main/docs/artifact.md) | Saved format, signing, loading |
| [Audit your logs](https://github.com/getstepdown/stepdown/blob/main/docs/RUNBOOK_AUDIT.md) | One-command offline audit of an export |
| [Benchmark methodology](https://github.com/getstepdown/stepdown/blob/main/docs/benchmarks.md) | Datasets, baselines, metrics, review corrections |
| [Limitations](https://github.com/getstepdown/stepdown/blob/main/docs/limitations.md) · [Comparison](https://github.com/getstepdown/stepdown/blob/main/docs/comparison.md) | Known failures; TRACER, BARGAIN and caches |
| [Security](https://github.com/getstepdown/stepdown/blob/main/docs/security.md) · [FAQ](https://github.com/getstepdown/stepdown/blob/main/docs/faq.md) | Threat model; how it compares |

## Reference

The full API, CLI and configuration reference.

### API

Use `Step` to log a text-to-label teacher, then compile the log into a local
classifier. Python 3.10–3.13 is supported.

```python
import stepdown as sd


def teacher(text: str) -> str:
    return "billing" if "refund" in text.casefold() else "shipping"


step = sd.Step("ticket-intent", teacher, store=".stepdown/tickets.jsonl")
step("Where is my package?")
step.record(
    [
        (f"request a refund {i}", "billing") if i % 2 else (f"track my package {i}", "shipping")
        for i in range(600)
    ]
)

compiled = step.compile(target_error=0.10, confidence=0.95, shadow_rate=0)
result = compiled.route("Request a refund 700")
print(result.answer, result.tier, result.reason)
print(compiled.report.to_markdown())

compiled.save("build/ticket-intent")
restored = sd.load("build/ticket-intent", fallback=teacher)
metrics = sd.evaluate(
    restored,
    [("Track my package 701", "shipping")],
    cost_teacher=0.002,
)
print(metrics.coverage, metrics.cost_savings)
```

Use `@sd.step("ticket-intent", store="tickets.jsonl")` to decorate a teacher.
The default path is `.stepdown/<name>.jsonl`. Use a `.db` path for SQLite when
several processes write to the log or logs grow large. An optional
`redact(text)` function transforms inputs before storage. The teacher receives
the original text. If redaction changes features the classifier needs,
apply the same preprocessing to production inputs.

The compiler can certify the code tier, the model tier, or both. When a local
route fails its checks, the wrapper calls the teacher. A loaded artifact without
a fallback raises `sd.Abstain` with a reason. `evaluate` can replay the paired
teacher labels for fallback when no teacher is configured.

The confidence bound applies to disagreement with the teacher among local
answers. It assumes logged and future requests are independent draws from
the same distribution. Repeated inputs count at their observed frequency.
The compiler evaluates consistent exact lookups and rules on held-out requests.
Correlated retries or sessions can invalidate the independence assumption.
The report includes shadow sampling in estimated savings.

When a teacher is attached, optional shadow sampling checks a random share of
local answers against it. In v0.1 the check is synchronous by default. The
monitor checks each tier after each complete window of shadow observations. It
disables the tier when the lower error bound exceeds its budget. A per-tier
false-alarm allowance is spread across repeated windows. For text-to-label
steps it also checks each answer label, pooling that label's rule, exact and
model answers. A label is disabled when its lower error bound exceeds the
higher of ε and the label's own compile-time bound, which is saved in the
artifact. If a tier is disabled, label checks restart on the surviving tier
against that tier's per-label bounds. Labels without a bound, structured
outputs and artifacts built before per-label bounds get tier checks only. A compiled `Step`
logs shadow and fallback responses to its store. Set `compiled.monitor.on_disable` to receive the disabled key (a tier, or
`label:<answer>`) and observation details. The current disable state can be saved to a new artifact directory.

Use `await compiled.aroute(text)` with an `async_fallback` supplied to
`compile_step` or `load`. Shadow checks run in the background. Use
`await compiled.drain_shadow()` during shutdown to finish pending checks.
Each step admits at most 32 pending observations by default. Set
`compiled.configure_shadow(max_pending=...)` to change the limit.
`compiled.shadow_dropped` counts selected samples dropped before dispatch
when the limit is full. A shutdown without draining can lose pending samples.
Call `compiled.persist_monitor("requests.sqlite")` before serving to keep
window counts and disabled tiers in SQLite. Call it with that database again
after loading the same artifact. JSONL users can use a separate SQLite file.

Use `compiled.configure_fallback(timeout=2, max_concurrency=4, on_fallback_error=handler)`
to bound the caller's wait and optionally supply a replacement answer.
Exceptions propagate by default. `RouteResult.fallback_latency_ms` measures
the fallback path. Replacement answers stay out of the teacher log.
Timed synchronous work uses each step's own worker pool. An already running
Python callable can continue consuming resources after the caller times out.

Load artifacts with the Unicode data version used at compile time and, when
a model is enabled, the matching scikit-learn version. Formats 2 and 3 store the
model head in JSON and numeric arrays. Format 3 requires a runtime that
supports class-normalized novelty scoring. For a trusted format 1 artifact,
`load(..., legacy_joblib=True)` enables the old Joblib reader and warns that
it can execute code. Artifact destination directories must be new or empty.

Install `stepdown[sign]` to sign artifacts using a local PEM Ed25519 key.
`stepdown sign build/tickets --private-key signing.pem` writes a detached
signature. Verify with `stepdown inspect build/tickets --verify-key public.pem`
or `load(..., verify_key="public.pem")` using a trusted public key.
Signed artifacts require an explicit key or `STEPDOWN_VERIFY_KEY`. Use
`require_signature=True` or `--require-signature` to require a signature.
To sign with an encrypted PEM in the CLI, set `STEPDOWN_SIGN_PASSPHRASE`.

```sh
stepdown compile --logs tickets.jsonl --name ticket-intent --target-error 0.01 --out build/
stepdown report build/ticket-intent
stepdown inspect build/ticket-intent
stepdown eval build/ticket-intent --data held-out.jsonl --cost-teacher 0.002
```

`stepdown serve build/ticket-intent` starts the optional `[serve]` sidecar at
`127.0.0.1:8080`. Send `{"input":"text"}` with `Content-Type: application/json`
to `POST /route` for a JSON `RouteResult`. The server binds to loopback, checks
the request's host and origin, and limits request bodies. To require bearer
authentication, set `STEPDOWN_SERVE_TOKEN` in the server environment and pass
the token in the client's `Authorization` header. A fallback can be a local command or a trusted
`--fallback-entrypoint module:function`.

#### Offline embedding model

For 1,000–5,000 logged requests, `compile_step(..., small_data="max_power")`
starts threshold testing at the candidate with the highest projected power
on training folds. For mostly repeated inputs, `small_data="exact_first"`
lets training select an exact-only policy and spend the full confidence
budget on its one held-out test. Use `--small-data` for either option in
`stepdown compile`. The default planner remains available.

Install the optional CPU runtime with
`pip install "stepdown[embed]"`. The
embedding path combines TF-IDF and BGE scores and checks how close a request
is to examples of the predicted label. It works best with English text.

The following commands provision the pinned encoder once. The library reads
the resulting local files when compiling and serving.

```sh
encoder=data/embeddings/bge-small-en-v1.5
revision=5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
encoder_url="https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$revision"
mkdir -p "$encoder"
curl -fL "$encoder_url/onnx/model.onnx" -o "$encoder/model.onnx"
curl -fL "$encoder_url/tokenizer.json" -o "$encoder/tokenizer.json"
curl -fL https://raw.githubusercontent.com/FlagOpen/FlagEmbedding/master/LICENSE -o "$encoder/LICENSE"
```

Pass `embedding_model="data/embeddings/bge-small-en-v1.5"` to `Step.compile`
or `compile_step`. The CLI accepts `--embedding-model`. To enable the same
model in a runner that calls the existing API, set `STEPDOWN_EMBEDDING_MODEL`
to the local directory. Reports show `tfidf+bge` when this path is configured.

Set `STEPDOWN_ONNX_THREADS` to tune CPU inference. The default is two
intra-op threads. Use `--encoding-cache` on compile or audit to store frozen
features in `.stepdown/cache`. Reuse requires the same model and ordered
input batches, which preserves the original padding and certified thresholds.
Keep the cache private because it contains embeddings derived from your log.

An artifact with a certified embedding model copies the encoder and tokenizer
into its checksummed bundle so it can be loaded offline on another machine
with the extra installed. The report lists the size of those encoder files.
The default loader accepts the pinned BGE bundle. Pass
`allow_custom_encoder=True` only for a trusted custom bundle.
The unseen-class benchmark measures rejection under
shift. The compile-time error bound assumes independent requests from the
same distribution.

The embedding compiler chooses a novelty floor using simulated unknown classes
from five label-disjoint training folds, when enough labels are available.
The fixed sequence starts at the highest training-fold projected power.
At error budgets of 3% and higher, ordinary candidates must satisfy the
novelty check without confidence credit. Confidence thresholds of 99% and
above may use the tighter profile's training-derived novelty cutoff.
One independent request sample still determines certification. The training
novelty check measures likely rejection under shift.

#### Importing logs

`stepdown.importers.load_logs(path)` reads local JSONL, CSV and JSON exports.
It groups records by step identity and available prompt metadata. System prompt
templates mask dates, UUIDs, emails, request ID fields, long digit runs, and
explicit customer or user name fields. Ordinary numeric policy limits stay
part of the task identity. Pass `exact_system_prompt=True` when literal values define
different tasks, or `step_key="metadata.task"` to use a trusted task ID as the
grouping key. `ignore_system_prompt=True` keeps explicit step and prompt version
metadata. Review the group size distribution, teacher counts and warnings
before using a mixed export. Pass
`input_field` and `output_field` for custom fields such as
`request.messages[-1].content`. `strict=False` counts rejected rows, and
`case_insensitive=True` and `label_map` control label normalization. Unrecoverable
CSV parsing errors set `truncated_after_row` and add a warning in lenient mode.

Built-in `redactors` options are `email`, `phone`, `card`, and `iban`.
They replace patterns in inputs before compilation. The phone pattern covers
common North American and plus-prefixed international formats. The card pattern
does not validate a Luhn checksum. All four may miss unusual formats or match
unrelated identifiers. Apply equivalent preprocessing at
inference. Keep artifacts private because exact matches, rules, vocabularies
and reference vectors can reveal training data.

The provider adapters follow the documented observation, run and span shapes.
Export payload field paths differ across applications.
[Langfuse observation export](https://langfuse.com/docs/api-and-data-platform/features/export-to-blob-storage) ·
[LangSmith run fields](https://docs.langchain.com/langsmith/smith-api/public/read-shared-dataset-examples-with-runs) ·
[OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)

```sh
stepdown audit prospect.jsonl --format auto --lenient --redact email \
  --target-error 0.01,0.03 --teacher-cost-per-call 0.004 \
  --monthly-calls 2000000 --out audit/
```

The audit writes a versioned JSON report with source, input and encoder
checksums, a Markdown summary, and seed-zero
artifacts for each step and budget with enough data to compile. Savings ranges
describe three seed runs and include configured shadow and local inference
costs. The data-sufficiency curve reports measured coverage from 25%, 50%,
and 100% samples. The report includes the export's filename. By default it
anonymizes labels and omits examples. Use `--show-labels` for redacted label
names, or `--show-examples` to include redacted example text as well. Use
`--step-key` for a trusted custom task identifier, or
`--step-field` to group by both that field and the available prompt metadata.
`--ignore-system-prompt` groups without prompt text. Use `--exact-system-prompt`
when literal prompt values change the task.

`stepdown doctor --embedding-model /path/to/encoder --artifact build/tickets`
checks Python, extras, local encoder checksums and disk space, and verifies an
artifact manifest without loading its model. Add `--json` for automation.
`stepdown eval --fallback-cmd ...` gives a local fallback process 30 seconds
per request by default. Set `--fallback-timeout` to change that limit.

#### Finite structured outputs

Pass `output_schema={"type": "object", "properties": {...}}` to `compile_step`
for objects with required enum or boolean fields. Teacher outputs are JSON
strings. Stepdown trains a policy for each field and certifies the combined
policy on one independent request split. Field proposals fit all of the
outer training data and choose gates from training folds. It returns canonical JSON when every
field accepts. Any abstention sends the entire request to the teacher.

The default `certification="joint"` checks whole-object disagreement.
`certification="per-field"` accepts an optional `field_errors` mapping and
shares the confidence budget across the fields. Each field is tested on the
same requests accepted by all fields. The report includes a joint union bound.

An array schema with `items={"enum": [...]} ` supports tag sets and measures
whole-set disagreement. A string schema with an `enum` constrains labels to a
finite catalog. Use `--output-schema` to pass a schema file to the compile CLI.
Free-text outputs fall outside this API because an exact-output certificate
needs a fixed, finite vocabulary of locally producible answers.

## License

Apache-2.0. See [LICENSE](https://github.com/getstepdown/stepdown/blob/main/LICENSE). Dataset licenses and attribution are in
[benchmarks/datasets/LICENSES.md](https://github.com/getstepdown/stepdown/blob/main/benchmarks/datasets/LICENSES.md).
