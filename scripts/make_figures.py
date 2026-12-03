"""Draw the README charts from the metric tables in results/tables.

Writes plain SVG (no plotting library needed) in a light and a dark version, so
the README can switch with the reader's GitHub theme:

    python scripts/make_figures.py            # reads results/tables, writes results/figures

Charts:
  change_by_group_{light,dark}.svg     noise vs everyday/hard, mild/strong, per model
  change_by_lighting_{light,dark}.svg  every strong lighting, one dot per model
  change_by_distance_{light,dark}.svg  close, normal, far, aisle per model
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "results" / "tables"
OUT = ROOT / "results" / "figures"

MODELS = {"qwen": "Qwen3.5-9B", "gemma": "Gemma 4 12B", "internvl": "InternVL3.5-8B"}

# Same colours as the website (site/style.css), checked for colour-blind separation there.
THEMES = {
    "light": dict(bg="#ffffff", ink="#15212b", dim="#566370", rule="#d6dde2",
                  qwen="#2747c9", gemma="#b5650b", internvl="#0f8a5f"),
    "dark": dict(bg="#0d1117", ink="#e2e8ec", dim="#97a4ae", rule="#2b3741",
                 qwen="#7f97f7", gemma="#c98a2b", internvl="#2fa99b"),
}

LIGHT_NAMES = {
    "warm": "Warm", "cool": "Cool", "dim": "Dim", "bright": "Bright",
    "red_lamp": "Red lamp", "green_lamp": "Green lamp", "purple_lamp": "Purple lamp",
    "evening_lamp": "Evening lamp", "neon_night": "Neon night", "flash_glare": "Flash glare",
    "own_shadow": "Own shadow", "spot_elsewhere": "Spot elsewhere",
}

FONT = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"


def read(name: str) -> list[dict]:
    with open(TABLES / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def pct(v: float) -> str:
    return f"{v * 100:.0f}%"


def svg(w: int, h: int, t: dict, body: str) -> str:
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' {FONT}>"
            f"<rect width='{w}' height='{h}' rx='8' fill='{t['bg']}'/>{body}</svg>\n")


def legend(t: dict, x: int, y: int) -> str:
    out = ""
    for m, name in MODELS.items():
        out += (f"<circle cx='{x + 6}' cy='{y - 4}' r='6' fill='{t[m]}'/>"
                f"<text x='{x + 18}' y='{y}' font-size='13' fill='{t['ink']}'>{name}</text>")
        x += 30 + 8 * len(name)
    return out


def grouped_bars(rows: list[tuple[str, dict[str, tuple[float, float, float]]]], t: dict,
                 title: str, note: str, xmax: float) -> str:
    """Horizontal bars: one block per category, one bar per model, with 95% range whiskers."""
    left, right, top, bar, gap = 170, 70, 78, 14, 2
    block = 3 * (bar + gap) + 18
    w, h = 760, top + block * len(rows) + 40
    x = lambda v: left + (w - left - right) * v / xmax  # noqa: E731
    b = (f"<text x='20' y='30' font-size='17' font-weight='600' fill='{t['ink']}'>{title}</text>"
         f"<text x='20' y='50' font-size='12' fill='{t['dim']}'>{note}</text>")
    b += legend(t, left, 70)
    ticks = [i / 20 for i in range(0, int(xmax * 20) + 1)]
    for v in ticks:
        b += (f"<line x1='{x(v):.1f}' y1='{top}' x2='{x(v):.1f}' y2='{h - 34}' stroke='{t['rule']}'/>"
              f"<text x='{x(v):.1f}' y='{h - 16}' font-size='12' text-anchor='middle' fill='{t['dim']}'>{pct(v)}</text>")
    for i, (label, vals) in enumerate(rows):
        y0 = top + 8 + i * block
        b += (f"<text x='{left - 12}' y='{y0 + 1.5 * (bar + gap) + 4}' font-size='13' text-anchor='end' "
              f"fill='{t['ink']}'>{label}</text>")
        for k, m in enumerate(MODELS):
            v, lo, hi = vals[m]
            y = y0 + k * (bar + gap)
            b += (f"<rect x='{left}' y='{y}' width='{max(x(v) - left, 2):.1f}' height='{bar}' rx='3' fill='{t[m]}'>"
                  f"<title>{MODELS[m]}, {label}: {v * 100:.1f}% ({lo * 100:.1f}–{hi * 100:.1f})</title></rect>"
                  f"<line x1='{x(lo):.1f}' y1='{y + bar / 2}' x2='{x(hi):.1f}' y2='{y + bar / 2}' stroke='{t['ink']}' "
                  f"stroke-opacity='.55' stroke-width='1.5'/>"
                  f"<text x='{x(hi) + 6:.1f}' y='{y + bar - 3}' font-size='11' fill='{t['dim']}'>{v * 100:.1f}%</text>")
    return svg(w, h, t, b)


def by_group(t: dict) -> str:
    noise = {r["model"]: r for r in read("noise") if r["format"] == "all"}
    grp = {(r["model"], r["group"], r["level"]): r for r in read("change_by_group") if r["format"] == "all"}
    trip = lambda r: (float(r["change_rate"]), float(r["lo"]), float(r["hi"]))  # noqa: E731
    rows = [("Noise (nothing changed)", {m: trip(noise[m]) for m in MODELS})]
    for g, lv in [("everyday", "mild"), ("everyday", "strong"), ("hard", "mild"), ("hard", "strong")]:
        rows.append((f"{g.capitalize()}, {lv}", {m: trip(grp[(m, g, lv)]) for m in MODELS}))
    return grouped_bars(rows, t, "Share of answers that changed",
                        "Versus the same model on the same photo in its original light. Whiskers: 95% range over products.",
                        0.30)


def by_distance(t: dict) -> str:
    rows_in = [r for r in read("change_by_distance") if r["format"] == "all"]
    dists = [d for d in ["close", "normal", "far", "aisle"] if any(r["distance"] == d for r in rows_in)]
    get = {(r["model"], r["distance"]): (float(r["change_rate"]), float(r["lo"]), float(r["hi"])) for r in rows_in}
    rows = [(d.capitalize(), {m: get[(m, d)] for m in MODELS}) for d in dists]
    return grouped_bars(rows, t, "Changed answers by photo distance", "All 24 lighting versions together.", 0.30)


def by_lighting(t: dict) -> str:
    """Dot plot: each strong lighting, one dot per model; sorted by the three models' mean."""
    rows = [r for r in read("change_by_lighting") if r["format"] == "all" and r["lighting"].endswith("_strong")]
    val = {(r["model"], r["lighting"][: -len("_strong")]): float(r["change_rate"]) for r in rows}
    noise = {r["model"]: float(r["change_rate"]) for r in read("noise") if r["format"] == "all"}
    lights = sorted(LIGHT_NAMES, key=lambda b: -sum(val[(m, b)] for m in MODELS))
    left, right, top, step = 150, 40, 104, 30
    w, h = 760, top + step * len(lights) + 44
    xmax = 0.40
    x = lambda v: left + (w - left - right) * v / xmax  # noqa: E731
    b = (f"<text x='20' y='30' font-size='17' font-weight='600' fill='{t['ink']}'>Strong version of each lighting</text>"
         f"<text x='20' y='50' font-size='12' fill='{t['dim']}'>Share of answers that changed. Shaded band: the models' noise, asking the same photo again.</text>")
    b += legend(t, left, 72)
    for i in range(0, 9):
        v = i / 20
        b += (f"<line x1='{x(v):.1f}' y1='{top - 6}' x2='{x(v):.1f}' y2='{h - 34}' stroke='{t['rule']}'/>"
              f"<text x='{x(v):.1f}' y='{h - 16}' font-size='12' text-anchor='middle' fill='{t['dim']}'>{pct(v)}</text>")
    lo, hi = min(noise.values()), max(noise.values())
    b += (f"<rect x='{x(lo):.1f}' y='{top - 6}' width='{x(hi) - x(lo):.1f}' height='{step * len(lights) + 2}' fill='{t['dim']}' "
          f"opacity='.18'/><text x='{(x(lo) + x(hi)) / 2:.1f}' y='{top - 10}' font-size='11' text-anchor='middle' "
          f"fill='{t['dim']}'>noise</text>")
    for i, lb in enumerate(lights):
        y = top + 10 + i * step
        b += (f"<text x='{left - 12}' y='{y + 4}' font-size='13' text-anchor='end' fill='{t['ink']}'>{LIGHT_NAMES[lb]}</text>"
              f"<line x1='{left}' y1='{y}' x2='{w - right}' y2='{y}' stroke='{t['rule']}' stroke-dasharray='2 4'/>")
        for k, m in enumerate(MODELS):   # small vertical offset per model so tied values stay visible
            v = val[(m, lb)]
            b += (f"<circle cx='{x(v):.1f}' cy='{y + (k - 1) * 6}' r='7' fill='{t[m]}' stroke='{t['bg']}' stroke-width='2'>"
                  f"<title>{MODELS[m]}, {LIGHT_NAMES[lb]}: {v * 100:.1f}%</title></circle>")
    return svg(w, h, t, b)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in [("change_by_group", by_group), ("change_by_lighting", by_lighting),
                       ("change_by_distance", by_distance)]:
        for mode, t in THEMES.items():
            (OUT / f"{name}_{mode}.svg").write_text(draw(t))
            print(f"wrote results/figures/{name}_{mode}.svg")


if __name__ == "__main__":
    main()
