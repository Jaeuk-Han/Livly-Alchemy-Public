"""A user's brush stroke, painted on the assembled creature, applied to one slot's layers.

The stroke is drawn on screen over some frame of some clip. It is carried back
through that frame's transform into the slot canvas (bone-local pixels) and only
the slot's own layers change there:

    slot layer = old * (1 - stroke) + new material * stroke

Nothing else is written: not the skin under the slot, not other layers, not the
rig. That is why the same clips keep playing afterwards, and why erasing shows
the original coat (stars included) instead of an invented one.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

from . import apply, kits, rig


def to_local(stroke: Image.Image, m: np.ndarray, size) -> Image.Image:
    """Screen-space stroke (L, 0..255 coverage) -> layer-local coverage. m maps layer px -> screen px."""
    return stroke.transform(tuple(size), Image.AFFINE,
                            (m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2]), Image.BILINEAR)


def visible_for_slot(stroke: Image.Image, ids: np.ndarray, layers: list[dict], slot: str) -> Image.Image:
    """Drop the parts of the stroke that land on something drawn in front of the slot (e.g. the neck
    ruff over the back): with the back selected, a stroke that runs onto the head changes nothing there."""
    last = max(i for i, l in enumerate(layers) if l.get("slot") == slot)
    blocked = ids > last
    a = np.asarray(stroke).copy()
    a[blocked] = 0
    return Image.fromarray(a, "L")


def plan_in_stroke(local: np.ndarray, torso: Image.Image, offset, material_id: str, *, seed: int,
                   height: float = 84.0, spacing: int = 26) -> list[dict]:
    """Plant new pieces only where the user painted: roots on painted coat, tips kept under the
    top of the painted area so no piece is cut by the stroke edge."""
    rnd = random.Random(seed)
    names = sorted(kits.load(material_id, "back")[1])
    solid = np.zeros(local.shape, bool)
    ta = np.asarray(torso)[..., 3] > 127
    oy = -offset[1]
    solid[oy:oy + ta.shape[0], :ta.shape[1]] = ta
    paint = local > 127
    pieces = []
    xs = np.where((paint & solid).any(axis=0))[0]
    if not len(xs):
        return pieces
    x = xs.min() + spacing // 2
    while x <= xs.max():
        col = np.where(paint[:, x] & solid[:, x])[0]
        if len(col):
            top_paint = np.where(paint[:, x])[0].min()
            band = col[col <= col.min() + 60]  # stay on the upper back
            y = float(rnd.choice([band.min() + 8, band[len(band) // 2], band.max()]))
            y = min(y, float(col.max()))
            h = min(height * rnd.uniform(0.85, 1.05), y - top_paint - 2)
            if h >= 24:
                pieces.append({"sprite": rnd.choice(names), "root": [float(x), y], "height": float(h),
                               "flip": rnd.random() < 0.5, "row": "edit", "material": material_id})
        x += spacing + rnd.randint(-5, 5)
    return pieces


def _render_pieces(size, pieces: list[dict]) -> Image.Image:
    sprites, keyed = {}, []
    for p in pieces:
        for n, im in kits.load(p["material"], "back")[1].items():
            sprites.setdefault(f"{p['material']}/{n}", im)
        keyed.append({**p, "sprite": f"{p['material']}/{p['sprite']}"})
    return apply.render_surface(size, keyed, sprites)


def compose(folder: Path, mat_layer: dict, torso: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Redraw a surface slot from its history: the first planting, then every stroke in order.
    Each stroke clears what was under it and shows only its own pieces there:
        layer = layer * (1 - stroke) + pieces_of_that_stroke * stroke
    Same history in, same texels out, so a region no stroke touched never changes."""
    size, offset = mat_layer["size"], mat_layer["offset"]
    out = []
    for draw in (lambda ps: _render_pieces(size, ps),
                 lambda ps: apply.contact_shadow(size, ps, torso, offset)):
        acc = None
        for op in mat_layer["ops"]:
            new = np.asarray(draw(op["pieces"])).astype(np.float32)
            new[..., :3] *= new[..., 3:4] / 255.0            # premultiplied
            if op["stroke"] is None:
                acc = new
                continue
            k = (np.asarray(Image.open(folder / op["stroke"]).convert("L")).astype(np.float32) / 255.0)[..., None]
            acc = acc * (1 - k) + new * k
        al = np.maximum(acc[..., 3:4], 1e-3) / 255.0
        acc[..., :3] = np.clip(acc[..., :3] / al, 0, 255)
        out.append(Image.fromarray(np.rint(acc).astype("uint8"), "RGBA"))
    return out[0], out[1]


def file_hashes(folder: Path, creature: dict) -> dict[str, str]:
    return {l["id"]: hashlib.sha256((folder / l["file"]).read_bytes()).hexdigest()[:16] for l in creature["layers"]}


def paint_edit(folder: Path, archetype: dict, species: dict, stroke: Image.Image, world: dict, *,
               slot: str, material_id: str | None, seed: int = 1, size=None) -> dict:
    """Apply one stroke. `world` is the pose the stroke was painted on (canvas pixels = stroke pixels).
    material_id None = erase only. Returns a record of what changed."""
    creature, images = rig.load_creature(folder)
    before = file_hashes(folder, creature)
    size = size or stroke.size
    _, ids, layers = rig.render(archetype, species, creature, images, world, size=size, return_ids=True)
    seen = visible_for_slot(stroke, ids, layers, slot)
    mat_layer = next(l for l in creature["layers"] if l.get("slot") == slot and l["kind"] == "material")
    eff_layer = next(l for l in creature["layers"] if l.get("slot") == slot and l["kind"] == "effect")
    m = rig.layer_matrix(mat_layer, archetype, species, creature, world)
    local_im = to_local(seen, m, mat_layer["size"])
    local = np.asarray(local_im).astype(np.float32)
    version = len(creature["edits"]) + 1
    (folder / "edits").mkdir(exist_ok=True)
    stroke_file = f"edits/stroke_{version}.png"
    local_file = f"edits/stroke_{version}_local.png"
    stroke.save(folder / stroke_file)
    local_im.save(folder / local_file)

    ops = mat_layer.setdefault("ops", [{"stroke": None, "pieces": mat_layer.get("pieces", [])}])
    # Only the painted texels change. A clump the stroke covers half of keeps its other half:
    # the stroke is the user's exact request, so nothing outside it is tidied up on their behalf.
    new_pieces = []
    if material_id:
        new_pieces = plan_in_stroke(local, images["torso"], mat_layer["offset"], material_id, seed=seed)
    ops.append({"stroke": local_file, "pieces": new_pieces})
    mat_layer["pieces"] = [p for op in ops for p in op["pieces"]]

    mat, eff = compose(folder, mat_layer, images["torso"])
    for layer, new in ((mat_layer, mat), (eff_layer, eff)):
        images[layer["id"]].save(folder / layer["file"].replace(".png", f".v{version - 1}.png"))
        new.save(folder / layer["file"])
    record = {"version": version, "slot": slot, "material": material_id, "stroke": stroke_file,
              "stroke_pixels": int((np.asarray(stroke) > 0).sum()),
              "stroke_pixels_blocked_by_front_layers": int(((np.asarray(stroke) > 0) & (np.asarray(seen) == 0)).sum()),
              "local_texels_touched": int((local > 0).sum()),
              "pieces_added": len(new_pieces)}
    creature["edits"].append(record)
    rig.save_creature(creature, folder)
    after = file_hashes(folder, creature)
    record["layers_changed"] = sorted(i for i in after if after[i] != before.get(i))
    record["layers_unchanged"] = sum(1 for i in after if after[i] == before.get(i))
    return record
