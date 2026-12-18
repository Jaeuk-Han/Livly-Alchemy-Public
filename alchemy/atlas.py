"""Part atlas: a fixed sheet layout per archetype.

The generator paints every body part of one creature into its own cell of a
sheet with a flat key-colour background. Because the layout is fixed, cutting
the sheet gives the same named parts for every creature of the archetype, each
drawn whole (including what the assembled pose would hide), with its own alpha.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
KEY = (255, 0, 255)  # magenta: not used by coats or plants


def load_archetype(arch_id: str) -> dict:
    return json.loads((ROOT / "archetypes" / f"{arch_id}.json").read_text(encoding="utf-8"))


def layout_guide(sheet: dict) -> Image.Image:
    """Grey placeholder shape per cell on the key colour: tells the generator where each part goes."""
    w, h = sheet["size"]
    im = Image.new("RGB", (w, h), KEY)
    d = ImageDraw.Draw(im)
    for cell in sheet["cells"].values():
        x0, y0, x1, y1 = cell["box"]
        pad = 26
        box = [x0 + pad, y0 + pad, x1 - pad, y1 - pad]
        if cell.get("shape") == "ellipse":
            d.ellipse(box, fill=(150, 150, 150))
        else:
            d.rounded_rectangle(box, radius=min(box[2] - box[0], box[3] - box[1]) // 3, fill=(150, 150, 150))
    return im


def key_alpha(im: Image.Image, key=KEY, lo: float = 90.0, hi: float = 180.0) -> Image.Image:
    """RGBA from a key-colour sheet: alpha from the distance to the key colour, key spill removed."""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    k = np.array(key, np.float32)
    dist = np.sqrt(((a - k) ** 2).sum(axis=2))
    alpha = np.clip((dist - lo) / (hi - lo), 0, 1)
    # despill: a soft edge pixel is fg*alpha + key*(1-alpha); recover fg
    al = np.maximum(alpha, 1e-3)[..., None]
    fg = np.clip((a - k * (1 - al)) / al, 0, 255)
    fg = np.where(alpha[..., None] > 0.999, a, fg)
    # pull the edge in by a pixel: the outermost ring still carries key colour
    tight = np.asarray(Image.fromarray((alpha * 255).astype("uint8")).filter(ImageFilter.MinFilter(3))).astype(np.float32)
    out = np.dstack([fg, tight]).astype("uint8")
    return Image.fromarray(out, "RGBA")


def _components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """Connected components (8-neighbour) by flood fill; fine for a handful of big blobs."""
    lab = np.zeros(mask.shape, np.int32)
    n = 0
    h, w = mask.shape
    for y0, x0 in zip(*np.where(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for yy in (y - 1, y, y + 1):
                for xx in (x - 1, x, x + 1):
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
    return lab, n


def cut(sheet_rgba: Image.Image, sheet: dict, min_px: int = 400) -> tuple[dict[str, Image.Image], dict]:
    """Cut a keyed sheet into named parts. Each blob goes to the cell holding most of it.

    Returns ({part: tight RGBA crop}, report). The report lists blobs that straddle
    cells and cells that stayed empty, so a bad sheet is caught instead of used.
    """
    rgba = np.asarray(sheet_rgba)
    solid = rgba[..., 3] > 40
    small = np.asarray(Image.fromarray((solid * 255).astype("uint8")).resize(
        (rgba.shape[1] // 2, rgba.shape[0] // 2), Image.NEAREST)) > 0
    lab_s, n = _components(small)
    lab = np.asarray(Image.fromarray(lab_s.astype(np.int32), "I").resize((rgba.shape[1], rgba.shape[0]), Image.NEAREST))
    lab = np.where(solid, lab, 0)
    owner: dict[int, str] = {}
    report = {"blobs": [], "empty_cells": [], "straddling": []}
    for i in range(1, n + 1):
        m = lab == i
        px = int(m.sum())
        if px < min_px:
            continue
        ys, xs = np.where(m)
        best, share = None, 0.0
        for name, cell in sheet["cells"].items():
            x0, y0, x1, y1 = cell["box"]
            inside = int(((xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)).sum()) / px
            if inside > share:
                best, share = name, inside
        owner[i] = best
        report["blobs"].append({"cell": best, "pixels": px, "share_inside_cell": round(share, 3)})
        if share < 0.9:
            report["straddling"].append({"cell": best, "share_inside_cell": round(share, 3), "pixels": px})
    cells = sheet["cells"]
    if len(owner) == len(cells) and len(set(owner.values())) < len(cells):
        # The model drew the right number of islands but not inside the grey shapes. The request
        # fixes the reading order (rows, left to right), so match islands to cells by that order.
        mid = rgba.shape[0] / 2

        def reading(items):   # items: (key, cx, cy)
            return [k for k, _, _ in sorted(items, key=lambda it: (it[2] > mid, it[1]))]
        blobs = []
        for i in owner:
            ys, xs = np.where(lab == i)
            blobs.append((i, xs.mean(), ys.mean()))
        names = reading([(n, (c["box"][0] + c["box"][2]) / 2, (c["box"][1] + c["box"][3]) / 2) for n, c in cells.items()])
        owner = dict(zip(reading(blobs), names))
        report["assigned_by"] = "reading order"
        report["straddling"] = []
    parts = {}
    for name in sheet["cells"]:
        ids = [i for i, o in owner.items() if o == name]
        if not ids:
            report["empty_cells"].append(name)
            continue
        m = np.isin(lab, ids)
        ys, xs = np.where(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = rgba[y0:y1, x0:x1].copy()
        crop[..., 3] = np.where(m[y0:y1, x0:x1], crop[..., 3], 0)
        parts[name] = Image.fromarray(crop, "RGBA")
        report.setdefault("boxes", {})[name] = [int(x0), int(y0), int(x1), int(y1)]
    return parts, report
