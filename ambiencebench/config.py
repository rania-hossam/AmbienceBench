"""Paths, models and run-wide constants.

Inputs that ship with the repository live in ``data/``; everything the benchmark
produces that is small enough for git lives in ``results/``. Large intermediate
files (preprocessed photos, the 2,732 augmented images, model weights) go to a
working directory set with the ``AMBIENCEBENCH_WORK`` environment variable
(default: ``./work``); they need about 100 GB.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORK = Path(os.environ.get("AMBIENCEBENCH_WORK", REPO / "work")).resolve()

# ---------------------------------------------------------------- inputs (in the repository)
DATA = REPO / "data"
QUESTION_SHEET = DATA / "question_sheet.xlsx"      # tabs: products, photos, questions
PHOTOS = DATA / "photos"                           # original photos: photos/<product>/<file>
KEY_POSITIONS = DATA / "key_positions.csv"         # where each photo's key detail is
HARDEST_LIGHTING = DATA / "hardest_lighting.csv"   # predicted hardest strong lighting per product

# ---------------------------------------------------------------- intermediate files (working directory)
PREPROCESSED = WORK / "preprocessed"               # <photo key>.png, upright sRGB, long side 1792 px
PREPROCESSED_INDEX = WORK / "preprocessed.json"    # one record per preprocessed photo
AUGMENTED = WORK / "augmented"                     # <photo key>__<lighting>.png
MANIFEST = WORK / "manifest.json"                  # every image to evaluate: originals + augmented

# ---------------------------------------------------------------- outputs (in the repository)
RESULTS = REPO / "results"
RESPONSES = RESULTS / "responses"                  # <model>/<run>.jsonl, one model answer per line
TABLES = RESULTS / "tables"                        # metric tables (CSV)
PER_PHOTO = RESULTS / "per_photo"                  # <product>/<photo>.csv, models side by side
FIGURES = RESULTS / "figures"                      # README charts (SVG)
WEBSITE = REPO / "website"                         # the presentation; data under website/assets

# Sources the team used. Only needed to refresh data/ from Google Drive.
PHOTOS_FOLDER_URL = "https://drive.google.com/drive/folders/1iLefIBbIQNZ-gNuLetWtiCdHVUFeNqHa"
QUESTION_SHEET_URL = "https://docs.google.com/spreadsheets/d/1nDKG8cn9WR4tvIh9qbwKtRSZq7bNeWALLPSv0VQg3TU/export?format=xlsx"

# ---------------------------------------------------------------- models
# key: (Hugging Face id, pinned revision, local server port, accepts chat_template_kwargs to turn thinking off)
MODELS = {
    "qwen": ("Qwen/Qwen3.5-9B", "c202236235762e1c871ad0ccb60c8ee5ba337b9a", 8001, True),
    "gemma": ("google/gemma-4-12B-it", "43c9d014b231474fa7212dbb48a762566c2b255d", 8002, True),
    "internvl": ("OpenGVLab/InternVL3_5-8B", "9bb6a56ad9cc69db95e2d4eeb15a52bbcac4ef79", 8003, False),
}
MODEL_NAMES = {"qwen": "Qwen3.5-9B", "gemma": "Gemma 4 12B", "internvl": "InternVL3.5-8B"}

# ---------------------------------------------------------------- constants
LONG_SIDE = 1792      # preprocessing: long side in pixels; the short side is rounded to a multiple of 32
GAMMA = 2.2           # pixel value ** 2.2 approximates linear light
SEED = 0              # generation seed and bootstrap seed
MAX_NEW_TOKENS = 128  # longest answer a model may give
BOOTSTRAP_DRAWS = 4000


def response_file(model: str, run: str) -> Path:
    """Where a run's answers are written: results/responses/<model>/<run>.jsonl."""
    return RESPONSES / model / f"{run}.jsonl"
