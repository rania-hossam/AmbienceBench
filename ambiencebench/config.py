"""Paths and run-wide constants.

Everything the pipeline writes goes under one working directory, set with the
AMBIENCEBENCH_WORK environment variable (default: ./work). Photos, lighting
versions and model weights need about 100 GB, so point it at a big disk.
"""

from __future__ import annotations

import os
from pathlib import Path

WORK = Path(os.environ.get("AMBIENCEBENCH_WORK", "work")).resolve()
REPO = Path(__file__).resolve().parent.parent

SHEET = WORK / "sheet.xlsx"          # products, photos and questions tabs
PHOTOS = WORK / "photos"             # Drive photos folder, one folder per product
PREP = WORK / "prep"                 # step 4 output: <product>__<photo>.png
PREP_INDEX = WORK / "prep.json"      # one record per prepared photo
VERSIONS = WORK / "versions"         # step 5 output: <photo key>__<lighting>.png
MANIFEST = WORK / "manifest.json"    # one record per image (original or version)
RUNS = WORK / "runs"                 # model answers: <stage>_<model>.jsonl
RESULTS = WORK / "results"           # step 10 tables (CSV)
SITE = REPO / "site"                 # the presentation website

KEY_POSITIONS = REPO / "data" / "key_positions.csv"

# Google Drive and Sheets sources used by the team.
PHOTOS_FOLDER = "https://drive.google.com/drive/folders/1iLefIBbIQNZ-gNuLetWtiCdHVUFeNqHa"
SHEET_XLSX = "https://docs.google.com/spreadsheets/d/1nDKG8cn9WR4tvIh9qbwKtRSZq7bNeWALLPSv0VQg3TU/export?format=xlsx"

# The three models, pinned to exact Hugging Face revisions.
# name: (repo id, revision, port, takes chat_template_kwargs to turn thinking off)
MODELS = {
    "qwen": ("Qwen/Qwen3.5-9B", "c202236235762e1c871ad0ccb60c8ee5ba337b9a", 8001, True),
    "gemma": ("google/gemma-4-12B-it", "43c9d014b231474fa7212dbb48a762566c2b255d", 8002, True),
    "intern": ("OpenGVLab/InternVL3_5-8B", "9bb6a56ad9cc69db95e2d4eeb15a52bbcac4ef79", 8003, False),
}

LONG_SIDE = 1792      # step 4: long side in pixels; the short side is rounded to a multiple of 32
GAMMA = 2.2           # pixel value ** 2.2 approximates linear light
SEED = 0
MAX_NEW_TOKENS = 128
