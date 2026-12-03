#!/bin/bash
# Same argument layout as overnight.sh; validates current-main cache first.
set -u
repo=$1; python=$2; competitor=$3; encoder=$4; validation=$5; state=$6; results=$7
mkdir -p "$state"
export PYTHONPATH="$repo/src:$repo" STEPDOWN_MAX_USD=0 HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=15 OPENBLAS_NUM_THREADS=15 MKL_NUM_THREADS=15
export STEPDOWN_ONNX_THREADS=15 LOKY_MAX_CPU_COUNT=15 TOKENIZERS_PARALLELISM=false
unset OPENAI_API_KEY ANTHROPIC_API_KEY TRACER_CLOUD_KEY
cd "$repo" || exit 2
for attempt in 1 2 3 4; do
  if [ -f "$state/cache-validation.json" ]; then break; fi
  printf '%s CURRENT: current-main cache equivalence attempt %s/4\n' "$(date -u '+%FT%TZ')" "$attempt" >> "$state/STATUS.txt"
  "$python" -m benchmarks.main_refresh_preflight --encoder "$encoder" --cache "$state/encoding-cache" --state "$state" >> "$state/cache-preflight.log" 2>&1
  rc=$?
  if [ "$rc" -eq 0 ]; then break; fi
  printf '%s ERROR cache preflight rc=%s; --resume on retry\n' "$(date -u '+%FT%TZ')" "$rc" >> "$state/STATUS.txt"
done
if [ ! -f "$state/cache-validation.json" ]; then
  printf '%s WARNING: cache preflight failed; continuing uncached\n' "$(date -u '+%FT%TZ')" >> "$state/STATUS.txt"
  printf '{"encoding_cache_enabled":false,"reason":"preflight infrastructure failed"}\n' > "$state/cache-validation.json"
fi
exec /bin/bash "$repo/benchmarks/overnight.sh" "$repo" "$python" "$competitor" "$encoder" "$state/cache-validation.json" "$state" "$results"
