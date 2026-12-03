"""Analyze: compare every augmented image with its own original photo.

An answer "changed" when it differs from the same model's answer to the same
question on the same photo under the original light. Yes/no, price and rating
answers are compared on their read value; free text and choice on their
lower-cased words, so rewording counts as a change (an upper estimate).

Noise is the same comparison between three repeats of the original photo.
95% ranges come from resampling whole products (4,000 draws, seed 0).

    python -m ambiencebench analyze              # tables in results/tables
    python -m ambiencebench analyze --per-photo  # also results/per_photo: one CSV per photo, models side by side

It reads results/responses/<model>/full.jsonl and repeatability.jsonl (or their
.jsonl.gz copies that ship with the repository), so it runs straight from a clone.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
from collections import defaultdict

import numpy as np

from . import config
from .dataset import rows, yes_no_key

MODELS = list(config.MODELS)
FORMATS = ("all", "exact_formats", "yes_no", "choice", "free_text", "price", "rating_1_to_7")
EXACT = ("yes_no", "price", "rating_1_to_7")
rng = np.random.default_rng(config.SEED)


# ---------------------------------------------------------------- loading and comparing
def load_run(model: str, run: str) -> list[dict] | None:
    """One model's answers for a run, from .jsonl or, failing that, the shipped .jsonl.gz."""
    path = config.response_file(model, run)
    if path.exists():
        return [json.loads(line) for line in open(path)]
    if path.with_suffix(".jsonl.gz").exists():
        return [json.loads(line) for line in gzip.open(path.with_suffix(".jsonl.gz"), "rt")]
    return None


def load_runs(run: str) -> dict[str, list[dict]]:
    """Answers per model for a run ('full' or 'repeatability'), skipping models not run yet."""
    return {m: xs for m in MODELS if (xs := load_run(m, run)) is not None}


def norm(answer: dict):
    """What two answers are compared on."""
    if answer["answer_format"] in EXACT and answer["value"] is not None:
        return answer["value"]
    return re.sub(r"[^\w]+", " ", (answer["raw"] or "").lower()).strip()


def in_format(f: str, answer: dict) -> bool:
    return f == "all" or f == answer["answer_format"] or (f == "exact_formats" and answer["answer_format"] in EXACT)


def by_product(pairs) -> dict[str, list]:
    d = defaultdict(list)
    for product, value in pairs:
        d[product].append(value)
    return d


def rate_ci(groups: dict[str, list]) -> tuple[float, float, float, int]:
    """Pooled rate with a 95% range from resampling whole products."""
    products = list(groups)
    sums = np.array([sum(groups[p]) for p in products], float)
    counts = np.array([len(groups[p]) for p in products], float)
    draw = rng.integers(0, len(products), (config.BOOTSTRAP_DRAWS, len(products)))
    boot = sums[draw].sum(1) / counts[draw].sum(1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return sums.sum() / counts.sum(), lo, hi, int(counts.sum())


def fmt(t) -> list:
    return [round(float(v), 4) for v in t[:3]] + [t[3]]


def write(name: str, head: list, body: list) -> None:
    with open(config.TABLES / f"{name}.csv", "w", newline="") as f:
        csv.writer(f).writerows([head, *body])


def load_hardest() -> dict[str, set[str]]:
    with open(config.HARDEST_LIGHTING) as f:
        return {r["product_id"]: {x + "_strong" for x in r["hardest_strong_lighting"].split()} for r in csv.DictReader(f)}


# ---------------------------------------------------------------- tables
def main() -> None:
    p = argparse.ArgumentParser(description="Write the metric tables to results/tables.")
    p.add_argument("--per-photo", action="store_true", help="also write results/per_photo, one CSV per photo")
    args = p.parse_args()
    config.TABLES.mkdir(parents=True, exist_ok=True)
    full, noise = load_runs("full"), load_runs("repeatability")
    models = list(full)
    hardest = load_hardest()
    keys = {(q["product_id"], q["question_id"]): k for q in rows("questions") if (k := yes_no_key(q))}

    # Each lit answer paired with the same model's original answer: (answer, original, changed 0/1).
    changes = {}
    for m in models:
        base = {(x["key"], x["question_id"]): x for x in full[m] if x["lighting"] == "original"}
        changes[m] = [(x, base[(x["key"], x["question_id"])], int(norm(x) != norm(base[(x["key"], x["question_id"])])))
                      for x in full[m] if x["lighting"] != "original"]
    lightings = sorted({x["lighting"] for x, _, _ in changes[models[0]]})

    # Noise: three repeats per original, compared in pairs.
    rows_out = []
    for m in models:
        reps = defaultdict(dict)
        for x in noise[m]:
            reps[(x["key"], x["question_id"])][x["repeat"]] = x
        for f in ("all", "yes_no", "choice", "free_text", "price", "rating_1_to_7"):
            pairs = [(r[0]["product"], int(norm(r[a]) != norm(r[b]))) for r in reps.values()
                     if f in ("all", r[0]["answer_format"]) for a, b in ((0, 1), (0, 2), (1, 2))]
            rows_out.append([m, f] + fmt(rate_ci(by_product(pairs))))
    write("noise", ["model", "format", "change_rate", "lo", "hi", "n"], rows_out)

    write("change_by_lighting", ["model", "lighting", "format", "change_rate", "lo", "hi", "n"],
          [[m, light, f] + fmt(rate_ci(by_product((x["product"], c) for x, _, c in changes[m] if x["lighting"] == light and in_format(f, x))))
           for m in models for light in lightings for f in FORMATS])

    write("change_by_group", ["model", "group", "level", "format", "change_rate", "lo", "hi", "n"],
          [[m, g, lv, f] + fmt(rate_ci(by_product((x["product"], c) for x, _, c in changes[m]
                                                  if x["group"] == g and x["lighting"].endswith(lv) and in_format(f, x))))
           for m in models for g in ("everyday", "hard") for lv in ("mild", "strong") for f in FORMATS])

    # Predicted hardest lighting vs the other strong versions, per product, then averaged.
    rows_out = []
    for m in models:
        for f in ("all", "yes_no", "choice", "free_text"):
            hard, other = defaultdict(list), defaultdict(list)
            for x, _, c in changes[m]:
                if x["lighting"].endswith("strong") and in_format(f, x):
                    (hard if x["lighting"] in hardest[x["product"]] else other)[x["product"]].append(c)
            products = list(hard)
            diff = np.array([np.mean(hard[q]) - np.mean(other[q]) for q in products])
            boot = diff[rng.integers(0, len(products), (config.BOOTSTRAP_DRAWS, len(products)))].mean(1)
            rows_out.append([m, f, round(float(np.mean([np.mean(hard[q]) for q in products])), 4),
                             round(float(np.mean([np.mean(other[q]) for q in products])), 4), round(float(diff.mean()), 4)]
                            + [round(float(v), 4) for v in np.percentile(boot, [2.5, 97.5])] + [len(products)])
    write("hardest_vs_other_strong", ["model", "format", "hardest", "other_strong", "diff", "lo", "hi", "products"], rows_out)

    write("change_by_distance", ["model", "distance", "format", "change_rate", "lo", "hi", "n"],
          [[m, d, f] + fmt(rate_ci(by_product((x["product"], c) for x, _, c in changes[m] if x["distance"] == d and in_format(f, x))))
           for m in models for d in ("close", "normal", "far") for f in ("all", "exact_formats", "yes_no")])

    # Yes/no accuracy, only where the sheet gives a usable yes or no.
    def correct(x):
        return int(x["value"] == keys[(x["product"], x["question_id"])])

    write("yesno_accuracy", ["model", "lighting", "accuracy", "lo", "hi", "n"],
          [[m, light] + fmt(rate_ci(by_product((x["product"], correct(x)) for x in full[m]
                                               if x["lighting"] == light and (x["product"], x["question_id"]) in keys)))
           for m in models for light in ["original"] + lightings])

    def accuracy(m, d, original):
        xs = [x for x in full[m] if x["distance"] == d and (x["product"], x["question_id"]) in keys and (x["lighting"] == "original") == original]
        return round(float(np.mean([correct(x) for x in xs])), 4), len(xs)

    write("yesno_accuracy_by_distance", ["model", "distance", "original_accuracy", "lit_accuracy", "n_orig"],
          [[m, d, accuracy(m, d, True)[0], accuracy(m, d, False)[0], accuracy(m, d, True)[1]]
           for m in models for d in ("close", "normal", "far")])

    rows_out = []
    for m in models:
        for light in lightings:
            prices = np.array([x["value"] / b["value"] - 1 for x, b, _ in changes[m]
                               if x["lighting"] == light and x["answer_format"] == "price" and x["value"] is not None and b["value"]])
            ratings = [x["value"] - b["value"] for x, b, _ in changes[m] if x["lighting"] == light and x["answer_format"] == "rating_1_to_7"
                       and x["value"] is not None and b["value"] is not None]
            rows_out.append([m, light, round(float(np.median(prices)), 4), round(float(np.median(abs(prices))), 4),
                             round(float(np.mean(abs(prices) > 0.25)), 4), len(prices), round(float(np.mean(ratings)), 4), len(ratings)])
    write("price_and_rating_shift", ["model", "lighting", "median_price_change", "median_abs_price_change",
                                     "share_moved_over_25pct", "n_price", "mean_rating_change", "n_rating"], rows_out)

    if len(models) > 1:   # how often two models give the same answer to the same image and question
        index = {m: {(x["key"], x["lighting"], x["question_id"]): x for x in full[m]} for m in models}
        rows_out = []
        for f in EXACT:
            for original in (True, False):
                ks = [k for k, x in index[models[0]].items() if x["answer_format"] == f and (k[1] == "original") == original]
                for i, a in enumerate(models):
                    for b in models[i + 1:]:
                        rows_out.append([f, "original" if original else "lit", a, b,
                                         round(float(np.mean([norm(index[a][k]) == norm(index[b][k]) for k in ks])), 4), len(ks)])
        write("agreement_between_models", ["format", "images", "a", "b", "agree", "n"], rows_out)

    # Every distinct text answer once per product, question and model, for a person to mark.
    questions = {(q["product_id"], q["question_id"]): q for q in rows("questions")}
    texts = defaultdict(list)
    for m in models:
        for x in full[m]:
            if x["answer_format"] in ("free_text", "choice"):
                texts[(x["product"], x["question_id"], m, norm(x))].append(x)
    with gzip.open(config.TABLES / "text_answers_to_mark.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product", "question_id", "question", "correct_answer", "also_acceptable", "trap", "model",
                    "answer", "times", "lightings", "mark"])
        for (prod, qid, m, _), xs in sorted(texts.items()):
            q = questions[(prod, qid)]
            w.writerow([prod, qid, q["question_text"], q["correct_answer"], q["also_acceptable_answers"],
                        q["lighting_trap_answer"], m, xs[0]["raw"], len(xs), "|".join(sorted({x["lighting"] for x in xs})), ""])

    rows_out = []
    for m in models:
        xs = full[m]
        start, end = min(x["ts"] for x in xs), max(x["ts"] + x["seconds"] for x in xs)
        rows_out.append([m, len(xs), sum(1 for x in xs if x["error"]), sum(1 for x in xs if x["value"] is None),
                         int(np.median([x["prompt_tokens"] for x in xs])), sum(x["prompt_tokens"] for x in xs),
                         sum(x["completion_tokens"] for x in xs), round(end - start), round(len(xs) / (end - start), 1),
                         sum(1 for x in xs if x["finish"] == "length")])
    write("run_stats", ["model", "answers", "errors", "unread", "median_prompt_tok", "total_prompt_tok",
                        "total_completion_tok", "seconds", "per_s", "hit_128_cap"], rows_out)

    if args.per_photo:
        write_per_photo(full)
    print(f"tables written to {config.TABLES}")


def write_per_photo(full: dict[str, list[dict]]) -> None:
    """results/per_photo/<product>/<n>_<distance>__<photo>.csv: question x lighting, one column per model."""
    manifest = json.loads(config.MANIFEST.read_text())
    questions = defaultdict(list)
    for q in rows("questions"):
        questions[q["product_id"]].append(q)
    answers = {m: {(x["key"], x["lighting"], x["question_id"]): x["raw"] for x in xs if not x["error"]} for m, xs in full.items()}
    photos = defaultdict(list)
    for r in manifest:
        photos[r["key"]].append(r)
    order = {"normal": 0, "close": 1, "far": 2}
    for key, versions in photos.items():
        first = versions[0]
        folder = config.PER_PHOTO / first["product"]
        folder.mkdir(parents=True, exist_ok=True)
        stem = first["file"].rsplit(".", 1)[0]
        with open(folder / f"{order[first['distance']]}_{first['distance']}__{stem}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["question_id", "type", "question", "lighting", *MODELS])
            for q in questions[first["product"]]:
                for r in versions:
                    w.writerow([q["question_id"], q["answer_format"], q["question_text"], r["lighting"],
                                *[answers.get(m, {}).get((key, r["lighting"], q["question_id"]), "") for m in MODELS]])


if __name__ == "__main__":
    main()
