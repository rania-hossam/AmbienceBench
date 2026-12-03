#!/usr/bin/env bash
# Start one model as an OpenAI-compatible vLLM server on 127.0.0.1 (ports in ambiencebench/config.py).
#   scripts/serve_model.sh qwen | gemma | internvl
# Every model is pinned to an exact Hugging Face revision, sees one image per prompt and uses seed 0.
# InternVL: the plan's --mm-processor-kwargs '{"max_dynamic_patch": 12}' crashes vLLM 0.34
# (it is passed to the video processor). The pinned model's config already sets 12, so it is left out.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
common=(--host 127.0.0.1 --seed 0 --max-model-len 8192 --limit-mm-per-prompt '{"image": 1}')
case "${1:?usage: serve_model.sh qwen|gemma|internvl}" in
  qwen)     exec vllm serve Qwen/Qwen3.5-9B --revision c202236235762e1c871ad0ccb60c8ee5ba337b9a --port 8001 "${common[@]}" ;;
  gemma)    exec vllm serve google/gemma-4-12B-it --revision 43c9d014b231474fa7212dbb48a762566c2b255d --port 8002 "${common[@]}" \
              --mm-processor-kwargs '{"max_soft_tokens": 1120}' ;;
  internvl) exec vllm serve OpenGVLab/InternVL3_5-8B --revision 9bb6a56ad9cc69db95e2d4eeb15a52bbcac4ef79 --port 8003 "${common[@]}" \
              --trust-remote-code ;;
  *) echo "unknown model: $1 (use qwen, gemma or internvl)" >&2; exit 2 ;;
esac
