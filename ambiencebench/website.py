"""Build the data and image grids for the presentation website (website/).

    python -m ambiencebench website

Writes, under website/assets/:
    answers/index.json               products, questions, lighting names and every summary rate
    answers/<product>.json           every answer of every model, one record per photo and question
    photo_grids/<photo key>.webp     a 5 x 5 grid: the original and its 24 augmentations, in lighting order
    lighting_examples/<light>.webp   one example photo under each light, used on the title slides

Photos listed in NO_PICTURES are left out of the images (their answers stay in).
"""

from __future__ import annotations

import json
from collections import defaultdict
from multiprocessing import Pool

from PIL import Image

from . import config
from .analysis import load_hardest, load_run, norm
from .augmentations import SETTINGS
from .dataset import rows, yes_no_key

MODELS = list(config.MODELS)
LIGHTS = ["original"] + [f"{b}_{lv}" for b in SETTINGS for lv in ("mild", "strong")]
NO_PICTURES = {"al_best_salted_peanuts", "almarai_sweetened_condensed_milk"}  # not viewed by the author
EXAMPLE_PHOTO = "kelloggs_granola_red_fruits__normal"   # shown under every light on the title slides
ASSETS = config.WEBSITE / "assets"
DISTANCE_ORDER = {"normal": 0, "close": 1, "far": 2}


def image_path(key: str, light: str):
    return config.PREPROCESSED / f"{key}.png" if light == "original" else config.AUGMENTED / f"{key}__{light}.png"


def sprite(job) -> None:
    """One webp holding all 25 lights of a photo as a 5 x 5 grid of 300 x 400 tiles."""
    key, portrait, has = job
    tw, th = (300, 400) if portrait else (400, 300)
    sheet = Image.new("RGB", (5 * tw, 5 * th))
    for i, light in enumerate(LIGHTS):
        if (key, light) in has:
            sheet.paste(Image.open(image_path(key, light)).resize((tw, th), Image.LANCZOS), ((i % 5) * tw, (i // 5) * th))
    sheet.save(ASSETS / "photo_grids" / f"{key}.webp", quality=58, method=5)


def counter():
    return defaultdict(lambda: [0, 0])


def main() -> None:
    for d in ("answers", "photo_grids", "lighting_examples"):
        (ASSETS / d).mkdir(parents=True, exist_ok=True)
    manifest = json.loads(config.MANIFEST.read_text())
    prep = {p["key"]: p for p in json.loads(config.PREPROCESSED_INDEX.read_text())}
    made = {(r["key"], r["lighting"]) for r in manifest}
    photos = defaultdict(list)
    for r in manifest:
        if r["lighting"] == "original":
            photos[r["product"]].append(r)
    for p in photos.values():
        p.sort(key=lambda r: (DISTANCE_ORDER[r["distance"]], not r["reference"], r["key"]))

    answers, repeats = {m: {} for m in MODELS}, {m: defaultdict(dict) for m in MODELS}
    for m in MODELS:
        for x in load_run(m, "full"):
            answers[m][(x["key"], x["lighting"], x["question_id"])] = x
        for x in load_run(m, "repeatability"):
            repeats[m][(x["key"], x["question_id"])][x["repeat"]] = x

    questions = defaultdict(list)
    for q in rows("questions"):
        questions[q["product_id"]].append(q)
    hardest = load_hardest()
    # Counters keyed (model, group, distance, lighting, format); 'all' rolls up group, distance and format.
    changed, noise, correct = counter(), counter(), counter()
    products = []
    for product in rows("products"):
        pid, grp = product["product_id"], product["category"]
        records = []
        for i, photo in enumerate(photos[pid]):
            for q in questions[pid]:
                rec = {"p": i, "q": q["question_id"]}
                key = yes_no_key(q)
                for m in MODELS:
                    base = answers[m][(photo["key"], "original", q["question_id"])]
                    texts, flags, marks = [], "", ""
                    for light in LIGHTS:
                        x = answers[m].get((photo["key"], light, q["question_id"]))
                        if x is None:            # version not made
                            texts.append(None)
                            flags += "-"
                            marks += "-"
                            continue
                        texts.append((x["raw"] or "").strip())
                        ch = int(norm(x) != norm(base))
                        ok = "-" if key is None else str(int(x["value"] == key))
                        flags += str(ch)
                        marks += ok
                        for g in ("all", grp):
                            for d in ("all", photo["distance"]):
                                if light != "original":
                                    for f in ("all", q["answer_format"]):
                                        changed[(m, g, d, light, f)][0] += ch
                                        changed[(m, g, d, light, f)][1] += 1
                                if key is not None:
                                    correct[(m, g, d, light)][0] += int(ok)
                                    correct[(m, g, d, light)][1] += 1
                    rec[m], rec[m + "_c"], rec[m + "_ok"] = texts, flags, marks
                    rr = repeats[m][(photo["key"], q["question_id"])]
                    for a, b in ((0, 1), (0, 2), (1, 2)):
                        for g in ("all", grp):
                            for d in ("all", photo["distance"]):
                                for f in ("all", q["answer_format"]):
                                    noise[(m, g, d, f)][0] += int(norm(rr[a]) != norm(rr[b]))
                                    noise[(m, g, d, f)][1] += 1
                records.append(rec)
        # One record per line keeps the file readable and diffable.
        (ASSETS / "answers" / f"{pid}.json").write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n]\n")
        products.append(dict(
            id=pid, brand=product["brand"] or "", name=product["product_name"], variant=product["variant"] or "", group=grp,
            detail=product["key_visual_detail"], look=product["look_alike_products"], hard=sorted(hardest[pid]),
            photos=[dict(key=r["key"], dist=r["distance"], file=r["file"], ref=bool(r["reference"]),
                         w=prep[r["key"]]["size"][0], h=prep[r["key"]]["size"][1], img=pid not in NO_PICTURES) for r in photos[pid]],
            qs=[dict(id=q["question_id"], fmt=q["answer_format"], goal=q["shopper_goal"] or "", text=q["question_text"],
                     ans=q["correct_answer"] or "", key=yes_no_key(q) or "") for q in questions[pid]]))

    def flat(counts: dict) -> dict:
        """Counter keys (tuples) as 'model|group|distance|light|format' strings for JavaScript."""
        return {"|".join(k): v for k, v in counts.items()}

    (ASSETS / "answers" / "index.json").write_text(json.dumps(
        dict(lights=LIGHTS, products=products, stats=flat(changed), noise=flat(noise), acc=flat(correct)),
        ensure_ascii=False, separators=(",", ":")))

    jobs = [(ph["key"], ph["h"] > ph["w"], made) for p in products if p["id"] not in NO_PICTURES for ph in p["photos"]]
    with Pool(24) as pool:
        pool.map(sprite, jobs)
    for light in LIGHTS:
        Image.open(image_path(EXAMPLE_PHOTO, light)).resize((720, 960), Image.LANCZOS).save(ASSETS / "lighting_examples" / f"{light}.webp", quality=76)
    print(f"{len(products)} products, {len(jobs)} photo grids written to {ASSETS}")


if __name__ == "__main__":
    main()
