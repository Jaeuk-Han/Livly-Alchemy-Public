"""The player's avatar and the workshop props, as separate parts, drawn in one image API call.

  python tools/make_avatar_art.py REF.jpg     draw (paid: one call), key, cut into assets/avatar/
  python tools/make_avatar_art.py recut       cut the stored sheet again (no call)
  python tools/make_avatar_art.py body        draw the body (no sleeves) and the arm again from the stored sheet (paid: one call)

REF is a screenshot of the player's own avatar (dress-up screen); it is read for the outfit only and is not stored
in the repository. Parts: head, body (torso and legs, no arms), one arm, and the props the cutscene needs
(ladle, cauldron, flask). The island and the cutscene pose them: the arm turns at the shoulder."""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alchemy import atlas, imageapi, prompt  # noqa: E402

OUT = ROOT / "assets" / "avatar"
SHEET = {"size": [1536, 1024], "cells": {
    "head": {"box": [30, 30, 500, 520], "shape": "ellipse"},
    "body": {"box": [60, 540, 420, 1004]},
    "arm": {"box": [520, 560, 640, 990]},
    "ladle": {"box": [700, 520, 800, 1000]},
    "cauldron": {"box": [860, 440, 1500, 1000], "shape": "ellipse"},
    "flask": {"box": [640, 40, 860, 400]},
    "flask_empty": {"box": [960, 40, 1180, 400]},
}}
ASK = ("TASK\nA sheet of separate cut-out parts on a flat background, for a paper-puppet animation. The second attached image "
       "is the layout: paint each part inside its grey area, replacing the grey completely. Parts never touch each other. "
       "The first attached image shows the character: a small chibi avatar with a big head (dark navy hair with golden tips, "
       "a crown of moss, small leaves, tiny flowers and pale teal crystals, sleepy grey eyes, rosy skin), a white long-sleeved "
       "shirt with thin grey stripes, black track trousers with a yellow side stripe and brown shoes. Keep that outfit and "
       "those colours, but draw the character turned three-quarters towards the RIGHT.\n\n"
       "PARTS\n"
       "TOP LEFT, LARGE: the head alone with all its hair and the crown, no neck.\n"
       "BOTTOM LEFT: the body alone, standing: striped shirt torso with a short neck stub, trousers, shoes. NO head and NO arms "
       "(the shoulders end in plain striped cloth).\n"
       "NARROW, NEXT TO THE BODY: one arm alone, hanging straight down: striped sleeve from shoulder to wrist and a small rosy hand at the bottom.\n"
       "NARROW, NEXT TO THE ARM: one long wooden ladle, upright, handle at the top, small bowl at the bottom.\n"
       "BOTTOM RIGHT, LARGE: a low, wide, round alchemy cauldron of dark iron with a thick brass rim and three short feet, seen "
       "slightly from above so the round opening shows; the opening is filled with a calm, plain, pale cream liquid with no "
       "bubbles and no steam.\n"
       "TOP MIDDLE: one small round-bottomed glass potion flask with a cork, two thirds full of a plain pale cream liquid.\n"
       "TOP RIGHT: the same flask, empty.\n\n"
       "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
       "no labels, no frames, no outlines around the areas.\n\n"
       f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")


# The first sheet drew the sleeves on the body, so a raised arm left a sleeve hanging at its side. This draws the body and
# the arm again from the stored sheet (the character's own look), with the torso as an armless shape, and keeps the rest.
SHEET2 = {"size": [1536, 1024], "cells": {"body": {"box": [180, 30, 700, 994]}, "arm": {"box": [900, 150, 1080, 900]}}}
ASK2 = ("TASK\nTwo separate cut-out parts on a flat background, for a paper-puppet animation. The first attached image is the "
        "existing part sheet of this character: keep exactly its drawing style, colours, proportions and its three-quarter turn "
        "towards the RIGHT. The second attached image is the layout: paint each part inside its grey area, replacing the grey "
        "completely. The two parts never touch.\n\n"
        "PARTS\n"
        "LEFT, LARGE: the body alone, standing, redrawn WITHOUT ANY SLEEVES OR ARMS: the white shirt with thin grey stripes is a "
        "plain sleeveless torso, like a vest or a tailor's dummy. Its two sides run straight and smooth from the rounded shoulder "
        "down to the waist; nothing hangs, bulges or sticks out beside the torso, no sleeve stubs, no cuffs, no hands. A short "
        "neck stub on top. Below it the same black track trousers with the yellow side stripe and the brown shoes, as in the sheet. "
        "The stripes of the shirt run across the whole torso from edge to edge.\n"
        "RIGHT, NARROW: one arm alone, hanging straight down: the striped sleeve from a fully rounded shoulder cap at the top to "
        "the wrist, and a small rosy hand at the bottom. Same sleeve as in the sheet.\n\n"
        "RULES\nThe background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, no text, "
        "no labels, no frames, no outlines around the areas.\n\n"
        f"STYLE\n{prompt.style_block()}\n(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)")


def cut_body():
    """The body and the arm from the second sheet, at the size of the parts they replace (the pages place parts in the first sheet's pixels)."""
    first, _ = atlas.cut(atlas.key_alpha(Image.open(OUT / "sheet_raw.png"), lo=50.0, hi=120.0), SHEET, min_px=400)
    parts, _ = atlas.cut(atlas.key_alpha(Image.open(OUT / "sheet_body_raw.png"), lo=50.0, hi=120.0), SHEET2, min_px=400)
    for name, im in parts.items():
        h = first[name].height
        im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS).save(OUT / f"{name}.png")
    print({n: Image.open(OUT / f"{n}.png").size for n in parts})


def body_again():
    raw, meta = imageapi.edit(ASK2, [Image.open(OUT / "sheet_raw.png").convert("RGB"), atlas.layout_guide(SHEET2)], size="1536x1024", quality="medium", model="gpt-image-2.6-flare")
    raw.resize(tuple(SHEET2["size"]), Image.LANCZOS).save(OUT / "sheet_body_raw.png")
    (OUT / "prompt_body.txt").write_text(ASK2, encoding="utf-8"); (OUT / "meta_body.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("api_seconds", meta.get("api_seconds")); cut_body()


def cut():
    raw = Image.open(OUT / "sheet_raw.png")
    parts, report = atlas.cut(atlas.key_alpha(raw, lo=50.0, hi=120.0), SHEET, min_px=400)
    for name, im in parts.items():
        im.save(OUT / f"{name}.png")
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))
    if (OUT / "sheet_body_raw.png").exists():      # the body and the arm come from the second sheet
        cut_body()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "body":            # paid: one call
        body_again(); sys.exit(0)
    if sys.argv[1] != "recut":
        ref = Image.open(sys.argv[1]).convert("RGB")
        w, h = ref.size
        ref = ref.crop((int(w * .3), int(h * .18), int(w * .7), int(h * .51)))      # the avatar, without the screen around it
        raw, meta = imageapi.edit(ASK, [ref, atlas.layout_guide(SHEET)], size="1536x1024", quality="medium", model="gpt-image-2.6-flare")
        raw = raw.resize(tuple(SHEET["size"]), Image.LANCZOS)
        raw.save(OUT / "sheet_raw.png")
        (OUT / "prompt.txt").write_text(ASK, encoding="utf-8"); (OUT / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print("api_seconds", meta.get("api_seconds"))
    cut()
