"""Ingredient kits: the sprites one ingredient provides for one slot.

A kit is generated once per (ingredient, slot) and reused by every creature:
  horn kits   two whole antlers (replace the species' own antler sprites)
  back kits   a handful of small rooted pieces (tufts, stems) to plant on a surface
Each sprite is drawn alone on the key colour, so it has its own alpha and
nothing of the creature baked in.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import atlas, imageapi, prompt

ROOT = Path(__file__).resolve().parents[1]
KITS = ROOT / "assets" / "kits"

LAYOUTS = {
    "horn": {"size": [1024, 1024], "cells": {
        "antler_near": {"box": [30, 60, 500, 960]},
        "antler_far": {"box": [524, 60, 994, 960]}}},
    "back": {"size": [1024, 1024], "cells": {
        f"piece_{i}": {"box": [30 + (i % 3) * 325, 40 + (i // 3) * 490, 30 + (i % 3) * 325 + 300, 40 + (i // 3) * 490 + 450]}
        for i in range(6)}},
}
# Pieces by how they attach (see `attach` in materials.json). "back" is the standing kit under its first name.
GROUP = {"stand": "back", "lie": "lie", "hang": "hang"}
LAYOUTS["lie"] = {"size": [1024, 1024], "cells": {
    f"lie_{i}": {"box": [30 + (i % 2) * 490, 30 + (i // 2) * 330, 30 + (i % 2) * 490 + 460, 30 + (i // 2) * 330 + 300]}
    for i in range(6)}}
LAYOUTS["hang"] = {"size": [1024, 1024], "cells": {
    f"hang_{i}": {"box": [30 + (i % 3) * 325, 40 + (i // 3) * 490, 30 + (i % 3) * 325 + 300, 40 + (i // 3) * 490 + 450]}
    for i in range(6)}}

ASK = {
    "horn": ("Two separate antlers for a cut-out animation rig, one in each grey area. "
             "LEFT: the antler on the viewer's side, its base at the bottom-left, sweeping up and to the right. "
             "RIGHT: its partner for the far side, base at the bottom-right, sweeping up and to the left, "
             "a little smaller. Each antler is one connected piece with a clean flat base. "
             "What they are made of: {what}."),
    "back": ("Six separate small pieces to be planted on a creature's back, one in each grey area, "
             "each a different variation. Every piece stands upright and is rooted at the bottom centre "
             "of its area, with a flat bottom edge where it will sink into fur. No soil, no fur, no ground. "
             "Each piece is ONE unit of this: {what}."),
    "lie": ("Six separate small objects that will be laid down on a rounded surface, one in each grey area, each a "
            "different variation, turned and tilted a little differently. Every object LIES DOWN: it rests on its "
            "broadest side and is seen from slightly above at a three-quarter angle, the way a thing looks lying on a "
            "table, so its upper face is visible and it is wider than it is tall. The side that touches the surface is "
            "the bottom edge of the object, gently flattened, sitting at the bottom centre of its area. Nothing stands "
            "upright. No surface, no ground, no fur. Each object is ONE unit of this: {what}."),
    "hang": ("Six separate small pieces that will hang from a branch, one in each grey area, each a different "
             "variation. Every piece HANGS: it is attached at the top centre of its area and droops straight down "
             "from there under its own weight. The attachment point is a small clean stub at the very top. "
             "No branch, no string, no ground. Each piece is ONE unit of this: {what}."),
}

UNIT = {  # what a single planted piece is, per ingredient
    "grass_seed": "one small clump of three to five stubby rounded grass blades fanning out from a single root point",
    "cat_grass": "one upright tuft of six to nine long thin pointed grass blades standing close together like the teeth of a comb, fanning out only slightly from a single root point",
    "white_bellflower": "one white balloon flower: an open star-shaped bloom with five pointed petals and a few white stamens, on a thin short green stem with one narrow leaf",
    "seashell": "one small scallop seashell standing upright on its hinge: a ribbed fan shape, pearl white with a shell-pink rim",
    "wildflower_seed": "one simple five-petal blossom with a round yellow centre on a thin short stem with one or two tiny round leaves near the foot; alternate pink and lilac blossoms across the six pieces",
}


def unit(material_id: str, group: str, materials: dict) -> str | None:
    """What one piece of this ingredient is when it attaches this way; None when it cannot."""
    posture = next(k for k, v in GROUP.items() if v == group)
    said = (materials[material_id].get("attach") or {}).get(posture) or {}
    return said.get("what") or (UNIT.get(material_id) if posture == "stand" else None)


def part_kit(spec: dict | None, slot: str) -> tuple[dict, str] | None:
    """(layout, ask) of a part that an ingredient replaces whole: from the slot's own `kit` entry in the archetype,
    or the built-in one for a slot that has none. None for a posture kit (pieces planted on a part)."""
    kit = (spec or {}).get("kit")
    if kit:
        return {"size": kit["size"], "cells": kit["cells"]}, kit["ask"]
    if slot in GROUP.values() or slot not in LAYOUTS:
        return None
    return LAYOUTS[slot], ASK[slot]


def kit_prompt(material_id: str, slot: str, materials: dict, wearer: str | None = None, spec: dict | None = None) -> str:
    """The request text for one (ingredient, slot): what the slot needs (ASK), what the ingredient
    is there (its per-slot description), its attributes (palette, texture, detail, avoid), and,
    when known, the coat it will sit on."""
    m = materials[material_id]
    a = m["attrs"]
    part = part_kit(spec, slot)
    what = m["slots"][slot] if part else unit(material_id, slot, materials)
    on = f"They will be worn by a creature with {wearer}: keep them readable against that coat.\n" if wearer else ""
    return (
        "TASK\n" + (part[1] if part else ASK[slot]).format(what=what) + "\n" + on +
        f"Colours: {', '.join(a['palette'])}. Surface: {a['texture']}; {m['detail']}. {m['avoid'].capitalize()}.\n\n"
        "RULES\nThe attached image is the layout: paint each piece inside its grey area, replacing the grey "
        "completely, filling most of the area's height. Pieces never touch each other. "
        "The background is one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, "
        "no text, no labels, no outlines.\n\n"
        f"STYLE\n{prompt.style_block()}\n"
        "(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)"
    )


def fuse_sheet(own: dict[str, Image.Image]) -> tuple[dict, Image.Image]:
    """The creature's own part sprites laid out on the key colour, one per column, with room around each for what
    the ingredient adds. The layout remembers where each sits (`own`: x, y, scale) so the redrawn part can be put
    back on the bone exactly where the original was."""
    W = H = 1024
    n = len(own)
    col = (W - 20) // n
    layout = {"size": [W, H], "cells": {}, "own": {}}
    im = Image.new("RGB", (W, H), atlas.KEY)
    for i, (bone, sp) in enumerate(own.items()):
        box = [10 + i * col + 10, 30, 10 + (i + 1) * col - 10, H - 30]
        cw, ch = box[2] - box[0], box[3] - box[1]
        k = min(0.6 * cw / sp.width, 0.6 * ch / sp.height)
        big = sp.convert("RGBA").resize((max(1, round(sp.width * k)), max(1, round(sp.height * k))), Image.LANCZOS)
        x, y = box[0] + (cw - big.width) // 2, box[1] + (ch - big.height) // 2
        im.paste(big, (x, y), big)
        layout["cells"][bone] = {"box": box}
        layout["own"][bone] = [x, y, k]
    return layout, im


def fuse_prompt(material_id: str, slot: str, materials: dict, label: str, n: int, joins: str = "") -> str:
    """The request for a part that keeps being the creature's own and takes the ingredient into itself."""
    m = materials[material_id]
    a = m["attrs"]
    how = m.get("fuse") or f"the ingredient grows out of the part and along it. As a whole part it would be: {m['slots'][slot]}"
    return (
        f"TASK\nThe attached image shows {'one body part' if n == 1 else f'{n} body parts'} of a creature, cut out for an "
        f"animation rig: its own {label}. Redraw the same image with {'the part' if n == 1 else 'each part'} FUSED with an "
        "ingredient, as if by alchemy. The part is NOT replaced: it stays exactly where it is, at the same size and angle, "
        f"with its own outline, colours and fur, and is still clearly this creature's own {label}; well over half of what is "
        f"seen is still the original part. Into it the ingredient has grown: {how}. "
        f"The end where the part joins the body{joins} is hidden behind the body: it stays as it is, clean and bare, "
        "and everything the ingredient adds sits on the middle and the far end of the part, where it will be seen. "
        f"{'The part stays one connected piece.' if n == 1 else 'Each part stays one connected piece and the parts never touch.'}\n"
        f"Ingredient colours: {', '.join(a['palette'])}. Its surface: {a['texture']}; {m['detail']}. {m['avoid'].capitalize()}.\n\n"
        "RULES\nNothing is moved, turned, mirrored or resized. Nothing new appears away from the part. "
        "The background stays one flat pure magenta (#FF00FF) everywhere: no shadow, no gradient, no ground, "
        "no text, no labels, no outlines.\n\n"
        f"STYLE\n{prompt.style_block()}\n"
        "(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)"
    )


def kit_dir(material_id: str, slot: str, root: Path | None = None) -> Path:
    return (root or KITS) / f"{material_id}__{slot}"


def generate(material_id: str, slot: str, force: bool = False, *, root: Path | None = None,
             wearer: str | None = None, quality: str = "high", model: str | None = None,
             complexity: str | None = None, spec: dict | None = None, own: dict | None = None, joins: str = "") -> dict:
    """Generate, key and cut a kit. Returns its manifest; reuses the kit on disk unless `force`.
    `root` is where the kit lives: the shared library by default, or one creature's own folder."""
    d = kit_dir(material_id, slot, root)
    if (d / "kit.json").exists() and not force:
        return json.loads((d / "kit.json").read_text(encoding="utf-8"))
    d.mkdir(parents=True, exist_ok=True)
    part = part_kit(spec, slot)
    layout = part[0] if part else LAYOUTS[slot]
    guide = None
    if own:                 # this creature's own part is given: the ingredient is fused into it, not put in its place
        layout, guide = fuse_sheet(own)
    (d / "layout.json").write_text(json.dumps(layout), encoding="utf-8")      # recut reads it: the kit carries its own layout
    p = (fuse_prompt(material_id, slot, prompt.load_materials(), (spec or {}).get("label_en", slot), len(own), joins) if own
         else kit_prompt(material_id, slot, prompt.load_materials(), wearer, spec))
    if guide is not None:
        guide.save(d / "own.png")
    (d / "prompt.txt").write_text(p, encoding="utf-8")
    raw, meta = imageapi.edit(p, guide if guide is not None else atlas.layout_guide(layout), size="x".join(map(str, layout["size"])), quality=quality,
                               model=model, complexity=complexity)
    raw = raw.resize(tuple(layout["size"]), Image.LANCZOS) if raw.size != tuple(layout["size"]) else raw
    raw.save(d / "sheet_raw.png")
    (d / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    manifest = recut(material_id, slot, root)
    manifest["api_seconds"] = meta.get("api_seconds")
    (d / "kit.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def recut(material_id: str, slot: str, root: Path | None = None) -> dict:
    """Key and cut the stored raw sheet again (no API call). Pink and lilac sit closer to the
    key colour than coats do, so kits use a tighter key range than body sheets."""
    d = kit_dir(material_id, slot, root)
    layout = json.loads((d / "layout.json").read_text(encoding="utf-8")) if (d / "layout.json").exists() else LAYOUTS[slot]
    raw = Image.open(d / "sheet_raw.png")
    parts, report = atlas.cut(atlas.key_alpha(raw, lo=50.0, hi=120.0), layout, min_px=250)
    for name, im in parts.items():
        im.save(d / f"{name}.png")
    model = json.loads((d / "meta.json").read_text(encoding="utf-8"))["model"] if (d / "meta.json").exists() else None
    manifest = {"material": material_id, "slot": slot, "model": model,
                "sprites": {n: {"file": f"{n}.png", "size": list(im.size)} for n, im in parts.items()},
                "empty_cells": report["empty_cells"]}
    if layout.get("own"):   # where the creature's own part sat in the sheet, and where each redrawn part was cut from
        manifest["fused"] = {n: {"own": layout["own"][n], "origin": report["boxes"][n][:2]} for n in parts}
        if (d / "own.png").exists():    # what the ingredient added: where the redrawn part is no longer the creature's own part
            before = np.asarray(Image.open(d / "own.png").convert("RGB")).astype(np.int16)
            after = np.asarray(raw.convert("RGB")).astype(np.int16)
            outside = np.abs(before - np.array(atlas.KEY)).sum(axis=2) < 90
            changed = outside | (np.abs(after - before).sum(axis=2) > 150)
            for n, im in parts.items():
                x0, y0, x1, y1 = report["boxes"][n]
                solid = np.asarray(im)[..., 3] > 127
                mark = Image.fromarray(((changed[y0:y1, x0:x1] & solid) * 255).astype("uint8"), "L")
                mark = mark.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7))      # drop edge slivers, close the shapes
                on = np.where(solid, np.asarray(mark), 0) > 0
                lab, count = atlas._components(on)          # a small patch that only changed a little is the part's own shading redrawn, not the ingredient
                diff = np.where(outside, 765, np.abs(after - before).sum(axis=2))[y0:y1, x0:x1]
                sizes = [int((lab == i).sum()) for i in range(1, count + 1)]
                for i, px_n in enumerate(sizes, 1):
                    if px_n < 0.25 * max(sizes) and diff[lab == i].mean() < 230:
                        on[lab == i] = False
                mark = Image.fromarray((on * 255).astype("uint8"), "L")
                Image.merge("RGBA", (mark, mark, mark, mark)).save(d / f"{n}__mark.png")
                # everywhere the ingredient did not reach, the part is the creature's own picture again, texel for texel:
                # a redrawn part drifts in colour and shading, and the part must stay the one the creature had
                inside = Image.fromarray(((np.abs(before - np.array(atlas.KEY)).sum(axis=2) > 200)[y0:y1, x0:x1] * 255).astype("uint8"), "L")
                keep = (np.asarray(inside.filter(ImageFilter.MinFilter(5))) > 0) & (np.asarray(mark) == 0) & solid
                px = np.asarray(im).copy()
                px[..., :3] = np.where(keep[..., None], before[y0:y1, x0:x1].astype("uint8"), px[..., :3])
                Image.fromarray(px, "RGBA").save(d / f"{n}.png")
                manifest["fused"][n]["own_kept_px"] = int(keep.sum())
                manifest["fused"][n]["mark"] = f"{n}__mark.png"
    (d / "kit.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def load(material_id: str, slot: str, root: Path | None = None) -> tuple[dict, dict[str, Image.Image]]:
    d = kit_dir(material_id, slot, root)
    manifest = json.loads((d / "kit.json").read_text(encoding="utf-8"))
    return manifest, {n: Image.open(d / s["file"]).convert("RGBA") for n, s in manifest["sprites"].items()}
