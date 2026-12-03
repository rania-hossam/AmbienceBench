"""The lighting augmentations: 12 lighting changes, each at a mild and a strong level.

All changes work in linear light: a pixel value v in [0, 1] becomes v ** 2.2,
is changed, and is turned back with ** (1 / 2.2) after clipping to [0, 1].

All changes except dim, bright, flash glare and own shadow keep the photo's
average linear level, so they change the colour or the shape of the light but
not the exposure. "Average level" is the mean over every pixel and channel.

Sizes (radii, spot positions) are shares of the photo's long side. Positions are
(across, down) in [0, 1]. Flash glare, own shadow and spot elsewhere need the
position of the product's key detail; the others do not.

Sources for the formulas (the settings themselves are the team's choices):
    warm, cool        Planckian Jitter (arXiv 2202.07993) with the black-body colour
                      computed from Planck's law and the CIE fit of Wyman et al. 2013
                      (JCGT 2(2)), not the exaggerated table shipped with the paper
    dim, bright       DarkQA (arXiv 2512.24985): exposure in stops
    lamps, glare,     When Lighting Deceives (arXiv 2503.06903)
    shadow, spot
"""

from __future__ import annotations

from typing import Callable

import numpy as np

# ---------------------------------------------------------------- settings
# One entry per lighting: what it means, and its mild and strong settings.
SETTINGS = {
    "warm":           {"mild": {"kelvin": 4000}, "strong": {"kelvin": 2700}},
    "cool":           {"mild": {"kelvin": 7500}, "strong": {"kelvin": 10000}},
    "dim":            {"mild": {"stops": -2}, "strong": {"stops": -4}},
    "bright":         {"mild": {"stops": 1}, "strong": {"stops": 1.5}},
    "red_lamp":       {"mild": {"base": 0.6, "intensity": 1.0}, "strong": {"base": 0.2, "intensity": 1.5}},
    "green_lamp":     {"mild": {"base": 0.6, "intensity": 1.0}, "strong": {"base": 0.2, "intensity": 1.5}},
    "purple_lamp":    {"mild": {"base": 0.6, "intensity": 1.0}, "strong": {"base": 0.2, "intensity": 1.5}},
    "evening_lamp":   {"mild": {"stops": -2}, "strong": {"stops": -4}},           # warm 2700 K, then dim
    "neon_night":     {"mild": {"base": 0.4, "intensity": 1.2, "stops": -1.5},    # purple lamp, then dim
                       "strong": {"base": 0.15, "intensity": 1.5, "stops": -3}},
    "flash_glare":    {"mild": {"amount": 0.35, "radius": 0.10}, "strong": {"amount": 0.8, "radius": 0.12}},
    "own_shadow":     {"mild": {"amount": 0.75, "radius": 0.15}, "strong": {"amount": 0.95, "radius": 0.22}},
    "spot_elsewhere": {"mild": {"base": 0.5, "intensity": 1.5, "radius": 0.25},
                       "strong": {"base": 0.12, "intensity": 2.0, "radius": 0.22}},
}
EVERYDAY = ["warm", "cool", "dim", "bright", "red_lamp", "green_lamp", "purple_lamp"]
HARD = ["evening_lamp", "neon_night", "flash_glare", "own_shadow", "spot_elsewhere"]
NEEDS_KEY_POSITION = {"flash_glare", "own_shadow", "spot_elsewhere"}
LEVELS = ["mild", "strong"]

# Every version name in a fixed order: warm_mild, warm_strong, cool_mild, ...
VERSION_NAMES = [f"{base}_{level}" for base in SETTINGS for level in LEVELS]

LAMP_COLOURS = {"red": (1, 0.1, 0.1), "green": (0.1, 1, 0.1), "purple": (0.7, 0.1, 1)}
LAMP_CENTRE = (0.25, 0.30)   # across, down
LAMP_RADIUS = 0.5            # half the long side
NEUTRAL_KELVIN = 6500.0


def group(version: str) -> str:
    """'original', 'everyday' or 'hard' for a version name such as 'neon_night_mild'."""
    if version == "original":
        return "original"
    return "hard" if version.rsplit("_", 1)[0] in HARD else "everyday"


# ---------------------------------------------------------------- building blocks
def blackbody_rgb(kelvin: float) -> np.ndarray:
    """Linear sRGB colour of a black-body light (Planck's law + Wyman et al. 2013 CIE fit)."""
    wl = np.arange(380.0, 781.0, 1.0)

    def lobe(a, mu, s_left, s_right):
        return a * np.exp(-0.5 * ((wl - mu) / np.where(wl < mu, s_left, s_right)) ** 2)

    x = lobe(1.056, 599.8, 37.9, 31.0) + lobe(0.362, 442.0, 16.0, 26.7) + lobe(-0.065, 501.1, 20.4, 26.2)
    y = lobe(0.821, 568.8, 46.9, 40.5) + lobe(0.286, 530.9, 16.3, 31.1)
    z = lobe(1.217, 437.0, 11.8, 36.0) + lobe(0.681, 459.0, 26.0, 13.8)
    metres = wl * 1e-9
    radiance = 1 / (metres**5 * (np.exp(1.438776877e-2 / (metres * kelvin)) - 1))
    xyz = np.array([(radiance * cmf).sum() for cmf in (x, y, z)])
    xyz_to_srgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    return xyz_to_srgb @ xyz


def white_balance(kelvin: float) -> np.ndarray:
    """Per-channel gain for a light of this temperature, relative to 6500 K, green = 1."""
    gain = blackbody_rgb(kelvin) / blackbody_rgb(NEUTRAL_KELVIN)
    return np.maximum(gain / gain[1], 0)


def gaussian(shape, across: float, down: float, radius: float) -> np.ndarray:
    """Round soft light: exp(-d^2 / 2r^2), r a share of the long side. Shape (h, w, 1)."""
    h, w = shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = radius * max(h, w)
    return np.exp(-((xx - across * w) ** 2 + (yy - down * h) ** 2) / (2 * r**2)).astype(np.float32)[..., None]


def keep_level(original: np.ndarray, changed: np.ndarray) -> np.ndarray:
    """Rescale so the changed photo has the original's average linear level."""
    return changed * (original.mean() / changed.mean())


# ---------------------------------------------------------------- the changes
def warm_or_cool(lin, kelvin):
    return keep_level(lin, lin * white_balance(kelvin).astype(np.float32))


def exposure(lin, stops):
    return lin * 2.0**stops


def lamp(lin, colour, base, intensity):
    light = base + intensity * gaussian(lin.shape, *LAMP_CENTRE, LAMP_RADIUS) * np.array(LAMP_COLOURS[colour], np.float32)
    return keep_level(lin, lin * light)


def flash_glare(lin, key, amount, radius):
    return lin + amount * gaussian(lin.shape, *key, radius)


def own_shadow(lin, key, amount, radius):
    return lin * (1 - amount * gaussian(lin.shape, *key, radius))


def spot_elsewhere(lin, key, base, intensity, radius):
    """White spot in the corner opposite the key detail, 10% in from the edges."""
    across = 0.9 if key[0] < 0.5 else 0.1
    down = 0.9 if key[1] < 0.5 else 0.1
    return keep_level(lin, lin * (base + intensity * gaussian(lin.shape, across, down, radius)))


def apply(lin: np.ndarray, version: str, key: tuple[float, float] | None = None) -> np.ndarray:
    """Apply a version such as 'neon_night_strong' to a linear-light float32 image (h, w, 3).

    The result is not clipped; the caller clips to [0, 1] so it can count clipped pixels.
    """
    base, level = version.rsplit("_", 1)
    s = SETTINGS[base][level]
    if base in NEEDS_KEY_POSITION and key is None:
        raise ValueError(f"{version} needs the key-detail position")
    handlers: dict[str, Callable[[], np.ndarray]] = {
        "warm": lambda: warm_or_cool(lin, s["kelvin"]),
        "cool": lambda: warm_or_cool(lin, s["kelvin"]),
        "dim": lambda: exposure(lin, s["stops"]),
        "bright": lambda: exposure(lin, s["stops"]),
        "red_lamp": lambda: lamp(lin, "red", s["base"], s["intensity"]),
        "green_lamp": lambda: lamp(lin, "green", s["base"], s["intensity"]),
        "purple_lamp": lambda: lamp(lin, "purple", s["base"], s["intensity"]),
        "evening_lamp": lambda: exposure(warm_or_cool(lin, 2700), s["stops"]),
        "neon_night": lambda: exposure(lamp(lin, "purple", s["base"], s["intensity"]), s["stops"]),
        "flash_glare": lambda: flash_glare(lin, key, s["amount"], s["radius"]),
        "own_shadow": lambda: own_shadow(lin, key, s["amount"], s["radius"]),
        "spot_elsewhere": lambda: spot_elsewhere(lin, key, s["base"], s["intensity"], s["radius"]),
    }
    return handlers[base]()
