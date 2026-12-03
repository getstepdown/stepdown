# Stepdown benchmarks

This is an evaluation harness, not evidence that Stepdown has met its launch goals.
A small [local open-weights pilot](LOCAL_TEACHER.md) now provides non-label-teacher
measurements; it is development evidence only. AG News is intentionally skipped
because its dataset license is unclear; see [dataset licenses](datasets/LICENSES.md).

From the repository root, with Python 3.10+:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[bench]'
python benchmarks/run.py --smoke
python -m pytest benchmarks/checks
```

The fast smoke results are **dev only, label-as-teacher**. The separate local
LLM pilot is named and labeled as a pilot, never mixed with label-teacher runs. The runner imports the
merged `stepdown` core directly. The temporary `_compat.py` file is deleted;
missing or broken core installations fail visibly. Local open-weights inference is also supported, at no API cost;
see [setup and limits](LOCAL_TEACHER.md).

## Current budget policy: $0

LabelTeacher smoke and on-device `--teacher local` are enabled. The smoke command
stays `python benchmarks/run.py --smoke` and never loads a local LLM.
`STEPDOWN_MAX_USD` defaults to `0`. Paid provider modes are rejected before dataset
loading, plan creation, SDK construction or token counting. `--yes`, credentials
and an environment cap do not enable live clients. No paid runs are proposed.

AnthropicTeacher and the optional OpenAITeacher accept `unittest.mock.Mock`
clients only. Build and regression-test provider request shapes with
`python -m pytest benchmarks/checks`; do not execute a live provider example.
No provider credentials are needed for these tests. Anthropic's isolated adapter
retains batch journals, cache keys, typed read retries, structured-label output
validation and budget arithmetic for mocked testing. OpenAI's optional adapter
checks structured Responses output, refusals and incomplete status with mocks.
Neither creates an SDK client or sends API requests.

The paid provider workflow remains disabled until a new user instruction. Earlier
offline review envelopes are retired; no approval is requested. The default $0
cap supersedes the attached prompt's $5 default.

Honesty rules: real teachers only for headlines; at least three seeds, mean ±
standard deviation; include all baselines and failures; report cheap-path
conditional error and its finite-test UCB separately from calibration claims.
An empirical test rate above epsilon is a diagnostic, **not proof the population
bound failed**. Across-seed observed exceedance is reported with a binomial
interval; three seeds cannot establish a 5% failure probability. Abstention-only
runs have undefined cheap error and no evidence of a successful guarantee.
Count fallback and expected shadow cost in modeled savings. Cached fallback
latency is explicitly offline lookup latency, never advertised as API latency.
Raw records belong only in `results/raw/`; commit aggregates and plots only.

## Round-two checks and long runs

Smoke now uses 1,800 synthetic logs and asserts nonzero IID local coverage.
Unseen-class and CLINC OOS Stepdown coverage above 5% makes a run exit 2, after
saving all aggregate results and explicit guard failures. Baseline failures are
reported without enforcing the Stepdown guard on an uncontrolled baseline.
Use `--resume` with the same run ID, arguments, corpus and core to reuse complete
configuration checkpoints under ignored `results/raw/<run-id>/checkpoints/`.
Raw files there contain dataset text; never commit them. Final aggregate files
are individually replaced atomically, with metadata published last. Use only one
writer per run ID. Put development studies in `results/dev/`; reserve
`results/headline-eligible/` for reviewed real-teacher studies with at least three
seeds. Eligibility alone doesn't make a result a launch claim.
