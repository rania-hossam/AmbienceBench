#!/usr/bin/env bash
# Steps 2 and 3: the photos, the question sheet and the three pinned models.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
cd "$AMBIENCEBENCH_WORK"
# Drive sometimes refuses a file under load; rerunning gdown fetches only what is missing.
gdown --folder https://drive.google.com/drive/folders/1iLefIBbIQNZ-gNuLetWtiCdHVUFeNqHa -O photos || true
curl -L -o sheet.xlsx "https://docs.google.com/spreadsheets/d/1nDKG8cn9WR4tvIh9qbwKtRSZq7bNeWALLPSv0VQg3TU/export?format=xlsx"
hf download Qwen/Qwen3.5-9B --revision c202236235762e1c871ad0ccb60c8ee5ba337b9a
hf download google/gemma-4-12B-it --revision 43c9d014b231474fa7212dbb48a762566c2b255d
hf download OpenGVLab/InternVL3_5-8B --revision 9bb6a56ad9cc69db95e2d4eeb15a52bbcac4ef79
du -sh "$HF_HOME"
