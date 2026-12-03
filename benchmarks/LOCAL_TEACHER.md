# Local open-weights teacher — API spend $0

`--teacher local` runs the model in this Python process using MLX on Apple Silicon.
It does not call a hosted model or an OpenAI-compatible endpoint. Cloud Anthropic
and OpenAI options stay mock-only, and `STEPDOWN_MAX_USD` still defaults to `0`.

The pinned teacher is
[`mlx-community/Qwen3-1.7B-4bit`](https://huggingface.co/mlx-community/Qwen3-1.7B-4bit),
revision `3b1b1768f8f8cf8351c712464f906e86c2b8269e`. The card identifies the
[Qwen3-1.7B base model](https://huggingface.co/Qwen/Qwen3-1.7B) and Apache-2.0
license. See the [upstream license](https://huggingface.co/Qwen/Qwen3-1.7B/blob/main/LICENSE).
Model weights plus tokenizer files total approximately 1 GB. They are downloaded
into ignored `data/local_models/`, never committed. `teachers/local_model.json`
pins every URL, size and SHA-256; preparation and loading verify those bytes.
No Python files from a model repository are downloaded or executed, and remote
custom code is disabled. The runtime itself is optional and imported lazily.

```sh
# Tested: Python 3.11, Apple Silicon, macOS 26.7:
python -m pip install -e '.[bench]'
python -m pip install mlx-lm==0.32.2
# Explicit free public-file download; no inference or credentials:
python benchmarks/prepare_local_model.py
# Subsequent inference loads only these verified local files:
python benchmarks/run.py --teacher local --dataset banking77 \
  --teacher-model mlx-community/Qwen3-1.7B-4bit \
  --sizes 200 --epsilons 0.03 --seeds 0,1,2 \
  --train-limit 300 --test-limit 60 \
  --run-id my-local-pilot --out results/my-local-pilot
```

Use a new output directory for each run. Existing local teacher labels are reused
from `data/teacher_cache/local/`. No provider credentials are needed. Inference
sets Hugging Face/Transformers offline mode and loads the local directory, with
telemetry disabled. The separate preparation command needs internet only to
fetch pinned public files. No input text is sent to a remote service.

A `local-teacher` optional-extra request, including the exact platform marker and
version, is planned for the core package. Until it lands, the separate
`pip install mlx-lm==0.32.2` command is required. Ordinary `[bench]` smoke/tests
remain usable without MLX, Metal, model files or model downloads.

## What is measured

The model receives text and the public label vocabulary, **not** ground-truth
pairs. Qwen's chat template disables thinking. Greedy generation is constrained
token by token to a trie of valid labels followed by EOS. This is a particular
constrained classifier configuration, not a general benchmark of Qwen's unconstrained
chat quality. Decode errors stop the run; there is no ground-truth substitution.
This greedy configuration differs from the model card's sampling recommendation.

Every CSV row and Markdown report names the repository and immutable revision.
Metadata also records model file hashes, prompt hash, decoding settings, runtime
versions, core source hash, pilot split counts, certification unit and API cost.
An installed runtime upgrade requires a fresh cache directory if results must be
isolated from earlier dependencies; the cache identity pins mlx-lm, weights,
prompt/schema, input hash and independent repetition slot.

Only the union of requested logged samples plus test inputs is labeled. A hard
`--max-local-labels` limit defaults to 1,000, including independent repeated calls
on 2% of labeled texts. Larger workloads fail before runtime loading instead of
silently shrinking the sample. `--train-limit` and `--test-limit` select seeded
pilot subsets after dataset loading/shuffling; metadata makes those limits visible.
Prompts exceeding `--max-input-tokens` (default 4,096) stop, without truncation.

Repeated labels use separate cache slots and actual new local generation. Across
reruns those repeat slots are reused. Greedy self-consistency is a check of this
configuration's reproducibility, not a measure of stochastic teacher diversity.
Cache writes are serialized by a local lock; after a crash, confirm no process
is running before removing the stale `.local-labeling.lock` file.

API dollar cost is zero. Hardware, electricity and operator time are excluded.
`--cost-teacher` defaults to zero for local inference, so dollar-savings fractions
are **undefined**, not 100%. Reports show avoided local teacher calls, including
expected shadow calls, instead. If a hypothetical per-call cost is supplied,
it must not be described as a measured API price. Frozen-cache fallback timings
are still lookup latency. Actual generation timing is exported separately as
aggregate statistics; it is not an online end-to-end routing measurement.

## First local-LLM pilot

The [Banking77 pilot](../results/local-qwen-banking77-pilot/summary.md) uses the
actual pinned model on this laptop, not dataset labels. The reservoir contains
300 random official training examples; each configuration logs 200; evaluation
uses 60 seeded official test examples and three compile seeds. This is a small
pilot on core `97fe6df`, before a pending core fix. It is not launch evidence.

The teacher gets **21/60 correct (35% accuracy)** on that held-out subset.
Stepdown has **0% cheap coverage** at epsilon 3%; its cheap disagreement is
undefined. The teacher is weak on this task, and no useful replacement or
monetary saving is demonstrated. All baselines and stress cases are retained.
Rerun from the cached teacher outputs after the core fix lands before attributing
these results to the newer implementation. No README headline claim is changed.

## Round-two 8B teacher: quality before volume

The alternate [Qwen3-8B-4bit manifest](teachers/qwen8b_model.json) pins revision
`545dc4251c05440727734bcd94334791f6ab0192`, Apache-2.0, approximately 4.62 GB.
The [original Qwen3-8B license](https://huggingface.co/Qwen/Qwen3-8B/blob/main/LICENSE)
permits use under Apache-2.0 notice and patent terms; no Llama use license is
involved. The same verified local-only constrained decoder is used.

```sh
python benchmarks/prepare_local_model.py --manifest benchmarks/teachers/qwen8b_model.json
python -m benchmarks.teacher_quality --dataset banking77 \
  --out results/dev/r2-local-teacher/banking77-quality.json
# Only after accuracy >=80% on 1,000 held-out rows:
python benchmarks/run.py --teacher local --dataset banking77 \
  --local-model-manifest benchmarks/teachers/qwen8b_model.json \
  --teacher-model mlx-community/Qwen3-8B-4bit \
  --teacher-quality-report results/dev/r2-local-teacher/banking77-quality.json \
  --max-local-labels 20000 --sizes all --epsilons 0.01,0.03 --seeds 0,1,2 \
  --run-id r2-qwen8b-banking77 --out results/dev/r2-local-teacher/banking77
```

Run the quality gate separately for CLINC150 before a full run there. The sample
and settings are declared before measurement; a failed score is reported and
stops that dataset's full labeling. No test-driven prompt search is performed.
The report binds dataset, exact model/revision and prompt identity; large runs
refuse stale, undersized or mismatched reports. Greedy 2% repeat pairs test
reproducibility, not stochastic model noise. Progress includes throughput/ETA;
outputs are cached and resumed without re-labeling completed requests. The cache
lock must be removed manually only after confirming an interrupted process exited.

### Measured 8B gate result

The [1,000-example Banking77 gate](../results/dev/r2-local-teacher/summary.md)
returns **602/1,000 correct (60.2%)** with the pinned 8B model, below the
predeclared 80% threshold. Twenty greedy repeat pairs agree completely; that is
not evidence of stochastic teacher stability. **Full labeling was stopped.**
This is a teacher-quality result, not a Stepdown coverage measurement, and does
not prove that every local model/decoding configuration would fail on this laptop.
