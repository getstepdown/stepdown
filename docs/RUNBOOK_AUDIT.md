# Run an offline prospect audit

Install once, download the encoder once, then run one `stepdown audit FILE`
command per export. The audit reads existing input/label pairs and estimates
local coverage and savings. Installation and encoder provisioning use public
downloads. Auditing runs on the local CPU and costs $0 in provider calls.

## Install on a clean machine

Use a terminal with Python 3.11 or newer, Git and curl. The package supports
Python 3.10 and newer. These commands use a POSIX shell on macOS or Linux.

On Ubuntu 24.04, install the prerequisites first.

```sh
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip git curl ca-certificates
```

On macOS, install Python 3.11 or newer using a
[python.org macOS installer](https://www.python.org/downloads/macos/) and run
the installer's `Install Certificates.command`. Run `xcode-select --install` to
install Apple's command-line tools, which supply Git. macOS supplies curl.
Finish these installers before continuing.

```sh
python3 --version
git --version
curl --version
git clone https://github.com/getstepdown/stepdown.git
cd stepdown
python3 -m venv .venv
. .venv/bin/activate
python -m pip install '.[embed]'
stepdown audit --help
```

Install from this checkout to get the audit CLI. The `embed` extra
installs ONNX Runtime and tokenizers. Allow at least 2 GiB of free disk for the
environment, encoder, reports and a single task's two compiled artifacts.
More tasks and retained runs require additional space. Record the checkout
with `git rev-parse HEAD` and installed dependencies with `python -m pip freeze`
when reproducing an audit later.

## Download and verify the encoder

Run from the repository root with the virtual environment active. The two
files total about 128 MiB. The revision and SHA-256 values are pinned.

```sh
encoder_dir="$PWD/data/embeddings/bge-small-en-v1.5"
encoder_revision=5c38ec7c405ec4b44b94cc5a9bb96e735b38267a
encoder_url="https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/$encoder_revision"
mkdir -p "$encoder_dir"
curl --fail --location --retry 3 "$encoder_url/onnx/model.onnx" -o "$encoder_dir/model.onnx"
curl --fail --location --retry 3 "$encoder_url/tokenizer.json" -o "$encoder_dir/tokenizer.json"
export STEPDOWN_EMBEDDING_MODEL="$encoder_dir"
python - <<'PY'
import hashlib
import os
from pathlib import Path

expected = {
    "model.onnx": "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
}
root = Path(os.environ["STEPDOWN_EMBEDDING_MODEL"])
for name, digest in expected.items():
    actual = hashlib.sha256((root / name).read_bytes()).hexdigest()
    if actual != digest:
        raise SystemExit(f"Checksum mismatch for {name}. Download the pinned file again.")
    print(f"Verified {name}")
PY
stepdown doctor --embedding-model "$STEPDOWN_EMBEDDING_MODEL"
```

Both encoder files and the `embed` check should say `[ok]`. Checks for optional
extras may say `[optional]`. A checksum warning needs investigation before
auditing. The encoder is BAAI/bge-small-en-v1.5, an English embedding model.

Before the first audit and in each new terminal, return to the checkout and
apply these settings.

```sh
. .venv/bin/activate
export STEPDOWN_EMBEDDING_MODEL="$PWD/data/embeddings/bge-small-en-v1.5"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
```

The native BLAS limits make runtime more predictable. ONNX uses two CPU threads
by default. Audits load the provisioned files locally.

## Audit a prospect's export in one command

Use a stable local copy of the export containing request text and a finite
classification label for each completed request. JSONL contains one record per
line. A `.json` file can contain an array or an object with a `data`,
`observations` or `runs` array. Langfuse CSV exports can also contain JSON-encoded
`input` and `output` columns.

The commands below use an illustrative historical teacher cost of $0.004 per
request and 1,000,000 monthly calls. Replace both numbers with the prospect's
measured cost and volume. These flags supply arithmetic inputs to the savings
estimate. The default shadow rate is 2% and local cost is $0 per request. Supply
`--local-cost-per-call` when accounting for local compute costs.

OpenAI chat request/response logs contain `messages` or `request.messages` and
`response.choices[0].message.content`. The last user message supplies the input.

```sh
stepdown audit /path/to/prospect-openai.jsonl --format openai \
  --teacher-cost-per-call 0.004 --monthly-calls 1000000 \
  --encoding-cache .stepdown/cache/prospect-openai \
  --out audits/prospect-openai-run1
```

Anthropic logs contain paired `request.messages`, optional `request.system`,
and `response.content` text blocks with `response.stop_reason`.

```sh
stepdown audit /path/to/prospect-anthropic.jsonl --format anthropic \
  --teacher-cost-per-call 0.004 --monthly-calls 1000000 \
  --encoding-cache .stepdown/cache/prospect-anthropic \
  --out audits/prospect-anthropic-run1
```

Langfuse generation observations contain `input` and `output`, with task/prompt
metadata such as `name`, `promptName` and `promptVersion`. `input` can be message
objects or a string. A flat string output is treated as the label.

```sh
stepdown audit /path/to/prospect-langfuse.jsonl --format langfuse \
  --teacher-cost-per-call 0.004 --monthly-calls 1000000 \
  --encoding-cache .stepdown/cache/prospect-langfuse \
  --out audits/prospect-langfuse-run1
```

The CLI requires `--teacher-cost-per-call`, `--monthly-calls` and `--out`.
`--format auto` is the default when the format flag is omitted. Provider billing
exports need the corresponding request text and responses to support this audit.
The examples above describe the supported record shapes.

By default each task runs at error targets 1% and 3%, with three seeds at each
of 25%, 50% and 100% of its rows. Use `--target-error 0.03` for a single budget.
The CLI prints imported group counts and warnings immediately, then prints the
report path after completion. The output directory must be absent or empty.
Choose `run2` for a repeat. The embedding cache can be reused.

### Adapt the import to the export

- Strict import stops on the first malformed, refused, truncated or tool-use
  row. Add `--lenient` to count and skip rejected rows. Check every dropped-row
  reason and the resulting traffic mix in the report.
- Labels wrapped as `{"label":"refund"}` are unwrapped automatically.
  Add `--case-insensitive` when uppercase and lowercase labels mean the same
  class. Supply `--label-map /path/to/labels.json` for an explicit JSON map such
  as `{"REFUND":"refund","return":"refund"}`.
- For nested Langfuse fields, use dotted paths such as
  `--input-field input.text --output-field output.label`. Paths support list
  indices. OpenAI and Anthropic adapters use their message fields directly.
- Task grouping uses normalized system-prompt templates and available task
  metadata. Dates, UUIDs, emails and recognized request identifiers are masked
  before hashing. Review warnings about multiple raw prompts in a group.
- Use `--step-key metadata.task_id` for a trusted task ID field. It defines the
  whole group identity. Use `--ignore-system-prompt` when prompt variation is
  irrelevant to the task. Other task metadata still participates in grouping.
  `--exact-system-prompt` keeps exact prompt texts separate.
- More than one group per ten source rows triggers a warning. Small groups
  can each lack enough requests to certify coverage. Check grouping before
  interpreting an all-zero audit.
- `--redact email --redact phone --redact card --redact iban` applies pattern
  redaction to input text before training. This changes the audited input
  representation. Labels and examples are hidden in reports by default.
  `--show-labels` shows redacted label names, and `--show-examples` additionally
  includes three redacted examples and teacher names per group. Pattern
  redaction covers the supported identifier patterns.

Keep exports, compiled artifacts and embedding caches private. Artifacts contain
training-derived data, and the optional cache contains embeddings of the logs.

## Read the results

Open `audits/prospect-openai-run1/report.md` for the readable report.
`report.json` contains the complete machine-readable results. The same layout
applies to the other commands.

| Report part | Meaning |
| --- | --- |
| Privacy and import diagnostics | Source filename, applied redactors, source rows read, dropped rows by reason, group count, group sizes and warnings. Compare these with the intended export and task boundaries. |
| Task profile | Usable rows, distinct normalized inputs, labels and dates when parsable timestamps exist. Repeat rate is the fraction beyond the first occurrence of each normalized input. |
| Teacher self-inconsistency | Minority-label requests for repeated normalized inputs, divided by all usable requests. JSON also gives the rate among repeated-input requests. It measures teacher variability in these logs. |
| Label distribution and long tail | Up to 30 labels with counts and distinct raw output variants. Remaining labels and rows appear in the long tail. One-label warnings suggest checking the output field. |
| Teacher distribution | Counts by available model metadata. Names use anonymous IDs by default. JSON records rows whose teacher metadata is unknown. A mixture of models certifies disagreement against that observed mixture. |
| Error budget | Maximum target disagreement among locally accepted requests, compared with normalized logged labels. Each compiled policy uses independent request certification at 95% confidence, under the matching-distribution and independent-request assumptions. |
| Coverage low / mid / high | Minimum, median and maximum certification-split coverage across three seeds at full data size. Fallback receives the remaining requests. These three-seed ranges describe observed variation. |
| Monthly savings | Savings at each corresponding coverage point using the supplied prices, volume and shadow rate. Negative values indicate that the supplied local costs exceed avoided teacher costs. |
| Seed-zero certificate and tier coverage | The saved policy and its code/model/fallback tier contributions use seed 0. Its coverage can differ from the three-seed median. Tier diagnostics, upper bounds and warnings are in JSON and the artifact's `REPORT.md`. |
| Logged-row curve | Measured low/median/high coverage at 25%, 50% and 100% of each group's rows, using three seeds. The sufficiency statement gives the interval where coverage first appeared or flags inconsistent results. |
| No certified coverage | All three full-data seeds can route entirely to fallback. If every measured size has zero coverage, the report gives optimistic logged-row floors based on zero disagreements and complete acceptance. Partial acceptance and errors require more data. |
| Provenance in JSON | `schema_version` is 2. `stepdown_version`, UTC creation time, source-code SHA-256, input-file SHA-256 and encoder hashes identify the inputs and implementation. |

Code coverage includes certified exact matches and learned rules. Model coverage
comes from the certified local classifier, including the embedding tier when
selected. JSON's `cheap` tier combines code and model. `disagreement` is the
observed error fraction among accepted requests, while `upper_bound` is the
conservative certificate. A `null` bound accompanies an uncertified route.

The savings calculation is

```text
monthly calls × coverage ×
(teacher cost per call × (1 − shadow rate) − local cost per call)
```

It assumes the prospect's monthly traffic mix matches the audited group. The
monthly volume is applied to each group individually. For a multi-task export,
use the actual per-task volumes to calculate combined savings, or audit separate
task exports with their own `--monthly-calls`. Summing all groups' displayed
savings with a shared total volume overstates the opportunity.

Compare the certificate against the labels the prospect trusts. Measuring
agreement with exported labels inherits their quality. Changes in production
traffic require monitoring and fresh calibration.

Seed-zero artifacts appear under `compiled-eps-0.01/` and `compiled-eps-0.03/`,
inside task subdirectories when there are multiple groups. A group below the
200-row compile minimum can have a report with no saved artifact. Inspect an
artifact using its relative path from `steps[].budgets[].artifact` in JSON.

```sh
stepdown report audits/prospect-openai-run1/compiled-eps-0.03
stepdown doctor --artifact audits/prospect-openai-run1/compiled-eps-0.03
```

## Expected runtime

The default audit performs up to 18 compilations per task group. Encoder vectors
and training plans are reused during the audit. Runtime depends on input lengths,
label count, CPU, group sizes and cache hits. The final report is written after
the run completes. A quiet terminal during compilation is expected.

Measured on 2026-11-24 with macOS 26.7 arm64, Python 3.11.17,
scikit-learn 1.9.1 and ONNX Runtime 1.32.0. A fresh virtual environment was
installed from main commit `3211121`. Encoder files were downloaded into a
fresh directory and verified. Audit runs shared an initially empty encoding
cache and used the BLAS settings above.

| Synthetic export | Source rows | Usable rows | Groups | Audit wall time |
| --- | ---: | ---: | ---: | ---: |
| OpenAI | 13 | 11 | 2 | 3.27 s |
| Anthropic | 13 | 10 | 2 | 1.54 s |
| Langfuse | 13 | 11 | 2 | 1.51 s |
| OpenAI expanded | 1,801 | 1,799 | 2 | 8.04 s |
| Anthropic expanded | 1,801 | 1,798 | 2 | 3.56 s |
| Langfuse expanded | 1,801 | 1,799 | 2 | 2.02 s |

Expanded fixtures put the label word directly in each request. Their main
group certified 100% code coverage at 3% and zero coverage at 1%, across all
three seeds. The one-row second task certified zero coverage. These timings
exercise import, encoding, compilation and report writing on simple synthetic
traffic. Reserve additional time for prospect files with more varied text
and embedding-model training.

For a new 1,000–5,000-row prospect export, reserve 5–20 minutes for the first
embedding audit until a same-machine measurement is available. This is an
operational allowance. Multiple groups and long inputs can take longer.

## Reproduce the fixture check

Copy the checked-in synthetic fixtures to a temporary directory and generate
the expanded logs there, keeping reports and caches outside the checkout.

```sh
fixture_dir="$(mktemp -d)"
mkdir -p "$fixture_dir/examples"
cp -R examples/fixtures "$fixture_dir/examples/fixtures"
python "$fixture_dir/examples/fixtures/generate.py" \
  --count 1800 --out "$fixture_dir/expanded"
for export_format in openai anthropic langfuse; do
  stepdown audit "$fixture_dir/expanded/$export_format.jsonl" \
    --format "$export_format" --lenient --case-insensitive \
    --teacher-cost-per-call 0.004 --monthly-calls 1000000 \
    --encoding-cache "$fixture_dir/cache" \
    --out "$fixture_dir/audit-$export_format"
done
```

Use the original `"$fixture_dir/examples/fixtures/$export_format.jsonl"` paths
for the 13-row import checks. They deliberately include malformed records,
mixed prompt groups, uppercase/JSON labels, a duplicate, and an Anthropic tool
block. They should finish successfully with `--lenient` and report zero coverage
because each group is below the compile minimum. Expanded files contain 1,801
source rows each. Review dropped counts, grouping, label normalization, both
error budgets and saved-artifact diagnostics in the resulting reports.

All six original 13-row fixtures passed through the installed audit CLI.
LangSmith used `--format langsmith --output-field outputs.output`; OTel used
`--format otel`, and native used `--format native`. These checks cover the
fixture schemas. The expanded OpenAI, Anthropic and Langfuse commands also
passed. Validation checked row accounting, three-seed curves, both budgets,
report schema and provenance hashes, saved-artifact inspection, and artifact
diagnostics. Strict import rejected the intentional OpenAI refusal, and a
repeat run rejected the occupied output directory. Total provider spend was $0.

## Teacher consistency

The audit leads with disagreement on near-duplicate inputs. These are
distinct normalized inputs with word unigram/bigram TF-IDF cosine similarity
of at least 0.90. Similar wording can sometimes call for different labels.
The report also shows disagreement on exact text and normalized repeats.
Pair counts retain request frequency. N/A means the export has no comparable
pairs of that kind.

The exact-repeat coverage ceiling uses the best observed label for each
normalized input and allows fractional routing at the error budget boundary.
The report shows how many rows had a normalized repeat and requires at least
10% of rows to have repeats before displaying the estimate. This is an
optimistic limit from exact conflicts in the export. The audit's separate
certification results measure achievable coverage on the log. Both run
locally using existing answers.
