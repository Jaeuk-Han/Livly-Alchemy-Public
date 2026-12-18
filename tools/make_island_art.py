"""The island mock's pictures: one tree and one tray icon per fruit, drawn in one image API call.

  python tools/make_island_art.py          draw (paid: one call), key, cut into assets/island/
  python tools/make_island_art.py recut    cut the stored sheet again (no call)
  python tools/make_island_art.py garden   draw the plain tree and the garden plants (paid: one call); `garden recut` cuts again
  python tools/make_island_art.py props    draw the house, the signpost, the fence and the rim grass (paid: one call); `props recut` cuts again

The tree is our own drawing of the game's 桔梗和傘の木 (도라지꽃 우산 나무, 임시 번역), which bears the white
balloon-flower fruit (research/livly_game/06_harvest_and_potion_ui.md). Icons are what the tray, the slots and
the harvest popup show for each fruit."""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alchemy import atlas, imageapi, prompt  # noqa: E402

OUT = ROOT / "assets" / "island"
FRUITS = ["white_bellflower", "cat_grass", "seashell", "grass_seed", "wildflower_seed", "dry_twig"]
ICON = {
    "white_bellflower": "one white balloon-flower blossom seen from the front: a five-pointed star-shaped bloom, white with a faint blue-violet blush at the petal tips and a few pale stamens, on a very short green stub",
    "cat_grass": "one round green seed pod with a small tuft of three thin cat-grass blades sprouting from its top",
    "seashell": "one small scallop seashell, pearl white with a shell-pink rim, ribbed, seen from the front",
    "grass_seed": "three plump pale-green grass seeds held together in a tiny cluster with one short blade",
    "wildflower_seed": "one small paper seed pod, half open, with a tiny pink five-petal blossom peeking out",
    "dry_twig": "one short dry leafless twig, forking once, with a pale snapped end",
}
SHEET = {"size": [1536, 1024], "cells": {"tree": {"box": [20, 20, 760, 1004]}}}
for i, f in enumerate(FRUITS):
    x, y = 790 + (i % 3) * 245, 60 + (i // 3) * 480
    SHEET["cells"][f] = {"box": [x, y, x + 230, y + 400], "shape": "ellipse"}

ASK = ("TASK\nA sheet of separate game item pictures on a flat background. The attached image is the layout: paint each item "
       "inside its grey area, replacing the grey completely. Items never touch each other.\n\n"
       "LEFT, LARGE: a small fantasy tree for a floating-island garden game. Its crown is an open red Japanese paper "
       "parasol (wagasa) seen slightly from below and the side, with visible ribs; white and pale blue-violet balloon "
       "flowers (five-pointed star blossoms) grow all over the top of the parasol and hang down from its rim on short "
       "stems, and two narrow strips of pale cloth hang from the rim. The trunk is the parasol's bamboo handle, thickened "
       "like a young tree trunk with a few roots at the foot. No ground, no pot.\n"
       "RIGHT, SMALL (top row left to right, then bottom row): " +
       " ".join(f"{i}. {ICON[f]}." for i, f in enumerate(FRUITS, 1)) +
       " Each small item is centred in its area and fills most of it, drawn as a single collectible fruit icon.\n\n"
       "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
       "no labels, no frames, no outlines around the areas.\n\n"
       f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")


# The island garden: an ordinary leafy tree in the middle and a few plants around it (one more call: `garden`).
GARDEN = {"size": [1536, 1024], "cells": {"tree_plain": {"box": [20, 20, 800, 1004]}}}
PLANTS = {
    "bed_purple": "a low clump of dusky purple five-petal flowers with dark leaves, about seven blossoms",
    "bed_white": "a low clump of creamy white flowers with yellow centres and green leaves, about seven blossoms",
    "bed_orange": "a low mound of round green leaves dotted with small orange and yellow flowers",
    "tuft": "one small tuft of bright green grass blades",
    "clover": "a tiny patch of three clover leaves and one curled sprout",
    "fern": "one small young fern with two unrolling fronds",
}
for i, f in enumerate(PLANTS):
    x, y = 830 + (i % 2) * 350, 30 + (i // 2) * 330
    GARDEN["cells"][f] = {"box": [x, y, x + 330, y + 300], "shape": "ellipse"}
GARDEN_ASK = ("TASK\nA sheet of separate game item pictures on a flat background. The attached image is the layout: paint each item "
              "inside its grey area, replacing the grey completely. Items never touch each other.\n\n"
              "LEFT, LARGE: one ordinary friendly garden tree for a small floating-island game: a big, round, bushy crown of "
              "fresh yellow-green leaves built from soft scalloped clumps (lighter on top, deeper green underneath), on a short, "
              "thick, warm brown trunk that widens into a few roots at the foot. No fruit, no flowers, no ground, no pot.\n"
              "RIGHT, SMALL (two columns, three rows, left to right then down): " +
              " ".join(f"{i}. {d}." for i, d in enumerate(PLANTS.values(), 1)) +
              " Each small item is centred in its area, seen slightly from above as it would sit on a lawn.\n\n"
              "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
              "no labels, no frames, no outlines around the areas. Use no magenta or pink-purple inside the items.\n\n"
              f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")


def garden(draw=True):
    if draw:
        raw, meta = imageapi.edit(GARDEN_ASK, atlas.layout_guide(GARDEN), size="1536x1024", quality="medium", model="gpt-image-2.6-flare")
        raw.resize(tuple(GARDEN["size"]), Image.LANCZOS).save(OUT / "garden_raw.png")
        (OUT / "garden_prompt.txt").write_text(GARDEN_ASK, encoding="utf-8"); print("api_seconds", meta.get("api_seconds"))
    parts, report = atlas.cut(atlas.key_alpha(Image.open(OUT / "garden_raw.png"), lo=50.0, hi=120.0), GARDEN, min_px=300)
    for name, im in parts.items():
        im.save(OUT / (name if name.startswith("tree") else "plant_" + name).__add__(".png"))
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))


# What stands on the island besides the tree: a little house for the Livly, a signpost, a fence, and the grass that hangs
# over the island's rim (one more call: `props`). The garden sheet goes along as the picture of the style.
PROPS = {"size": [1536, 1024], "cells": {
    "hut": {"box": [40, 40, 720, 720]}, "sign": {"box": [780, 40, 1120, 560]}, "fence": {"box": [1170, 60, 1500, 440]},
    "sprout_a": {"box": [1150, 500, 1320, 700], "shape": "ellipse"}, "sprout_b": {"box": [1340, 500, 1500, 700], "shape": "ellipse"},
    "fringe": {"box": [40, 780, 1500, 990]}}}
PROPS_ASK = ("TASK\nA sheet of separate game item pictures on a flat background, for a small floating-island garden game. The first "
             "attached image shows the style and colours of the garden these items join: match it exactly. The second attached "
             "image is the layout: paint each item inside its grey area, replacing the grey completely. Items never touch each other.\n\n"
             "TOP LEFT, LARGE: a tiny pet house of pale planed wood, seen three-quarters from the front left and slightly from "
             "above: plank walls with a faint wood grain, one arched open doorway with a dark inside, one small square window on "
             "the side wall, and a pitched roof of rounded moss-green shingles with a little overhang. Friendly and simple, no "
             "chimney, no name plate, no ground.\n"
             "TOP MIDDLE: a wooden signpost: one plain warm-brown board with softly notched ends and three short wavy carved lines "
             "that are not letters, nailed a little crooked on a single slanted post, with two small leaves at its foot.\n"
             "TOP RIGHT: a short piece of low picket fence, three pointed warm-brown boards on one rail, seen at a slight angle.\n"
             "RIGHT, TWO SMALL: 1. a small sprout of three rounded bright green leaves. 2. a small clump of four short grass blades.\n"
             "BOTTOM, VERY WIDE: a long horizontal fringe of lawn that hangs over the rim of a round island: a row of about fourteen "
             "soft rounded grass tufts and small leaf sprouts of different sizes side by side, bright yellow-green on top and deeper "
             "green below, their bottoms uneven like moss drooping over an edge. The strip is flat along its top and fills the "
             "whole width of its area.\n\n"
             "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
             "no letters, no labels, no frames, no outlines around the areas. Use no magenta or pink-purple inside the items.\n\n"
             f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")


def props(draw=True):
    if draw:
        raw, meta = imageapi.edit(PROPS_ASK, [Image.open(OUT / "garden_raw.png").convert("RGB"), atlas.layout_guide(PROPS)], size="1536x1024", quality="medium", model="gpt-image-2.6-flare")
        raw.resize(tuple(PROPS["size"]), Image.LANCZOS).save(OUT / "props_raw.png")
        (OUT / "props_prompt.txt").write_text(PROPS_ASK, encoding="utf-8"); print("api_seconds", meta.get("api_seconds"))
    parts, report = atlas.cut(atlas.key_alpha(Image.open(OUT / "props_raw.png"), lo=50.0, hi=120.0), PROPS, min_px=300)
    for name, im in parts.items():
        im.save(OUT / f"prop_{name}.png")
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))


def cut():
    raw = Image.open(OUT / "sheet_raw.png")
    parts, report = atlas.cut(atlas.key_alpha(raw, lo=50.0, hi=120.0), SHEET, min_px=400)
    for name, im in parts.items():
        im.save(OUT / (("tree_" if name == "tree" else "fruit_") + ("bellflower_wagasa" if name == "tree" else name) + ".png"))
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "props" in sys.argv:
        props("recut" not in sys.argv); sys.exit()
    if "garden" in sys.argv:
        garden("recut" not in sys.argv); sys.exit()
    if "recut" not in sys.argv:
        raw, meta = imageapi.edit(ASK, atlas.layout_guide(SHEET), size="1536x1024", quality="medium", model="gpt-image-2.6-flare")
        raw = raw.resize(tuple(SHEET["size"]), Image.LANCZOS)
        raw.save(OUT / "sheet_raw.png")
        (OUT / "prompt.txt").write_text(ASK, encoding="utf-8"); (OUT / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print("api_seconds", meta.get("api_seconds"))
    cut()
