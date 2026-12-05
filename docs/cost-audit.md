# Cost audit

<p class="tagline">Send me a sample of your LLM classification or routing logs. Within 48 hours you get a written report on how many of those calls Stepdown could answer locally, and what that would save each month.</p>

## What you send

* A sample of logged calls: the input text and the label your LLM returned.
  JSONL, CSV, or an export from OpenAI, Anthropic, Langfuse, LangSmith or
  OpenTelemetry all work ([formats](audit.md)).
* One task per file: one model, one prompt, one label set.
* Your monthly call volume and cost per call, so the savings figure uses your numbers.

More logs give a firmer answer. In our benchmarks, 1,000 logged calls were
never enough to certify anything, and about 10,000 per task usually were
([data](results.md#how-much-data-you-need)).

## What you get back

A written report, within 48 hours, covering:

* **Calls answered locally:** the share Stepdown could handle within your error
  budget (for example, disagreeing with your LLM on at most 1% of local answers).
* **Monthly savings:** that share applied to your call volume and cost per call.
* **How consistent your LLM is:** how often it gives different answers to the
  same or near-identical inputs. This sets the ceiling on what can be answered locally.

The report is an estimate from your sample, not a promise. For scale: on public
intent datasets with clean labels, Stepdown answered 40–61% of requests locally;
with Gemini Flash-Lite as the LLM, 0–34%, because that model often labelled
similar requests differently ([results](results.md), [real-LLM results](real-llm.md)).
Some logs will show little to gain, and the report will say so.

## Your data

Logs are processed on my laptop and deleted afterward. Remove anything sensitive
before sending; the analysis only needs the input text and the label.

## Price

* **The first 3 audits are free**, in exchange for permission to quote the results.
* After that, **$199 per report**.

## Get in touch

Email [arnav.mit10@gmail.com](mailto:arnav.mit10@gmail.com?subject=Stepdown%20cost%20audit)
with a line about your task (what you classify, rough monthly volume). I'll
reply with how to send the sample.

Prefer to run it yourself? [`stepdown audit`](RUNBOOK_AUDIT.md) is free and runs on your machine.
