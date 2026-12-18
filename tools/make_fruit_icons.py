"""Icons for fruits added after the first sheet: one image request for a sheet of six, cut into assets/island/fruit_<id>.png.

  python tools/make_fruit_icons.py draw   (one paid request)   |   python tools/make_fruit_icons.py cut   (free)
"""
import json, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alchemy import atlas, imageapi, prompt

OUT = Path(__file__).resolve().parents[1] / "assets" / "island"
ICON = {
    "wreath_ribbon": "one plump bow tied from red satin ribbon with a thin gold edge, two rounded loops, a round knot and two short swallow-tail ends",
    "star_ornament": "one chunky five-pointed pale-gold star ornament, each arm folded down the middle (one half lighter, one half darker), with a tiny loop on its top point",
    "pearl": "one round milky-white pearl with a broad soft cream highlight, sitting in a tiny open pale shell cup",
    "snow_crystal": "one flat white six-armed snow crystal, thick arms each ending in a small round droplet, pale blue shadows",
    "red_mushroom": "one small toadstool with a round bright red cap with white dots and a short plump cream stem",
    "castle_bell": "one small round peach-gold metal bell with a flared lip, a ring loop handle on top and a small round clapper showing",
}
SHEET = {"size": [1536, 1024], "cells": {}}
for i, f in enumerate(ICON):
    x, y = 90 + (i % 3) * 480, 70 + (i // 3) * 480
    SHEET["cells"][f] = {"box": [x, y, x + 400, y + 400], "shape": "ellipse"}
ASK = ("TASK\nA sheet of six separate game item pictures on a flat background. The attached image is the layout: paint each item "
       "inside its grey area, replacing the grey completely. Items never touch each other.\n"
       "Top row left to right, then bottom row: " + " ".join(f"{i}. {t}." for i, t in enumerate(ICON.values(), 1)) +
       " Each item is centred in its area and fills most of it, drawn as a single collectible fruit icon seen from the front.\n\n"
       "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
       "no labels, no frames, no outlines around the areas.\n\n"
       f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")

if __name__ == "__main__":
    if "draw" in sys.argv:
        raw, meta = imageapi.edit(ASK, atlas.layout_guide(SHEET), size="1536x1024", quality="medium")
        raw = raw.resize((1536, 1024), Image.LANCZOS) if raw.size != (1536, 1024) else raw
        raw.save(OUT / "fruits2_raw.png"); (OUT / "fruits2_prompt.txt").write_text(ASK, encoding="utf-8")
        (OUT / "fruits2_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    parts, report = atlas.cut(atlas.key_alpha(Image.open(OUT / "fruits2_raw.png"), lo=50.0, hi=120.0), SHEET, min_px=400)
    for name, im in parts.items():
        im.thumbnail((220, 220), Image.LANCZOS); im.save(OUT / f"fruit_{name}.png")
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))
