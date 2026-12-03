"""Preprocess the original photos in data/photos.

Each photo is turned upright (EXIF orientation), converted from its own colour
profile to sRGB, resized so the long side is 1792 pixels and the short side is
the nearest multiple of 32, and saved as a PNG with no metadata. Photos with no
distance in the sheet are skipped.

    python -m ambiencebench preprocess      # -> $AMBIENCEBENCH_WORK/preprocessed/
"""

from __future__ import annotations

import io
import json

import numpy as np
import pillow_heif
from PIL import Image, ImageCms, ImageOps

from . import config
from .dataset import photo_key, rows

pillow_heif.register_heif_opener()  # iPhone .HEIC files
SRGB = ImageCms.createProfile("sRGB")


def target_size(width: int, height: int) -> tuple[int, int]:
    """Long side to LONG_SIDE, short side scaled and rounded to a multiple of 32."""
    scale = config.LONG_SIDE / max(width, height)

    def side(v: int) -> int:
        return config.LONG_SIDE if v == max(width, height) else max(32, round(v * scale / 32) * 32)

    return side(width), side(height)


def prepare_photo(path) -> tuple[Image.Image, str, tuple[int, int]]:
    """Return the prepared image, the name of its source colour profile and its original size."""
    image = Image.open(path)
    icc = image.info.get("icc_profile")
    image = ImageOps.exif_transpose(image)
    if image.mode != "RGB":
        image = image.convert("RGB")
    profile_name = "none"
    if icc:
        profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        profile_name = ImageCms.getProfileDescription(profile).strip()
        image = ImageCms.profileToProfile(
            image, profile, SRGB, renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC, outputMode="RGB"
        )
    original = image.size
    image = image.resize(target_size(*original), Image.LANCZOS)
    return image, profile_name, original


def main() -> None:
    config.PREPROCESSED.mkdir(parents=True, exist_ok=True)
    index, skipped = [], []
    for row in rows("photos"):
        if not row["distance"]:
            skipped.append(f"{row['product_id']}/{row['file_name']}")
            continue
        image, profile, original = prepare_photo(config.PHOTOS / row["product_id"] / row["file_name"])
        key = photo_key(row["product_id"], row["file_name"])
        # Rebuilding from the pixel array drops every piece of metadata.
        Image.fromarray(np.asarray(image)).save(config.PREPROCESSED / f"{key}.png")
        index.append(dict(key=key, product=row["product_id"], file=row["file_name"], distance=row["distance"],
                          reference=row["is_reference_photo"], size=image.size, orig=original, icc=profile))
    config.PREPROCESSED_INDEX.write_text(json.dumps(index, indent=1))
    print(f"{len(index)} photos ready; skipped (no distance): {skipped}")


if __name__ == "__main__":
    main()
