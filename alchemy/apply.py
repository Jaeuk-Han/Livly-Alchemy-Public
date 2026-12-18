"""Put ingredients on a creature. Every ingredient becomes its own layer(s); the base skin is never touched.

  horn    kit antlers replace the antler sprites (the species' own antlers stay on disk, hidden)
  back    kit pieces are planted on a canvas in torso-local coordinates:
            <slot>:material  the pieces themselves, root to tip, own alpha
            <slot>:effect    what the pieces do to the coat (contact shadow), clipped to the torso
          plus the list of planted pieces, so one piece can be found and removed later
"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import kits, rig, prompt


def _base(creature: dict, layer_id: str) -> dict:
    return next(l for l in creature["layers"] if l["id"] == layer_id)


def _drop(creature: dict, pred):
    creature["layers"] = [l for l in creature["layers"] if not pred(l)]


def base_point(im: Image.Image, join: str = "bottom", sink: float = 0.0) -> list[float]:
    """Where a kit part joins the body: the middle of its bottom edge (an antler, an ear) or of its top edge (a tail).
    `sink` moves the point that share of the part's height inward, for parts that sit partly inside the body."""
    a = np.asarray(im)[..., 3] > 127
    ys, xs = np.where(a)
    band = max(3, int(0.03 * im.height))
    if join == "top":
        rows = ys <= ys.min() + band
        return [float(xs[rows].mean()), float(ys.min() + (0.02 + sink) * im.height)]
    rows = ys >= ys.max() - band
    return [float(xs[rows].mean()), float(ys.max() - (0.02 + sink) * im.height)]


def apply_part(folder: Path, archetype: dict, slot: str, material_id: str, kit_root: Path | None = None):
    """An ingredient's own sprites take the place of the slot's part sprites (which stay on disk, hidden).
    How they join is the slot's data: `join` (bottom/top), `sink`, `height_ratio`."""
    spec = archetype["rig"]["slots"][slot]
    creature, _ = rig.load_creature(folder)
    manifest, sprites = kits.load(material_id, slot, kit_root)
    fused = manifest.get("fused") or {}
    bones = rig._bone_info(archetype["rig"], rig.load_species(creature["species"]), creature)
    # a species whose own part joins the body another way (a pom tail held out sideways) says how a replaced one is turned
    own_way = (rig.load_species(creature["species"]).get("parts") or {}).get(slot, {})
    _drop(creature, lambda l: l.get("slot") == slot and l["kind"] == "material")
    for bone in spec["bones"]:
        own = _base(creature, bone)
        own["hidden"] = True
        own["slot"] = slot                      # so clearing the slot finds it again
        im = sprites[bone]
        file = f"layers/{bone}__{material_id}.png"
        im.save(folder / file)
        if bone in fused:               # the creature's own part with the ingredient grown into it: it sits where the part sat
            (x, y, k), (cx, cy) = fused[bone]["own"], fused[bone]["origin"]
            marks = {}
            if fused[bone].get("mark"):         # the texels the ingredient added: they can be picked on their own
                src = kits.kit_dir(material_id, slot, kit_root) / fused[bone]["mark"]
                marks = {"marks": f"layers/{bone}__{material_id}__mark.png"}
                Image.open(src).save(folder / marks["marks"])
            fx, fy = bones[bone]["pivot"]
            creature["layers"].append({
                "id": f"{bone}:{material_id}", "file": file, "bone": bone, "kind": "material", "slot": slot,
                "material": material_id, "size": list(im.size), "fused": True, **marks,
                "pivot_px": [x + fx * own["size"][0] * k - cx, y + fy * own["size"][1] * k - cy], "scale_mul": 1.0 / k})
            continue
        creature["layers"].append({
            "id": f"{bone}:{material_id}", "file": file, "bone": bone, "kind": "material", "slot": slot,
            "material": material_id, "size": list(im.size),
            "pivot_px": base_point(im, spec.get("join", "bottom"), float(spec.get("sink", 0.0))),
            "scale_mul": own["size"][1] * float(own_way.get("height_ratio", spec.get("height_ratio", 1.05))) / im.height,
            **({"rot": float(own_way["rot"])} if own_way.get("rot") else {})})
    rig.save_creature(creature, folder)


def clear_part(folder: Path, archetype: dict, slot: str):
    """Back to the species' own part."""
    creature, _ = rig.load_creature(folder)
    _drop(creature, lambda l: l.get("slot") == slot and l["kind"] == "material")
    for l in creature["layers"]:
        if l["id"] in archetype["rig"]["slots"][slot]["bones"]:
            l.pop("hidden", None)
    rig.save_creature(creature, folder)


def apply_horn(folder: Path, archetype: dict, material_id: str, height_ratio: float = 1.05, kit_root: Path | None = None):
    apply_part(folder, archetype, "horn", material_id, kit_root)        # older callers


def back_line(torso: Image.Image) -> np.ndarray:
    """Top contour of the torso sprite: y of the first solid pixel in each column (-1 = none)."""
    a = np.asarray(torso)[..., 3] > 127
    top = np.where(a.any(axis=0), a.argmax(axis=0), -1)
    return top


def surface_canvas(creature: dict, archetype: dict, slot: str) -> tuple[list[int], list[int]]:
    """(size, offset) of a surface slot's canvas in the bone sprite's coordinate system."""
    spec = archetype["rig"]["slots"][slot]
    w, h = _base(creature, spec["bone"])["size"]
    room = spec["room_above_px"]
    side = int((spec.get("plant") or {}).get("room_rear_px", 0))      # an upright body's back faces the rear: what grows there needs room beside the sprite
    return [w + side, h + room], [0, -room]


def rear_line(torso: Image.Image) -> np.ndarray:
    """Rear contour of the torso sprite (creatures face left): x of the last solid pixel in each row (-1 = none)."""
    a = np.asarray(torso)[..., 3] > 127
    return np.where(a.any(axis=1), a.shape[1] - 1 - a[:, ::-1].argmax(axis=1), -1)


def stamp(canvas: Image.Image, sprite: Image.Image, root: tuple[float, float], height: float, flip: bool, rot: float = 0.0):
    """Paste a kit piece so that the middle of its bottom edge sits on `root`; `rot` turns it about that point
    (degrees, clockwise on screen: 90 = lying toward the right), as the page draws it."""
    s = height / sprite.height
    im = sprite.resize((max(1, round(sprite.width * s)), max(1, round(height))), Image.LANCZOS)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if not rot:
        canvas.alpha_composite(im, (round(root[0] - im.width / 2), round(root[1] - im.height)))
        return
    r = int(np.ceil(np.hypot(im.width / 2, im.height))) + 2          # the root in the middle of a square, so that turning keeps it in place
    box = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    box.alpha_composite(im, (r - im.width // 2, r - im.height))
    box = box.rotate(-rot, resample=Image.BICUBIC)
    x0, y0 = round(root[0]) - r, round(root[1]) - r
    cx0, cy0 = max(0, -x0), max(0, -y0)
    cx1, cy1 = min(2 * r, canvas.width - x0), min(2 * r, canvas.height - y0)
    if cx1 > cx0 and cy1 > cy0:
        canvas.alpha_composite(box.crop((cx0, cy0, cx1, cy1)), (x0 + cx0, y0 + cy0))


def contact_shadow(size, roots: list[dict], clip: Image.Image, offset) -> Image.Image:
    """Soft dark patch on the coat under each root, clipped to the torso's own alpha."""
    sh = Image.new("L", tuple(size), 0)
    d = ImageDraw.Draw(sh)
    for r in roots:
        x, y = r["root"]
        w = r["height"] * 0.42
        d.ellipse([x - w, y - 5, x + w, y + 9], fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    clip_full = Image.new("L", tuple(size), 0)
    clip_full.paste(clip.getchannel("A"), (-offset[0], -offset[1]))
    a = np.minimum(np.asarray(sh), np.asarray(clip_full))
    out = np.zeros((size[1], size[0], 4), "uint8")
    out[..., :3] = (10, 22, 60)
    out[..., 3] = a
    return Image.fromarray(out, "RGBA")


def render_surface(size, pieces: list[dict], sprites: dict[str, Image.Image]) -> Image.Image:
    canvas = Image.new("RGBA", tuple(size), (0, 0, 0, 0))
    for p in sorted(pieces, key=lambda p: p["root"][1]):  # lower roots are nearer: draw them last
        stamp(canvas, sprites[p["sprite"]], p["root"], p["height"], p["flip"], p.get("rot", 0.0))
    return canvas


def plan_back(creature: dict, archetype: dict, torso: Image.Image, material_id: str, *, seed: int,
              u_range=(0.34, 0.86), ridge: int = 8, inner: int = 6, height: float = 84.0,
              kit_root: Path | None = None) -> list[dict]:
    """Where to plant: a row on the ridge of the back (tips stand above the outline) and a row
    rooted inside the outline, over the back markings."""
    rnd = random.Random(seed)
    tune = archetype["rig"]["slots"]["back"].get("plant") or {}      # body shapes differ: where along the back, how deep the roots sit
    u_range = tuple(tune.get("u_range", u_range))
    # The ingredient's own say: things that are worn (bows, stars, bells) are few, larger, and stay upright wherever
    # they are pinned; things that grow (grass, flowers) are many and follow the surface.
    own = (prompt.load_materials().get(material_id) or {}).get("plant") or {}
    ridge, inner = own.get("count", (ridge, inner))
    height *= float(own.get("scale", 1.0))
    upright = own.get("orient") == "upright"
    _, offset = surface_canvas(creature, archetype, "back")
    top = back_line(torso)
    w = torso.width
    kit = kits.load(material_id, "back", kit_root)[1]
    names = sorted(kit)
    pieces = []
    if tune.get("edge") == "rear":
        # An upright body: its back is the rear side of the sprite, not its top. Roots follow that contour and each piece
        # lies the way the surface faces there (outward, lifted a little toward the light), instead of standing on the shoulders.
        rear, h = rear_line(torso), torso.height
        v0, v1 = tune.get("v_range", (0.2, 0.62))
        lift = float(tune.get("lift", 0.82))                 # 1 = straight out of the surface, less = leaning up
        for row, n, sink, hmul in (("ridge", ridge, tune.get("ridge_sink", 8), 1.0), ("inner", inner, tune.get("inner_sink", 40), 0.82)):
            for i in range(n):
                v = v0 + (v1 - v0) * (i + 0.5 + rnd.uniform(-0.2, 0.2)) / n
                y = min(max(int(v * h), 12), h - 13)
                if rear[y] < 0:
                    continue
                ys = [yy for yy in range(y - 12, y + 13) if rear[yy] >= 0]
                slope = np.polyfit(ys, [rear[yy] for yy in ys], 1)[0] if len(ys) > 3 else 0.0      # dx/dy of the contour here
                nx, ny = 1.0, -float(slope)                  # outward normal of a curve x = f(y), toward the rear
                ln = float(np.hypot(nx, ny)); nx, ny = nx / ln, ny / ln
                rot = 0.0 if upright else float(np.degrees(np.arctan2(nx, -ny))) * float(own.get("lift", lift))
                jitter, name, tall = rnd.uniform(-3, 3), rnd.choice(names), height * hmul * rnd.uniform(0.9, 1.1)
                pieces.append({"sprite": name, "root": [float(rear[y] - nx * (sink + jitter) - offset[0]), float(y - ny * (sink + jitter) - offset[1])],
                               "height": tall, "flip": rnd.random() < 0.5, "rot": round(rot + rnd.uniform(-7, 7), 1) if not upright else round(rnd.uniform(8, 20), 1),
                               "row": row, "material": material_id})
        return pieces
    for row, n, sink, hmul in (("ridge", ridge, tune.get("ridge_sink", 8), 1.0), ("inner", inner, tune.get("inner_sink", 52), 0.82)):
        for i in range(n):
            u = u_range[0] + (u_range[1] - u_range[0]) * (i + 0.5 + rnd.uniform(-0.2, 0.2)) / n
            if row == "inner":
                u = min(u_range[1], u + 0.04)
            x = int(u * w)
            jitter, name, tall = rnd.uniform(-3, 3), rnd.choice(names), height * hmul * rnd.uniform(0.9, 1.1)
            # The canvas is as wide as the torso: a piece rooted nearer the edge than half its own width would be cut off there.
            half = min(w // 2, int(kit[name].width * tall / kit[name].height / 2) + 1)
            x = min(max(x, half), w - 1 - half)
            y = top[x] + sink + jitter
            pieces.append({"sprite": name, "root": [x - offset[0], float(y - offset[1])],
                           "height": tall, "flip": rnd.random() < 0.5,
                           "row": row, "material": material_id})
    return pieces


def write_back(folder: Path, archetype: dict, creature: dict, pieces: list[dict], kit_root: Path | None = None):
    """(Re)draw the back slot's layers from the planted-piece list."""
    torso = Image.open(folder / _base(creature, "torso")["file"]).convert("RGBA")
    size, offset = surface_canvas(creature, archetype, "back")
    mats = sorted({p["material"] for p in pieces})
    sprites = {}
    for m in mats:
        for n, im in kits.load(m, "back", kit_root)[1].items():
            sprites[f"{m}/{n}"] = im
    keyed = [{**p, "sprite": f"{p['material']}/{p['sprite']}"} for p in pieces]
    render_surface(size, keyed, sprites).save(folder / "layers/back__material.png")
    contact_shadow(size, pieces, torso, offset).save(folder / "layers/back__effect.png")
    _drop(creature, lambda l: l.get("slot") == "back")
    common = {"bone": "torso", "slot": "back", "size": size, "offset": offset, "offset_surface": True}
    creature["layers"].append({"id": "back:effect", "file": "layers/back__effect.png", "kind": "effect", **common})
    creature["layers"].append({"id": "back:material", "file": "layers/back__material.png", "kind": "material",
                               "pieces": pieces, **common})
    rig.save_creature(creature, folder)


def apply_back(folder: Path, archetype: dict, material_id: str | None, seed: int = 7, kit_root: Path | None = None):
    """material_id None = an empty back slot (its two layers exist, with nothing on them)."""
    creature, images = rig.load_creature(folder)
    pieces = plan_back(creature, archetype, images["torso"], material_id, seed=seed, kit_root=kit_root) if material_id else []
    write_back(folder, archetype, creature, pieces, kit_root)
