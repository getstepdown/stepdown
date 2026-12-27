# API and CLI reference

The full API, CLI and configuration reference.

## API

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
local answers against it. The check is synchronous in `route`, and runs in the background with `aroute`. The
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

If the teacher fails during a shadow check, the local answer is still returned.
The failure is logged under the `stepdown` logger and counted in
`compiled.monitor.failed_checks`; it does not count as a disagreement. While
checks fail, drift goes unnoticed, so alert on that counter. A request
with no local answer still raises the teacher's error.

An `async def` teacher works in `Step`, `compile_step` and `load`. Pass it as the
teacher or `fallback`, then use `await compiled.aroute(text)`. A sync `route` still
returns local answers, and raises `TypeError` when the request needs the async
teacher. To support both, pass a sync `fallback` and an `async_fallback`.
With `aroute`, shadow checks run in the background. Use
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
a model is enabled, the matching scikit-learn version. Formats 2 to 5 store the
model head in JSON and numeric arrays ([what each file holds](artifact.md)). For a trusted format 1 artifact,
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

`stepdown recheck ARTIFACT --data new-answers.jsonl` tests an existing artifact against
answers from a new prompt or model, and exits with 0 only if it still holds
([guide](recheck.md)). In Python, `sd.recheck(compiled, pairs)` returns a `Recheck`.

`compile`, `why`, `eval`, `recheck` and `audit` share these options for reading logs:

| Option | Use |
|---|---|
| `--format` | `native`, `jsonl`, `csv`, `openai`, `anthropic`, `langfuse`, `langsmith` or `otel`. Detected by default. |
| `--input-field`, `--output-field` | Dotted paths of the request text and the label, such as `output.label`. |
| `--step-field`, `--step-key` | Field that names the task. `--step-key` uses it alone; `--step-field` adds it to the prompt metadata. |
| `--ignore-system-prompt`, `--exact-system-prompt` | Treat all prompts as one task, or split tasks by exact prompt text. |
| `--case-insensitive`, `--label-map FILE` | Merge or rename labels. |
| `--lenient` | Skip and count unreadable rows instead of stopping. |

`compile`, `why`, `eval` and `recheck` work on one task. If an export holds several, they list
them, and `--task` picks one. `compile` prints the artifact path on stdout
and everything else on stderr, so scripts can capture the path.

`stepdown serve build/ticket-intent` starts the optional `[serve]` sidecar at
`127.0.0.1:8080`. Send `{"input":"text"}` with `Content-Type: application/json`
to `POST /route` for a JSON `RouteResult`. The server binds to loopback, checks
the request's host and origin, and limits request bodies. To require bearer
authentication, set `STEPDOWN_SERVE_TOKEN` in the server environment and pass
the token in the client's `Authorization` header. `GET /health` needs no token and
returns the step's name, whether a local route is certified, routes and labels that
were switched off, and the number of failed checks. A fallback can be a local command or a trusted
`--fallback-entrypoint module:function`.

## Small logs

For 1,000–5,000 logged requests, `compile_step(..., small_data="max_power")`
starts threshold testing at the candidate with the highest projected power
on training folds. For mostly repeated inputs, `small_data="exact_first"`
lets training select an exact-only policy and spend the full confidence
budget on its one held-out test. Use `--small-data` for either option in
`stepdown compile`. The default planner remains available.

## Offline embedding model

Install the optional CPU runtime with
`pip install "stepdown[embed]"`. The
embedding path combines TF-IDF and BGE scores and checks how close a request
is to examples of the predicted label. It works best with English text.

`stepdown download-model`, or `sd.download_model()`, fetches the pinned encoder
once and checks its SHA-256 sums. Files go to `~/.cache/stepdown`
(`%LOCALAPPDATA%\stepdown` on Windows); set `STEPDOWN_HOME` or `--dir` to change
that. Then pass `embedding_model="bge-small"` to `Step.compile` or `compile_step`,
or `--embedding-model bge-small` on the command line. A path to a folder with
`model.onnx` and `tokenizer.json` works too, and a local folder named `bge-small`
takes precedence. Stepdown never downloads the model on its own.

To enable the same model in a runner that calls the existing API, set
`STEPDOWN_EMBEDDING_MODEL` to `bge-small` or to the folder. Reports show
`tfidf+bge` when a model is configured.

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

## Importing logs and auditing exports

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
[LangSmith run fields](https://docs.langchain.com/langsmith/run-data-format) ·
[OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)

```sh
stepdown audit export.jsonl --format auto --lenient --redact email \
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

`stepdown doctor --embedding-model bge-small --artifact build/tickets`
checks Python, extras, local encoder checksums and disk space, and verifies an
artifact manifest without loading its model. Add `--json` for automation.
`stepdown eval --fallback-cmd ...` gives a local fallback process 30 seconds
per request by default. Set `--fallback-timeout` to change that limit.

## Finite structured outputs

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
