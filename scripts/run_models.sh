#!/usr/bin/env bash
# Steps 6 to 9 for each model in turn, on one card: start the server, run the pilot and check it,
# then the noise run and the full run, then stop the server and free the card.
#   scripts/run_models.sh               # all three
#   scripts/run_models.sh intern        # just one
# A model whose pilot fails its check is skipped; the others still run. Runs resume where they stopped.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
RUNS="$AMBIENCEBENCH_WORK/runs"; LOGS="$AMBIENCEBENCH_WORK/logs"; mkdir -p "$RUNS" "$LOGS"
declare -A PORT=([qwen]=8001 [gemma]=8002 [intern]=8003)
# Expected median prompt tokens per question (image + text). Gemma near 280 means its image setting was ignored.
declare -A TOKENS=([qwen]="1800 3000" [gemma]="800 1500" [intern]="2600 4200")
PILOT_PHOTO=milk__normal   # 25 images x 10 questions = 250 answers

models=("$@"); [ ${#models[@]} -eq 0 ] && models=(qwen gemma intern)
for m in "${models[@]}"; do
  echo "=== $m $(date +%T)"
  setsid scripts/serve.sh "$m" > "$LOGS/$m.log" 2>&1 &
  server=$!
  for _ in $(seq 180); do curl -sf -m 3 "http://127.0.0.1:${PORT[$m]}/health" >/dev/null && break; sleep 5; done
  if curl -sf -m 3 "http://127.0.0.1:${PORT[$m]}/health" >/dev/null; then
    python -m ambiencebench.ask "$m" "$RUNS/pilot_$m.jsonl" --keys "$PILOT_PHOTO"
    if python -m ambiencebench.check "$RUNS/pilot_$m.jsonl" --rows 250 --tokens ${TOKENS[$m]}; then
      python -m ambiencebench.ask "$m" "$RUNS/noise_$m.jsonl" --originals --repeats 3
      python -m ambiencebench.ask "$m" "$RUNS/full_$m.jsonl"
      python -m ambiencebench.check "$RUNS/full_$m.jsonl"
    else
      echo "PILOT FAILED for $m, skipping"
    fi
  else
    echo "SERVER FAILED for $m"; tail -30 "$LOGS/$m.log"
  fi
  kill -TERM -- "-$(ps -o pgid= -p "$server" | tr -d ' ')" 2>/dev/null
  wait "$server" 2>/dev/null
done
echo "all done"
