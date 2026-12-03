#!/bin/bash
# Independent $0 Mac run: a -> b -> c. Invoke with nohup caffeinate -i taskpolicy -b.
# Arguments: frozen repo, core Python, competitor Python, encoder, cache-validation, state, results.
set -u
if [ "$#" -ne 7 ]; then
  echo 'Usage: overnight.sh REPO PYTHON COMPETITOR_PYTHON ENCODER VALIDATION STATE RESULTS' >&2
  exit 2
fi
repo=$1; python=$2; competitor=$3; encoder=$4; validation=$5; state=$6; results=$7
mkdir -p "$state" "$results"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 STEPDOWN_ONNX_THREADS=2
export LOKY_MAX_CPU_COUNT=2 TOKENIZERS_PARALLELISM=false STEPDOWN_MAX_USD=0
export PYTHONPATH="$repo/src:$repo"
unset OPENAI_API_KEY ANTHROPIC_API_KEY TRACER_CLOUD_KEY
status="$state/STATUS.txt"
cd "$repo" || exit 2
# This lock survives no process: mkdir is atomic, cleanup only our acquired lock.
if ! mkdir "$state/overnight.lock" 2>/dev/null; then
  owner=$(cat "$state/overnight.lock/pid" 2>/dev/null || echo 0)
  if [ "$owner" -gt 0 ] && kill -0 "$owner" 2>/dev/null; then
    echo 'Another overnight runner owns this state.' >&2; exit 2
  fi
  rm -f "$state/overnight.lock/pid"
  rmdir "$state/overnight.lock" || exit 2
  mkdir "$state/overnight.lock" || exit 2
fi
printf '%s\n' "$$" > "$state/overnight.lock/pid"
trap 'rm -f "$state/overnight.lock/pid"; rmdir "$state/overnight.lock" 2>/dev/null || true' EXIT
printf '%s CURRENT: overnight starting, fixed two-thread CPU settings\n' "$(date -u '+%FT%TZ')" >> "$status"
# One timer, no overnight polling. -B is documented to remove PRIO_DARWIN_BG.
# It updates this shell and all current descendants; future children inherit normal policy.
"$python" "$repo/benchmarks/overnight_policy.py" --parent "$$" --status-file "$status" &
policy_pid=$!
failed=0
for stage in ${STEPDOWN_STAGES:-a b c}; do
  if [ "$stage" = b ] && [ -n "${STEPDOWN_B_THREADS:-}" ]; then
    export OMP_NUM_THREADS=$STEPDOWN_B_THREADS OPENBLAS_NUM_THREADS=$STEPDOWN_B_THREADS
    export MKL_NUM_THREADS=$STEPDOWN_B_THREADS STEPDOWN_ONNX_THREADS=$STEPDOWN_B_THREADS
    export LOKY_MAX_CPU_COUNT=$STEPDOWN_B_THREADS
    printf '%s stage b: threads=%s; transition evidence=%s\n' "$(date -u '+%FT%TZ')" "$STEPDOWN_B_THREADS" "${STEPDOWN_THREAD_TRANSITION:-none}" >> "$status"
  fi
  reuse=()
  if [ "$stage" = b ] && [ -n "${STEPDOWN_REUSE_STAGE_B:-}" ]; then
    reuse=(--reuse-stage "$STEPDOWN_REUSE_STAGE_B")
  fi
  if [ "$stage" = c ]; then
    full_threads=${STEPDOWN_C_THREADS:-$("$python" -c 'import os; print(os.cpu_count())')}
    export OMP_NUM_THREADS=$full_threads OPENBLAS_NUM_THREADS=$full_threads
    export MKL_NUM_THREADS=$full_threads STEPDOWN_ONNX_THREADS=$full_threads
    export LOKY_MAX_CPU_COUNT=$full_threads
    printf '%s stage c: full threads=%s; separate constant-thread study from a/b\n' "$(date -u '+%FT%TZ')" "$full_threads" >> "$status"
  fi
  attempt=1
  while [ "$attempt" -le 4 ]; do
    printf '%s CURRENT stage %s: attempt %s/4 (--resume)\n' "$(date -u '+%FT%TZ')" "$stage" "$attempt" >> "$status"
    began=$(date +%s)
    "$python" -m benchmarks.round2_pipeline --stage "$stage" --resume ${reuse[@]+"${reuse[@]}"} \
      --embedding-model "$encoder" --encoding-cache "$state/encoding-cache" \
      --cache-validation "$validation" --competitor-python "$competitor" \
      --out-root "$results" --state "$state" --status-file "$status" \
      >> "$state/stage-$stage.log" 2>&1
    rc=$?
    elapsed=$(( $(date +%s) - began ))
    printf '%s stage %s attempt %s ended: rc=%s, seconds=%s\n' "$(date -u '+%FT%TZ')" "$stage" "$attempt" "$rc" "$elapsed" >> "$status"
    if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
      if [ "$rc" -eq 3 ]; then failed=1; fi
      break
    fi
    printf '%s ERROR stage %s attempt %s: exit %s; see stage-%s.log\n' "$(date -u '+%FT%TZ')" "$stage" "$attempt" "$rc" "$stage" >> "$status"
    attempt=$((attempt + 1))
  done
  if [ "$attempt" -gt 4 ]; then
    failed=1
    printf '%s ERROR stage %s exhausted three retries; continuing to next stage\n' "$(date -u '+%FT%TZ')" "$stage" >> "$status"
  fi
  "$python" -m benchmarks.compare_accepted_error >> "$state/comparison.log" 2>&1 || true
  "$python" -m benchmarks.overnight_summary --state "$state" --results "$results" >> "$state/summary.log" 2>&1 || true
done
"$python" -m benchmarks.overnight_summary --state "$state" --results "$results" >> "$state/summary.log" 2>&1 || failed=1
printf '%s CURRENT: overnight queue FINISHED; failures=%s. Read SUMMARY.md and stage logs.\n' "$(date -u '+%FT%TZ')" "$failed" >> "$status"
# Do not leave the policy timer behind if all stages finish before 03:30.
kill "$policy_pid" 2>/dev/null || true
exit "$failed"
