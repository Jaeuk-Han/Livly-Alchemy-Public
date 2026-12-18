"""The workshop card's title band: our own "MIXTERIN" lettering on a teal arch, drawn in one image API call.

  python tools/make_title_art.py          draw (paid: one call), key, cut into app/ui/title_mixterin.png
  python tools/make_title_art.py recut    cut the stored sheet again (no call)

The collection cards in the game carry a tall condensed title on a coloured band; this is the same kind of band with
our potion's name, lettered from a description (no game lettering is given to the model)."""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alchemy import atlas, imageapi  # noqa: E402

OUT = ROOT / "app" / "ui"
RAW = ROOT / "out" / "title_mixterin_raw.png"
# The band's outline is ours and exact: straight top, a round bite out of each upper corner, a circular arch underneath.
# Proportions were read off a collection card in the game (band width 1): ends .35 tall, middle .17, bite radius .105.
BW, X0, Y0 = 1400, 68, 230
END, MID, BITE = round(BW * .35), round(BW * .17), round(BW * .105)


# On the card the band sits inside the frame (app/workshop.html, #mixcard): 350px wide, frame band 9px + gold line 3px,
# corner bite 47px round the frame's outer corner. In this picture's pixels (x4) the bite that the frame draws over the band is
# a circle 48px outside the band's own corner with radius 236: cutting the band on that circle (6px under the frame's edge) makes its inner gold line
# run concentric with the frame's turn instead of crossing it.
FIT_OFF, FIT_R = 48, 230


def band_mask(fit=False) -> Image.Image:
    from PIL import ImageDraw
    m = Image.new("L", (1536, 1024), 0); d = ImageDraw.Draw(m)
    d.rectangle([X0, Y0, X0 + BW, Y0 + END], fill=255)
    sag, half = END - MID, BW / 2; r = (half * half + sag * sag) / (2 * sag); cx, cy = X0 + half, Y0 + MID + r
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)                                   # the arch underneath
    for x in (X0, X0 + BW):
        if fit: c = x + (FIT_OFF if x > X0 else -FIT_OFF); d.ellipse([c - FIT_R, Y0 - FIT_OFF - FIT_R, c + FIT_R, Y0 - FIT_OFF + FIT_R], fill=0)
        else: d.ellipse([x - BITE, Y0 - BITE, x + BITE, Y0 + BITE], fill=0)               # the bites (the shape the model was shown)
    return m


ASK = ("TASK\nLettering for the title band of a vintage apothecary trading card. The attached image shows the band as a grey "
       "shape on magenta: a straight top, a round bite out of each upper corner, and a deep round arch cut out underneath, so "
       "the band is tall at both ends and less than half as tall in the middle. Fill the grey shape with flat deep green "
       "(#1f6b47) and letter one word on it. Do not change the shape.\n\n"
       "THE LETTERING: the single word MIXTERIN in capital letters, spelled exactly M-I-X-T-E-R-I-N, eight letters, once. "
       "Condensed geometric sans-serif block capitals in an art-deco poster style: squared corners, no serifs, no flares, no "
       "curls. BOLD BUT NOT FAT: every stroke is about one twentieth of the band's width, clearly thinner than the gaps inside "
       "the letters, so M, X, E and R keep open, airy counters. Flat antique gold (#e2c477), no outline, no shading, no 3D. "
       "The letters fill the band: every letter's foot ends on the arch, a small even margin above the cut-out, so the letters "
       "get steadily shorter towards the middle (the two middle letters are less than half as tall as the first and the last) "
       "and the row of feet draws the same round arch. The tops run along the straight top edge, except the first and the last "
       "letter, whose tops start just below the bites. Even spacing; the word runs from end to end with a small margin.\n\n"
       "RULES\nFlat vector-like shapes, crisp edges, only green and gold. No border line, no star, no emblem, no extra words, "
       "no texture, no shadow. Everything outside the grey shape stays flat pure magenta (#FF00FF).")


def cut():
    from PIL import ImageChops, ImageFilter
    mask = band_mask(fit=True); raw = Image.open(RAW).convert("RGB")
    out = Image.new("RGB", raw.size, (31, 107, 71)); out.paste(raw, (0, 0), mask.filter(ImageFilter.MinFilter(9)))     # the model's edge never shows
    r0, _, b0 = out.split(); gold = ImageChops.subtract(r0, b0).point(lambda v: max(0, min(255, (v - 45) * 5)))         # how much of a pixel is lettering
    out = Image.composite(out, Image.new("RGB", raw.size, (31, 107, 71)), gold)                                         # the band itself is one flat colour, the same as the card's frame
    inner = mask.filter(ImageFilter.MinFilter(25))                  # the gold line sits 12px in and is 8px wide: it must survive being shown at a quarter of this size
    out.paste((31, 107, 71), (0, 0), ImageChops.invert(inner.filter(ImageFilter.MinFilter(29)).filter(ImageFilter.GaussianBlur(.8))))   # letters stop short of the line
    # a second contour around the lettering, as on the game's cards: letter, a band-coloured gap, then a thin gold line that follows the letters
    if "outline" in sys.argv:           # kept as an option: `recut outline` writes title_mixterin_outlined.png
      r, g, bl = out.split(); letters = ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 * (v > 170)), g.point(lambda v: 255 * (v > 140))), bl.point(lambda v: 255 * (v < 170)))
      ring = ImageChops.subtract(letters.filter(ImageFilter.MaxFilter(21)), letters.filter(ImageFilter.MaxFilter(13)))
      out.paste((217, 182, 92), (0, 0), ImageChops.multiply(ring, inner.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(.8)))
    line = ImageChops.subtract(inner, inner.filter(ImageFilter.MinFilter(17)))
    out.paste((217, 182, 92), (0, 0), line.filter(ImageFilter.GaussianBlur(.8)))                                         # a thin gold line just inside the outline
    out = out.convert("RGBA"); out.putalpha(mask.filter(ImageFilter.GaussianBlur(.8)))
    out.crop((X0, Y0, X0 + BW, Y0 + END)).save(OUT / ("title_mixterin_outlined.png" if "outline" in sys.argv else "title_mixterin.png")); print((BW, END))


def title(draw=True):
    if draw:
        RAW.parent.mkdir(exist_ok=True)
        guide = Image.new("RGB", (1536, 1024), (255, 0, 255)); guide.paste((150, 150, 150), (0, 0), band_mask())
        raw, meta = imageapi.edit(ASK, guide, size="1536x1024", quality="high", model="gpt-image-2.6-sunburst")
        raw.resize((1536, 1024), Image.LANCZOS).save(RAW); print("api_seconds", meta.get("api_seconds"))
    cut()


# ---- the stage's tool icons (one more call): `python tools/make_title_art.py icons [recut]`
ICONS = {"size": [1024, 1024], "cells": {n: {"box": [40 + (i % 2) * 492, 40 + (i // 2) * 492, 492 + (i % 2) * 492, 492 + (i // 2) * 492]}
                                         for i, n in enumerate(["brush", "eraser", "clear", "undo"])}}
ICON_ASK = ("TASK\nFour separate flat icons for round tool buttons of a cosy pastel pet game, one in each grey area of the attached "
            "layout, replacing the grey completely. Icons never touch each other.\n\n"
            "TOP LEFT: a paint brush, drawn diagonally, bristles at the lower left.\n"
            "TOP RIGHT: a block eraser, drawn diagonally, with a short rubbed line under it.\n"
            "BOTTOM LEFT: a dashed rounded square (a selection marquee) with a small X in its middle.\n"
            "BOTTOM RIGHT: an undo arrow: a thick arrow curving back to the left in a three-quarter loop.\n\n"
            "STYLE\nEach icon is one simple glyph in a single flat antique gold-brown (#9a7632): bold rounded strokes of even "
            "weight, soft rounded ends, friendly and slightly chubby, readable at 20 pixels. No outline around the icon, no "
            "circle or button behind it, no shading, no second colour, no text.\n\n"
            "RULES\nEverything else is one flat pure magenta (#FF00FF).")


def icons(draw=True):
    raw_p = ROOT / "out" / "tool_icons_raw.png"
    if draw:
        raw, meta = imageapi.edit(ICON_ASK, atlas.layout_guide(ICONS), size="1024x1024", quality="medium", model="gpt-image-2.6-flare")
        raw.resize(tuple(ICONS["size"]), Image.LANCZOS).save(raw_p); print("api_seconds", meta.get("api_seconds"))
    parts, report = atlas.cut(atlas.key_alpha(Image.open(raw_p), lo=50.0, hi=120.0), ICONS, min_px=200)
    for n, im in parts.items():
        side = max(im.size); sq = Image.new("RGBA", (side, side), (0, 0, 0, 0)); sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        sq.resize((96, 96), Image.LANCZOS).save(OUT / f"tool_{n}.png")
    print({n: im.size for n, im in parts.items()}, report.get("empty_cells"))


if __name__ == "__main__" and "icons" in sys.argv:
    icons("recut" not in sys.argv)
elif __name__ == "__main__":
    title("recut" not in sys.argv)
