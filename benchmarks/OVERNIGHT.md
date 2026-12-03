# Independent Mac overnight run

`overnight.sh` owns the queue without an interactive session or API calls. It runs:

1. Full-size Banking77 and CLINC150, IID, seeds 0–49, epsilon 1%/3%, embedding
   tier, Stepdown only. Conditional finite-test exceedance and descriptive CP
   intervals are reported, including seeds with no accepted requests.
2. Matched full-size Stepdown/TRACER, seeds 0–2, epsilon 1%/3% mapped to parity
   .99/.97; TRACER .90 is also reported as its default diagnostic. The documented
   default and one training-only tuning pass are separate. No other Stepdown
   budget is scheduled.
3. Banking77, CLINC150, SMS, sentiment and products; sizes
   1k/3k/10k/all, epsilon 1%/3%, three seeds. Sizes beyond available logs are
   capped and deduplicated; results show actual cleaned sample sizes. IID and
   class-shift scenarios are separate. CLINC OOS has an executable fallback guard.

Each crashed stage gets the initial attempt plus up to three retries with
`--resume`. Exhausted failures are recorded and the next stage starts. Saved
scientific failures (such as a shift guard) are retained rather than retrained
until they pass. Each job and stage records duration, return code and machine.
`STATUS.txt` is an append-only chronological status: the last CURRENT/progress
lines identify the active stage/config, and ERROR lines retain every failure.
`SUMMARY.md` is generated after each stage and at the end, entirely by Python.
The runner neither polls GitHub nor invokes any AI service.

The deployment launch is:

```sh
nohup caffeinate -i /usr/sbin/taskpolicy -b bash benchmarks/overnight.sh \
  FROZEN_REPO CORE_PYTHON COMPETITOR_PYTHON ENCODER CACHE_VALIDATION_JSON \
  STATE_DIRECTORY RESULTS_DIRECTORY > STATE_DIRECTORY/nohup.log 2>&1 < /dev/null &
```

Use absolute paths. The actual invocation and PIDs are recorded in the local
worker handoff. The frozen source includes a read-only core candidate (encoding cache)
`efdb948e23989278a58d52c8f9d0108d5a654018`, not a claim that it is merged.
Core changes beyond cache are therefore separated from earlier merged-core data.
Keep the snapshot, environments, encoder, state and private raw checkpoints for
resume. Re-run the same command after the old worker exits; a live-worker lock
prevents duplicate launch. Resuming on a different machine, thread setting,
provider environment or source revision is rejected. Do not combine studies
across machines. Raw checkpoints and source-derived caches stay untracked.

The original overnight a/b studies use two threads for OMP, OpenBLAS, MKL, ONNX
intra-op and the joblib CPU cap. Full threads were then enabled
for c: the recovery wrapper switches all five settings to 15 at that stage
boundary and keeps them constant throughout c. No c cells are pooled with a/b. `caffeinate -i` prevents idle system sleep. `taskpolicy -b` requests
Darwin background scheduling before 03:30 local time; it does not provide a hard
CPU-affinity guarantee. The installed `taskpolicy(8)` manual documents `-B` to
remove that policy. A single sleeping timer applies `taskpolicy -B -p PID` to the
worker process tree at 03:30 and exits. New tasks inherit normal policy. No thread
count changes at the transition, and scheduling/timing differences remain visible.

The candidate's encoding cache preserves exact ordered batches, including padding. Full-log source
order is fixed across seeds; the core's internal random train/calibration split
still uses each declared seed. This is a new protocol, separate from older
outer-shuffled studies. A full-size one-config probe compares uncached, cold-cache
and warm-cache answers, routes and complete calibration reports. If it fails,
the queue disables cache automatically. Compile preparation reuses those stable
batches across seeds/budgets; runtime routing remains uncached in that candidate. We do not
claim one encoding per text for runtime, nor GPU acceleration: this candidate
hard-codes CPUExecutionProvider even when CUDA is installed.

Hardware, CPU/GPU and the active ONNX provider are recorded in new aggregate
CSV/JSON/Markdown results and plot metadata. Existing historical reports retain
the provenance they actually captured; no hardware details are fabricated.
The Windows/WSL2 setup is deferred.

## TRACER recovery after the first overnight run

The stopped fit was CPU-bound in sklearn gradient boosting, not deadlocked.
Recovery uses the public FitConfig skip_candidates=("gbt",) option and
frontier_targets=(requested_target,) to omit unused diagnostics. Profiles are
explicitly called tracer-no-gbt and tracer-no-gbt-tuned; original default seed-0
checkpoints remain separate. An actual synthetic API check verifies the selected
target result with and without unused frontier targets. Fit start/end and
60-second CPU/wall heartbeats supplement the package's per-model progress. A
manifest with no certified pipeline is recorded as zero acceptance, not a crash.

Set STEPDOWN_STAGES="b c" and STEPDOWN_REUSE_STAGE_B to the original b-state
folder when recovering. Completed compatible Bank Stepdown data are retained
only after checking machine inventory, thread settings, declared settings and
exact core-source hash. New work uses a fresh state directory; a is not rerun.
A separate compiled snapshot prevents later source edits from changing resume
identities. The comparison at results/r2-vs-tracer/accepted-error.md updates from
completed checkpoints, always using matching seeds and reporting accepted-path
error beside its target and Stepdown. A no-model seed has undefined error.

CLINC's historical scenario string iid uses the official full split including
100/15080 OOS training rows versus 1000/5500 OOS test rows. It is a class-prior
shift diagnostic, not strict IID evidence. See the stage-a diagnostic report.

Scoring correction: binary unseen-class scenarios are N/A (seeds 0/1/2 all hid spam or positive). GoEmotions is excluded: multi-label not supported yet. Historical artifacts are retained outside scored results. No new long queue is authorized tonight.
