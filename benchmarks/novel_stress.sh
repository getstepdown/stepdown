#!/bin/bash
# Launch with nohup caffeinate -i; event-driven wait, then resumable $0 replay.
set -u
if [ "$#" -ne 7 ]; then
  echo 'Usage: novel_stress.sh SOURCE PYTHON ROOT QUEUE_PID ENCODER CACHE STATE' >&2
  exit 2
fi
source=$1; python=$2; root=$3; queue_pid=$4; encoder=$5; cache=$6; state=$7
mkdir -p "$state"
export PYTHONPATH="$source/src:$source" STEPDOWN_MAX_USD=0 HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=15 OPENBLAS_NUM_THREADS=15 MKL_NUM_THREADS=15
export STEPDOWN_ONNX_THREADS=15 LOKY_MAX_CPU_COUNT=15 TOKENIZERS_PARALLELISM=false
export STEPDOWN_NOVEL_STATUS="$state/STATUS.txt"
unset OPENAI_API_KEY ANTHROPIC_API_KEY TRACER_CLOUD_KEY
cd "$source" || exit 2
for attempt in 1 2 3 4; do
  printf '%s CURRENT: novel stress attempt %s/4; wait for existing queue, then replay missing subsets\n' "$(date -u '+%FT%TZ')" "$attempt" >> "$STEPDOWN_NOVEL_STATUS"
  "$python" -m benchmarks.novel_stress --root "$root" --follow-pid "$queue_pid" \
    --backfill --resume --encoder "$encoder" --cache "$cache" >> "$state/progress.log" 2>&1
  rc=$?
  if [ "$rc" -eq 0 ]; then exit 0; fi
  printf '%s ERROR: novel stress attempt %s rc=%s; see progress.log; retry with --resume\n' "$(date -u '+%FT%TZ')" "$attempt" "$rc" >> "$STEPDOWN_NOVEL_STATUS"
done
printf '%s FAILED: novel stress exhausted three retries; saved checkpoints remain resumable\n' "$(date -u '+%FT%TZ')" >> "$STEPDOWN_NOVEL_STATUS"
exit 1
