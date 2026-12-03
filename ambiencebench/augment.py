"""Augment: make every lighting version of every preprocessed photo and write the manifest.

For each photo with a key-detail position: the original plus 24 versions.
For a photo without one: the original plus the 18 versions that need no position.

Every manifest record also measures how much was clipped to white and how much
contrast is left around the key detail (RMS of luma within 10% of the long side).

    python -m ambiencebench augment [--workers 24]   # -> $AMBIENCEBENCH_WORK/augmented/, manifest.json
"""

from __future__ import annotations

import argparse
import csv
import json
from multiprocessing import Pool

import numpy as np
from PIL import Image

from . import config
from .augmentations import NEEDS_KEY_POSITION, VERSION_NAMES, apply, gaussian, group

LUMA = np.array([0.2126, 0.7152, 0.0722])


def load_key_positions() -> dict[str, tuple[float, float]]:
    with open(config.KEY_POSITIONS) as f:
        return {r["photo_key"]: (float(r["across"]), float(r["down"])) for r in csv.DictReader(f)}


def to_linear(path) -> tuple[np.ndarray, np.ndarray]:
    pixels = np.asarray(Image.open(path))
    return pixels, (pixels / 255.0).astype(np.float32) ** config.GAMMA


def to_pixels(lin: np.ndarray) -> np.ndarray:
    return np.round(np.clip(lin, 0, 1) ** (1 / config.GAMMA) * 255).astype(np.uint8)


def render_photo(job: tuple[dict, tuple[float, float] | None]) -> list[dict]:
    """Write all versions of one photo; return its manifest records (original first)."""
    photo, key = job
    pixels, lin = to_linear(config.PREPROCESSED / f"{photo['key']}.png")
    near_key = None if key is None else gaussian(lin.shape, *key, 0.10)[..., 0] > np.exp(-0.5)

    def record(version, image_lin, image_pixels, path, clipped):
        out = dict(key=photo["key"], product=photo["product"], file=photo["file"], distance=photo["distance"],
                   reference=photo["reference"], lighting=version, group=group(version), path=str(path.relative_to(config.WORK)),
                   clipped_white=clipped, key_contrast_rms=None, key_mean=None, mean_lin=float(image_lin.mean()))
        if near_key is not None:
            luma = (image_pixels @ LUMA)[near_key]
            out.update(key_contrast_rms=float(luma.std()), key_mean=float(luma.mean()))
        return out

    records = [record("original", lin, pixels, config.PREPROCESSED / f"{photo['key']}.png",
                      float((pixels == 255).any(-1).mean()))]
    for version in VERSION_NAMES:
        if key is None and version.rsplit("_", 1)[0] in NEEDS_KEY_POSITION:
            continue
        changed = apply(lin, version, key)
        out_pixels = to_pixels(changed)
        path = config.AUGMENTED / f"{photo['key']}__{version}.png"
        Image.fromarray(out_pixels).save(path, compress_level=1)
        records.append(record(version, changed, out_pixels, path, float((changed > 1).any(-1).mean())))
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, default=24)
    args = parser.parse_args()
    config.AUGMENTED.mkdir(parents=True, exist_ok=True)
    photos = sorted(json.loads(config.PREPROCESSED_INDEX.read_text()), key=lambda p: p["key"])
    keys = load_key_positions()
    with Pool(args.workers) as pool:
        manifest = [r for rs in pool.imap(render_photo, [(p, keys.get(p["key"])) for p in photos]) for r in rs]
    config.MANIFEST.write_text(json.dumps(manifest))
    missing = sorted(p["key"] for p in photos if p["key"] not in keys)
    print(f"{len(manifest)} images from {len(photos)} photos; no key position: {missing}")


if __name__ == "__main__":
    main()
