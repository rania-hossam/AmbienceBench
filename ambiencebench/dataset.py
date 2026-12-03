"""Read the question sheet (data/question_sheet.xlsx, an export of the team's Google Sheet).

The sheet has three tabs used here:
    products   one row per product: id, group (category), key visual detail, look-alikes
    photos     one row per photo: product, file name, distance (close, normal, far)
    questions  ten rows per product: format, shopper goal, question, sheet answer
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import openpyxl

from . import config


@lru_cache(maxsize=None)
def _workbook(path: str):
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def rows(tab: str, path: Path = config.QUESTION_SHEET) -> list[dict]:
    """Return a tab as a list of dicts keyed by the header row, skipping blank rows."""
    raw = [r for r in _workbook(str(path))[tab].iter_rows(values_only=True) if any(c is not None for c in r)]
    header = raw[0]
    return [dict(zip(header, r)) for r in raw[1:]]


def photo_key(product_id: str, file_name: str) -> str:
    """Stable id for a photo, e.g. 'milk__normal' or 'gatorade_cool_blue__IMG_0460'."""
    return f"{product_id}__{Path(file_name).stem}"


def yes_no_key(question: dict) -> str | None:
    """'yes' or 'no' when a yes/no question has a usable sheet answer, else None.

    Some sheet answers only say 'verify on pack'; those cannot be scored.
    """
    if question["answer_format"] != "yes_no":
        return None
    match = re.match(r"(yes|no)\b", str(question["correct_answer"] or "").strip(), re.I)
    return match.group(1).lower() if match else None
