"""Body-type silhouettes built from primitives.

A body type is data (alchemy/bodytypes/*.json): `base` parts fix the body plan,
`slots` are the places an ingredient can go. Each slot has an `anchor` (the
default shape of that part) and an `envelope` (the room the part may grow into
once an ingredient changes it). The same primitives render to a raster
silhouette, per-slot default masks and an SVG diagram.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
SS = 2  # supersampling factor for anti-aliased edges

BASE_COLORS = {"body": "#cfc6b8", "head": "#bdb3a4", "ears": "#a89d8d", "legs": "#958a7b"}
SLOT_COLORS = {"horn": "#c8862b", "back": "#4f9a56", "tail": "#b0569a"}


def load_bodytype(body_id: str) -> dict:
    return json.loads((ROOT / "bodytypes" / f"{body_id}.json").read_text(encoding="utf-8"))


def _ellipse_points(shape: dict, n: int = 96) -> list[tuple[float, float]]:
    cx, cy = shape["c"]
    rx, ry = shape["r"]
    a = math.radians(shape.get("rot", 0))
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return pts


def draw_shapes(shapes: list[dict], size: tuple[int, int]) -> Image.Image:
    """Rasterise primitives to an 8-bit coverage mask (255 = inside)."""
    w, h = size
    im = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(im)
    for s in shapes:
        if s["t"] == "ellipse":
            d.polygon([(x * SS, y * SS) for x, y in _ellipse_points(s)], fill=255)
        elif s["t"] == "poly":
            d.polygon([(x * SS, y * SS) for x, y in s["pts"]], fill=255)
        elif s["t"] == "capsule":
            pts = [(x * SS, y * SS) for x, y in s["pts"]]
            r = s["w"] * SS / 2
            d.line(pts, fill=255, width=int(s["w"] * SS), joint="curve")
            for x, y in pts:
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        else:
            raise ValueError(f"unknown primitive {s['t']}")
    return im.resize((w, h), Image.LANCZOS)


def part_masks(body: dict) -> dict[str, Image.Image]:
    """Coverage mask per base part and per slot anchor."""
    size = tuple(body["canvas"])
    out = {name: draw_shapes(part["shapes"], size) for name, part in body["base"].items()}
    out.update({name: draw_shapes(slot["anchor"], size) for name, slot in body["slots"].items()})
    return out


def silhouette(body: dict) -> Image.Image:
    """Union of every part: the plain silhouette, 255 = creature."""
    size = tuple(body["canvas"])
    shapes = [s for p in body["base"].values() for s in p["shapes"]]
    shapes += [s for sl in body["slots"].values() for s in sl["anchor"]]
    return draw_shapes(shapes, size)


def protected(body: dict, slot: str) -> Image.Image:
    """Parts an edit of `slot` must not repaint: head, ears and the other slots' anchors."""
    size = tuple(body["canvas"])
    shapes = [s for name in ("head", "ears") for s in body["base"][name]["shapes"]]
    shapes += [s for name, sl in body["slots"].items() if name != slot for s in sl["anchor"]]
    return draw_shapes(shapes, size)


def slot_mask(body: dict, slot: str, protect: bool = True) -> Image.Image:
    """Default edit mask of a slot: anchor plus growth envelope, 255 = editable.

    With `protect`, the head, ears and other slots are cut out (with a small
    safety rim) so an edit of this slot cannot reach them.
    """
    size = tuple(body["canvas"])
    sl = body["slots"][slot]
    mask = draw_shapes(sl["anchor"] + sl["envelope"], size)
    if protect:
        keep = protected(body, slot).point(lambda v: 255 if v >= 128 else 0)
        for _ in range(2):
            keep = keep.filter(ImageFilter.MaxFilter(9))
        mask = ImageChops.subtract(mask, keep)
    return mask


def guide_image(body: dict, bg=(251, 246, 234), fg=(150, 140, 128)) -> Image.Image:
    """Flat silhouette on the paper colour, used as the shape guide for generation."""
    sil = silhouette(body)
    im = Image.new("RGB", sil.size, bg)
    im.paste(Image.new("RGB", sil.size, fg), (0, 0), sil)
    return im


def _svg_shape(s: dict, **attrs) -> str:
    a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    if s["t"] == "ellipse":
        cx, cy = s["c"]
        rx, ry = s["r"]
        return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({s.get("rot", 0)} {cx} {cy})" {a}/>'
    if s["t"] == "poly":
        return f'<polygon points="{" ".join(f"{x},{y}" for x, y in s["pts"])}" {a}/>'
    pts = " ".join(f"{x},{y}" for x, y in s["pts"])
    stroke = attrs.get("fill", "#000")
    extra = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items() if k not in ("fill", "stroke", "stroke_width", "stroke_dasharray"))
    return (f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="{s["w"]}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')


def diagram_svg(body: dict, labels: dict[str, tuple[int, int]] | None = None) -> str:
    """SVG diagram: grey base parts, coloured slot anchors, dashed growth envelopes."""
    w, h = body["canvas"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="{body["name_ko"]} 실루엣 분할 도식">']
    for name in ("legs", "body", "ears", "head"):
        for s in body["base"][name]["shapes"]:
            out.append(_svg_shape(s, fill=BASE_COLORS[name]))
    for name, slot in body["slots"].items():
        c = SLOT_COLORS[name]
        for s in slot["envelope"]:
            if s["t"] == "capsule":
                continue
            out.append(_svg_shape(s, fill=c, fill_opacity="0.13", stroke=c, stroke_width="4", stroke_dasharray="14 10"))
        for s in slot["anchor"]:
            out.append(_svg_shape(s, fill=c))
    for name, (x, y) in (labels or {}).items():
        part = body["slots"].get(name) or body["base"][name]
        slot = name in body["slots"]
        fill = SLOT_COLORS[name] if slot else "#6b6156"
        out.append(f'<text x="{x}" y="{y}" font-size="40" font-weight="{700 if slot else 500}" '
                   f'fill="{fill}" font-family="sans-serif">{part["label_ko"]}</text>')
    out.append("</svg>")
    return "\n".join(out)
