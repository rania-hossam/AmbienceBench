#!/usr/bin/env bash
# Run the full benchmark for each model in turn on one GPU:
#   1. start the model's vLLM server and wait until it is healthy
#   2. pilot: one photo (25 images x 10 questions = 250 answers), validated before going on
#   3. repeatability: every original photo asked 3 times (measures the noise floor)
#   4. full: every original and every augmented image (27,320 answers)
#   5. stop the server and free the GPU
#
#   scripts/run_benchmark.sh                  # all three models
#   scripts/run_benchmark.sh internvl         # one model
#
# Answers go to results/responses/<model>/{pilot,repeatability,full}.jsonl. Runs resume where
# they stopped. A model whose pilot fails validation is skipped; the others still run.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
LOGS="results/logs"; mkdir -p "$LOGS"
declare -A PORT=([qwen]=8001 [gemma]=8002 [internvl]=8003)
# Expected median prompt tokens per question (image + text). Gemma near 280 means its image setting was ignored.
declare -A TOKENS=([qwen]="1800 3000" [gemma]="800 1500" [internvl]="2600 4200")
PILOT_PHOTO=milk__normal

models=("$@"); [ ${#models[@]} -eq 0 ] && models=(qwen gemma internvl)
for m in "${models[@]}"; do
  echo "=== $m $(date +%T)"
  setsid scripts/serve_model.sh "$m" > "$LOGS/vllm_server_$m.log" 2>&1 &
  server=$!
  for _ in $(seq 180); do curl -sf -m 3 "http://127.0.0.1:${PORT[$m]}/health" >/dev/null && break; sleep 5; done
  if curl -sf -m 3 "http://127.0.0.1:${PORT[$m]}/health" >/dev/null; then
    python -m ambiencebench evaluate "$m" --run pilot --photos "$PILOT_PHOTO"
    if python -m ambiencebench validate "results/responses/$m/pilot.jsonl" --rows 250 --tokens ${TOKENS[$m]}; then
      python -m ambiencebench evaluate "$m" --run repeatability --subset original --repeats 3
      python -m ambiencebench evaluate "$m" --run full --subset all
      python -m ambiencebench validate "results/responses/$m/full.jsonl"
    else
      echo "PILOT FAILED for $m, skipping"
    fi
  else
    echo "SERVER FAILED for $m"; tail -30 "$LOGS/vllm_server_$m.log"
  fi
  kill -TERM -- "-$(ps -o pgid= -p "$server" | tr -d ' ')" 2>/dev/null   # stop the server's whole process group
  wait "$server" 2>/dev/null
done
echo "all done"
