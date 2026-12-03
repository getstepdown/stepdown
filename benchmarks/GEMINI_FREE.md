# Gemini Free Tier teacher study

This is the only benchmark that calls a live cloud API, and it runs at $0 on a free tier. Anthropic/OpenAI
adapters remain mock-only. Use a Gemini project on **Free Tier with billing
unlinked**; the operator confirmed that configuration on December 1, 2026.
A model having free pricing does not make a billing-enabled project's calls free.
The generation API has no per-request free-only flag. Keep billing disabled.
The key is read only from `GEMINI_API_KEY`, sent in an HTTPS header to Google's
fixed endpoint, never in command arguments, URLs, logs, caches or commits.

Verified choices: **gemini-3.8-flash** and **gemini-3.5-flash-lite**, standard
`generateContent`, low thinking,
temperature 0. One model is selected by a tiny availability probe before collecting study labels;
it is then frozen and recorded. No mid-study model fallback, tools, grounding, paid server cache, or paid
Batch API. By default, 100 independent inputs share an ordinary request; this is prompt
grouping, not Google's Batch API. Train/test prompt groups are kept separate.
Returned integer IDs map to a frozen category catalog; the complete response,
usage metadata and returned model version are journaled privately. A revision
change, refusal, truncation or malformed output stops instead of substituting
labels or silently requesting an answer again.

SQLite commits `inflight` before dispatch, then each received response before
parsing. Completed and received responses survive restarts. The user explicitly
authorized free-tier resends after ambiguous outcomes: timeout, interrupted read,
Wi-Fi loss, sleep/wake and recovered inflight work now retry indefinitely with
persistent exponential backoff. An unreceived generation may run again; cached
successful answers are never requested or overwritten. HTTP 408/500/502/503/504
also back off. Error logs retain exception class names only, never raw credential
or network exception strings. Billing/paid-tier/permission failures, changed
credentials/revisions and invalid output remain explicit stops.

Concurrent writers are rejected. Explicit cache-preserving migration can change
request grouping or scope: old requests/responses remain auditable, pending
groups are superseded, and only uncached inputs are scheduled. Larger successful
test batches use actual dataset inputs and are imported into the production
cache. Synthetic availability probes remain outside the measurements.

Local pacing stays one request/minute and a conservative 25k estimated input
TPM. Retry metadata is respected; only a real daily quota signal causes a
Pacific-midnight pause. A long history of network failures does not turn a
minute quota into a daily stop. Provider quotaId/quotaValue data are saved when
returned. Google exposes project-specific limits in AI Studio, not via this API
key; unavailable dashboard access is not evidence of a particular RPD cap.

The detached supervisor restarts after process/network failures with backoff,
and never turns on billing or rotates models/keys. If an actual daily limit
implies more than about three quota days remain, it forks a smaller study,
preserves all cached answers and full-study artifacts, and records the changed
training/test scope. Prefer 5k logged rows with full tests; only very small quotas
require smaller prefixes/tests. --train-limit and --test-limit expose the exact
scope. No incomplete PR is opened.

Full size, Banking77 + CLINC150, seeds 0/1/2, epsilon 1%/3%, confidence 95%,
IID + unseen-class. All compile/calibration answers and teacher fallbacks come
from frozen Gemini labels, never dataset labels. A held-out class is excluded
from both true training labels and teacher training outputs. Report both accepted
error against Gemini and against ground truth, full-system true error, teacher
true-label error, coverage and unseen fallback. No acceptance means undefined
conditional error. The reference is frozen and batched; results do not establish
a guarantee against future independently sampled API calls or distribution shift.

To prepare without generation, then run/resume (Python 3.11 with existing bench
and embed dependencies):

```sh
export STEPDOWN_MAX_USD=0
export OMP_NUM_THREADS=15 OPENBLAS_NUM_THREADS=15 MKL_NUM_THREADS=15
export STEPDOWN_ONNX_THREADS=15 LOKY_MAX_CPU_COUNT=15
PYTHONPATH=src:. python -m benchmarks.gemini_benchmark \
  --data-dir /path/to/cached/data \
  --embedding-model /path/to/bge-small-5c38ec7c405e \
  --encoding-cache /path/to/private/encoding-cache \
  --batch-size 100 --teacher-model gemini-3.5-flash-lite \
  --prepare-only --free-tier-confirmed
```

Remove `--prepare-only`, add `--resume`, and launch under `nohup` for execution.
`--once` exits on a saved quota/rate pause instead of waiting. No cap is raised
above $0. Confirmation is stored under ignored `data/gemini-free/` and bound to
the key; don't put a key in the command. The actual job runs an immutable source
snapshot and writes progress to `results/real-teacher/status.json` plus private
`data/gemini-free/STATUS.txt` and `progress.log`.

`--publish-repo /path/to/checkout` commits only aggregate results, pushes the task
branch and opens/reuses a PR **only after all 24 configuration cells are complete**
(or explicitly N/A due to teacher-class collapse). Source identity and physical
machine/provider are recorded; a changed identity cannot silently resume a study.
Raw prompts, responses, labels, artifacts and credentials remain under ignored
data/. README.md and reviews/ are not edited.

Sources checked December 1, 2026: [pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash),
[billing](https://ai.google.dev/gemini-api/docs/billing),
[project rate limits and Pacific resets](https://ai.google.dev/gemini-api/docs/rate-limits),
[model configuration](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash).

Teacher predictions are generated once and reused across all seeds/budgets.
Seed variation measures the compiler's data partitions, not fresh independent
Gemini draws. Report tables use unweighted means and sample standard deviations
across defined seed rates; per-seed counts make alternative aggregations auditable.

Routing latency fields, if present, cover batched local routing with frozen
teacher lookups, not live Gemini serving latency. They cannot support a measured
API speedup claim. Dollar savings are undefined for this $0 teacher.

December 2 diagnosis: the stopped original 256-input 3.8 worker and all six
503 responses are retained under data/gemini-free. Smaller-batch production uses
a fresh journal/manifest; completed outputs from different models or protocols
are never mixed. Tiny synthetic probes are cached separately and excluded from
the dataset measurements. The selected-model name is recorded in every result.

Latest restart: `data/gemini-free-100/` holds the resumed 100-example plan.
An explicit migration kept the original 660 labels, imported 150 Banking77 and
100 CLINC150 probe labels, and left 123 Bank + 205 CLINC requests. Successful
50/100-example probes had zero 503s. The 328 requests require about 5.6 hours
at local pacing, plus compilation, outages and any daily reset waits. This is
not an assertion about the project's unobserved RPD cap.
