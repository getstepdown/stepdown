<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/logo-dark.svg">
    <img alt="Stepdown" src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/logo-light.svg" width="340">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/getstepdown/stepdown/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/getstepdown/stepdown/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://pypi.org/project/stepdown/"><img alt="PyPI" src="https://img.shields.io/pypi/v/stepdown.svg"></a>
  <a href="https://pypi.org/project/stepdown/"><img alt="Python 3.10 | 3.11 | 3.12 | 3.13" src="https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg"></a>
  <a href="https://getstepdown.github.io/stepdown/"><img alt="Docs" src="https://img.shields.io/badge/docs-online-informational.svg"></a>
  <a href="https://github.com/getstepdown/stepdown/blob/main/LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-green.svg"></a>
</p>

<p align="center">
  <b>Your LLM keeps answering the same classification questions.<br>Stepdown answers the repeats locally, within an error budget you set.</b><br>
  <a href="https://getstepdown.github.io/stepdown/">Docs</a> ·
  <a href="https://getstepdown.github.io/stepdown/tour/">2-minute tour</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="https://getstepdown.github.io/stepdown/results/">Results</a> ·
  <a href="https://getstepdown.github.io/stepdown/RUNBOOK_AUDIT/">Audit your logs</a>
</p>

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/flow-dark.svg">
    <img alt="How Stepdown handles one request: exact match, then phrase rule, then small model; anything they decline goes to your LLM. Each local route is switched on only if held-out logs show it fits your error budget." src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/flow-light.svg" width="100%">
  </picture>
</p>

A lot of production LLM calls are classification: route this ticket, tag this
transaction, pick an intent. The same kinds of request come back over and over,
and every one is paid for and waited on.

Stepdown learns from your logged (input, LLM answer) pairs and builds three
local routes: an exact-match table, mined phrase rules, and a small classifier on
TF-IDF and embedding features. If you log your LLM's label probabilities, the
classifier trains on those too. It runs in your process, with no Stepdown server
and no API calls of its own. Anything the routes decline goes to your LLM as before.

The safety promise: you choose a budget such as *"disagree with my LLM on at most
1% of local answers, at 95% confidence"*. Each route is tested on held-out logs
and switched on only if a Clopper–Pearson upper bound fits the budget. If nothing
passes, nothing is answered locally, and the report says why. In production, a
sample of local answers is checked against the LLM, and routes that clearly
drift are switched off. The bound is about agreement with *your* LLM, not ground
truth, and it assumes future traffic looks like your logs.

<p align="center">
  <img alt="Terminal demo: pip install stepdown[embed], stepdown download-model, stepdown audit on 9,978 Banking77 logs reports 57% coverage at a 1% budget, stepdown compile, and the compile report showing 57.50% answered locally with a certified upper bound of 1.00%" src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/demo.gif" width="100%"><br>
  <sub>A real run of 0.3.0 with the waits cut short: install, fetch the model, audit 9,978 Banking77 logs, compile at a 1% budget, read the report. <a href="https://github.com/getstepdown/stepdown/blob/main/benchmarks/record_demo.py">Recording script</a>.</sub>
</p>

## Results

> [!IMPORTANT]
> Coverage was measured again on **0.3.0**. The headline numbers use **dataset
> labels in place of an LLM** and the **embedding tier** (`pip install "stepdown[embed]"`). With TF-IDF features only,
> a 1% budget certified nothing in 5 of 6 Banking77 and CLINC150 runs, and
> CLINC150 went over a 3% budget on all 3 seeds, because its test set has far more
> out-of-scope requests than the logs ([numbers](https://getstepdown.github.io/stepdown/results/#without-the-embedding-tier)).
> With a real LLM as the teacher, coverage was lower (third chart).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-coverage-narrow-dark.svg">
    <img alt="Share of requests answered locally, mean of 3 seeds: Banking77 57.9% at a 1% budget and 60.9% at 3%; CLINC150 40.2% at both." src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-coverage-narrow-light.svg" width="460">
  </picture><br>
  <sub>0 of 3 seeds over budget in each setting. Source: 0.3.0 reports for <a href="https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/banking77/summary.md">Banking77</a> and <a href="https://github.com/getstepdown/stepdown/blob/main/results/v0.3.0/clinc150/summary.md">CLINC150</a>. CLINC150 counts all test rows, including 1,000 out-of-scope ones.</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-unseen-narrow-dark.svg">
    <img alt="Requests from categories held out of the logs that were sent back to the LLM, mean of 3 seeds. Stepdown 99.0% in all four settings. TRACER 0.3.3: Banking77 91.2% at 1% and 69.2% at 3%; CLINC150 82.1% at 1% and 41.4% at 3%." src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-unseen-narrow-light.svg" width="460">
  </picture><br>
  <sub>A local answer to an unseen category is always wrong. TRACER 0.3.3 is its latest release as of December 2026. Where TRACER does better: on ordinary Banking77 traffic at 3% it answers 83.5% locally vs our 60.9%. Source: <a href="https://github.com/getstepdown/stepdown/blob/main/results/r2-vs-tracer-main-dc2acf0/novel-class.md">novel-class comparison</a>, <a href="https://getstepdown.github.io/stepdown/comparison/">comparison protocol</a>.</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-teacher-narrow-dark.svg">
    <img alt="Answered locally with dataset labels vs Gemini Flash-Lite as the teacher, mean of 3 seeds: Banking77 1% budget 57.9% vs none certified; Banking77 3% 60.9% vs 18.6%; CLINC150 1% 40.2% vs 18.7%; CLINC150 3% 40.2% vs 27.4%." src="https://raw.githubusercontent.com/getstepdown/stepdown/main/docs/assets/chart-teacher-narrow-light.svg" width="460">
  </picture><br>
  <sub>Gemini labelled 14.5% of near-duplicate Banking77 pairs differently, against 4% in the dataset. Stepdown can only answer locally where the LLM agrees with itself. Measured before 0.1.0; the saved Gemini answers were not kept, so this chart was not re-run. Source: <a href="https://github.com/getstepdown/stepdown/blob/main/results/real-teacher/summary.md">real-teacher results</a>, <a href="https://github.com/getstepdown/stepdown/blob/main/reviews/pr-64.md">review</a>.</sub>
</p>

## Quickstart

```sh
pip install "stepdown[embed]"
```

```python
import stepdown as sd

def teacher(text: str) -> str:  # stands in for your existing LLM call
    return "billing" if "refund" in text.lower() else "shipping"

step = sd.Step("ticket-intent", teacher, store=".stepdown/tickets.jsonl")
step.record([(f"refund order {i}", "billing") if i % 2 else (f"track package {i}", "shipping") for i in range(600)])
compiled = step.compile(target_error=0.10, confidence=0.95, shadow_rate=0)
result = compiled.route("refund order 9999")
print(result.answer, result.tier)  # billing code: answered locally, no LLM call
```

Plain `pip install stepdown` skips the embedding tier and gives much lower
coverage on real intent data. On your own logs, fetch the embedding model once and
use it:

```sh
stepdown download-model   # 128 MiB, checksum-verified; everything else runs offline
stepdown compile --logs calls.jsonl --name ticket-intent --embedding-model bge-small --out build
stepdown report build/ticket-intent
```

`calls.jsonl` holds one `{"input": ..., "output": ...}` object per logged call. CSV files
and OpenAI, Anthropic, Langfuse, LangSmith and OpenTelemetry exports work too. The
[quickstart guide](https://getstepdown.github.io/stepdown/quickstart/) has the details.
To check an export without deploying anything, run
[`stepdown audit`](https://getstepdown.github.io/stepdown/RUNBOOK_AUDIT/). If your LLM
client is async, pass the `async def` function as it is and call
`await compiled.aroute(text)`.

### Get more coverage

- **Log your LLM's label probabilities.** Return `sd.Answer(label, probabilities)`
  from your teacher and the local model trains on them. With four small open LLMs,
  coverage at a 1% budget rose from 0–6% to 0–21% (mean of 10 splits); one of eight
  settings got slightly worse. The certificate still checks answers only.
  [How and numbers](https://getstepdown.github.io/stepdown/probabilities/)
- **Ask why it is low.** `stepdown why logs.jsonl` tells you whether the problem is
  too few rows, a class-balanced log, or an LLM that is unsure or contradicts itself.
  [Guide](https://getstepdown.github.io/stepdown/why/)

### When you change the prompt or model

Even a new order of the labels in a prompt can change an LLM's answers. Before you switch,
answer a few hundred recent requests with the new setup and run
`stepdown recheck build/ticket-intent --data new-answers.jsonl`. It says whether the
artifact holds, is broken, or needs more answers to tell.
[Guide](https://getstepdown.github.io/stepdown/recheck/)

## Limitations

- **Coverage depends on how consistent and how sure your LLM is.** With Gemini Flash-Lite it
  fell to 0–34% on Banking77 and 17–32% on CLINC150 across seeds. The budget held.
- **It needs data.** With 1,000 logged calls nothing was certified. Plan on about
  10,000 logged calls per step.
- **The bound assumes future traffic looks like your logs.** Unseen categories
  mostly go back to the LLM (≥95% from about 10k logs), but that is measured, not guaranteed.
  Mixed into ordinary traffic, they pushed 2 of 3 seeds past a 1% budget (1.3–1.8%).
- **Single-label classification only, and alpha.** No production users yet; APIs may change.

All known limitations: [Limitations](https://getstepdown.github.io/stepdown/limitations/).

## Learn more

- [2-minute tour](https://getstepdown.github.io/stepdown/tour/) ·
  [How it works](https://getstepdown.github.io/stepdown/how-it-works/) ·
  [The guarantee](https://getstepdown.github.io/stepdown/guarantee/)
- [Results](https://getstepdown.github.io/stepdown/results/) ·
  [Real-LLM results](https://getstepdown.github.io/stepdown/real-llm/) ·
  [Comparison with TRACER](https://getstepdown.github.io/stepdown/comparison/)
- [Audit your logs](https://getstepdown.github.io/stepdown/RUNBOOK_AUDIT/) ·
  [Why is my coverage low?](https://getstepdown.github.io/stepdown/why/) ·
  [Label probabilities](https://getstepdown.github.io/stepdown/probabilities/) ·
  [Integrations](https://getstepdown.github.io/stepdown/integrations/) ·
  [API and CLI reference](https://getstepdown.github.io/stepdown/reference/) ·
  [FAQ](https://getstepdown.github.io/stepdown/faq/) ·
  [Changelog](https://github.com/getstepdown/stepdown/blob/main/CHANGELOG.md)

## License

Apache-2.0. See [LICENSE](https://github.com/getstepdown/stepdown/blob/main/LICENSE).
Dataset licenses and attribution are in
[benchmarks/datasets/LICENSES.md](https://github.com/getstepdown/stepdown/blob/main/benchmarks/datasets/LICENSES.md).
