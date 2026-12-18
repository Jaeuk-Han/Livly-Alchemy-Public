"""Cut-out rig: build a creature package from cut parts, pose it, render it.

Three kinds of data, kept apart on purpose:
  archetype (alchemy/archetypes/*.json)  bones, draw order, slots, clips   - shared by every species of the body plan
  species   (alchemy/species/*.json)     where this species' parts join    - shared by every creature of the species
  creature  (a folder)                   the layer images + creature.json  - one user's creature

A layer is an RGBA image bound to one bone with a fixed local placement
(pivot, scale, offset). Editing a creature changes layer pixels only, so the
bones, the clips and every other layer keep working unchanged.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def load_species(species_id: str) -> dict:
    return json.loads((ROOT / "species" / f"{species_id}.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 2x3 affine helpers (x' = a x + b y + c)
def mat(a=1.0, b=0.0, c=0.0, d=0.0, e=1.0, f=0.0):
    return np.array([[a, b, c], [d, e, f], [0, 0, 1]], float)


def translate(x, y):
    return mat(c=x, f=y)


def scale(s):
    return mat(a=s, e=s)


def rotate(deg):
    r = math.radians(deg)
    return mat(math.cos(r), -math.sin(r), 0, math.sin(r), math.cos(r), 0)


# ---------------------------------------------------------------- building a creature package
def split_leg(leg: Image.Image, knee_v: float, overlap: int) -> tuple[Image.Image, Image.Image, int]:
    """Cut a straight leg at the knee into upper and lower sprites that overlap.

    Both halves keep `overlap` px past the knee line so the joint stays covered
    when the lower half rotates. Returns (upper, lower, knee_y_in_lower).
    """
    k = int(round(leg.height * knee_v))
    upper = leg.crop((0, 0, leg.width, min(leg.height, k + overlap)))
    top = max(0, k - overlap)
    lower = leg.crop((0, top, leg.width, leg.height))
    return upper, lower, k - top


def build_creature(parts: dict[str, Image.Image], archetype: dict, species: dict, out: Path, name: str) -> dict:
    """Write the layer images and creature.json for the base skin (no ingredients yet)."""
    rig = archetype["rig"]
    (out / "layers").mkdir(parents=True, exist_ok=True)
    sprites: dict[str, Image.Image] = {}
    knees: dict[str, list[float]] = {}
    for bone in rig["bones"]:
        if bone["id"] in rig["split"] or bone["part"] in sprites:
            continue
        src = species.get("sprite_for", {}).get(bone["part"], bone["part"])
        if src in parts:
            turn = species.get("sprite_turn", {}).get(bone["part"])      # a part drawn standing that the rig carries lying (its back up)
            sprites[bone["part"]] = parts[src].rotate(turn, expand=True, resample=Image.BICUBIC) if turn else parts[src]
            if turn:
                sprites[bone["part"]] = sprites[bone["part"]].crop(sprites[bone["part"]].getbbox())
    for leg, spec in rig["split"].items():
        up, lo, knee_y = split_leg(parts[leg], species["knee_v"][leg], spec["overlap_px"])
        if spec.get("root") == "bottom":      # a part that stands on its base (a long ear): the lower half carries the upper one
            sprites[spec["into"][0]], sprites[spec["into"][1]] = lo, up
            knees[spec["into"][1]] = [0.5, (up.height - spec["overlap_px"]) / up.height, 0.5, knee_y / lo.height]
            continue
        sprites[spec["into"][0]], sprites[spec["into"][1]] = up, lo
        # the lower half hangs from the knee: pivot = knee point, attached at the knee point of the upper half
        knees[spec["into"][1]] = [0.5, knee_y / lo.height, 0.5, (up.height - spec["overlap_px"]) / up.height]
    layers = []
    for bone in rig["bones"]:
        im = sprites[bone["part"]]
        file = f"layers/{bone['id']}.png"
        im.save(out / file)
        layers.append({"id": bone["id"], "file": file, "bone": bone["id"], "kind": "base",
                       "slot": bone.get("slot"), "size": list(im.size), "offset": [0, 0]})
    feet = {}
    for bone_id in rig.get("feet", []):   # where each hoof meets the ground, in its sprite's pixels
        a = np.asarray(sprites[bone_id])[..., 3] > 127
        ys, xs = np.where(a)
        low = ys >= ys.max() - 3
        feet[bone_id] = [float(xs[low].mean()), float(ys.max())]
    creature = {"name": name, "archetype": archetype["id"], "archetype_version": archetype["version"],
                "species": species["id"], "knees": knees, "feet": feet, "layers": layers, "edits": []}
    save_creature(creature, out)
    return creature


def save_creature(creature: dict, out: Path):
    tmp = out / "creature.json.tmp"                 # write whole, then swap: a reader never sees half a file
    tmp.write_text(json.dumps(creature, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out / "creature.json")


def load_creature(folder: Path) -> tuple[dict, dict[str, Image.Image]]:
    creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    images = {l["id"]: Image.open(folder / l["file"]).convert("RGBA") for l in creature["layers"]}
    return creature, images


# ---------------------------------------------------------------- posing
def channel_value(ch: dict, t: float) -> float:
    """t in [0,1) over one loop. 'sin' swings both ways, 'lift' only bends during half of the loop,
    'hold' keeps the amount through the whole clip (a body that walks in another posture than it stands in)."""
    if ch["fn"] == "hold":
        return ch["amp"]
    s = math.sin(2 * math.pi * (ch.get("cycles", 1) * t + ch.get("phase", 0.0)))
    return ch["amp"] * (s if ch["fn"] == "sin" else max(0.0, s))


def foot_points(archetype: dict, species: dict, creature: dict, world: dict) -> dict[str, tuple[float, float]]:
    """Canvas position of each hoof's ground contact point."""
    info = _bone_info(archetype["rig"], species, creature)
    size = {l["id"]: l["size"] for l in creature["layers"] if l["kind"] == "base"}
    out = {}
    for bone_id, (px, py) in creature.get("feet", {}).items():
        b, (w, h) = info[bone_id], size[bone_id]
        p = world[bone_id] @ np.array([(px - b["pivot"][0] * w) * b["scale"], (py - b["pivot"][1] * h) * b["scale"], 1.0])
        out[bone_id] = (float(p[0]), float(p[1]))
    return out


def pose(archetype: dict, species: dict, creature: dict, clip: str | None, t: float,
         origin=(384, 400), zoom: float = 1.0) -> dict[str, np.ndarray]:
    """Bone matrices for a clip frame. Each hoof has its own ground line: where it stands at rest
    (far-side hooves stand a little higher on screen). A clip marked "grounded" is shifted vertically
    so that no hoof sinks below its line and at least one stands exactly on it. The body bob then
    follows from the legs, and a folded leg shows as a hoof clearly off the ground."""
    world = _pose(archetype, species, creature, clip, t, origin, zoom)
    if clip and archetype["rig"]["clips"][clip].get("grounded") and creature.get("feet"):
        rest = foot_points(archetype, species, creature, _pose(archetype, species, creature, None, 0.0, origin, zoom))
        now = foot_points(archetype, species, creature, world)
        lift = translate(0, min(rest[b][1] - now[b][1] for b in now))
        world = {k: lift @ m for k, m in world.items()}
    return world


def _pose(archetype: dict, species: dict, creature: dict, clip: str | None, t: float,
          origin=(384, 400), zoom: float = 1.0) -> dict[str, np.ndarray]:
    """World matrix per bone: maps bone-local pixels (origin at the bone's pivot, unscaled sprite units
    times the bone scale) to canvas pixels."""
    rig = archetype["rig"]
    anim: dict[tuple[str, str], float] = {}
    if clip:
        for ch in rig["clips"][clip]["channels"]:
            key = (ch["bone"], ch["prop"])
            anim[key] = anim.get(key, 0.0) + channel_value(ch, t)
    size = {l["id"]: l["size"] for l in creature["layers"] if l["kind"] == "base"}
    world: dict[str, np.ndarray] = {}
    info = _bone_info(rig, species, creature)
    root = translate(origin[0] + anim.get(("root", "x"), 0.0), origin[1] + anim.get(("root", "y"), 0.0)) @ scale(zoom)
    for bone in rig["bones"]:
        b = info[bone["id"]]
        rot = b["rot"] + anim.get((bone["id"], "rot"), 0.0)
        if bone["parent"] is None:
            world[bone["id"]] = root @ rotate(rot)
            continue
        p = info[bone["parent"]]
        pw, ph = size[bone["parent"]]
        # attach point, in the parent's pivot-centred local space
        ax = (b["attach"][0] - p["pivot"][0]) * pw * p["scale"]
        ay = (b["attach"][1] - p["pivot"][1]) * ph * p["scale"]
        world[bone["id"]] = world[bone["parent"]] @ translate(ax, ay) @ rotate(rot)
    return world


def _bone_info(rig: dict, species: dict, creature: dict) -> dict:
    info = {}
    for bone in rig["bones"]:
        b = dict(species["bones"].get(bone["id"], {}))
        if bone["id"] in creature["knees"]:
            pu, pv, au, av = creature["knees"][bone["id"]]
            upper = species["bones"][bone["parent"]]
            b = {"scale": upper["scale"], "pivot": [upper["pivot"][0], pv], "attach": [upper["pivot"][0], av], "rot": 0}
        info[bone["id"]] = {"scale": b.get("scale", 1.0), "pivot": b.get("pivot", [0.5, 0.5]),
                            "attach": b.get("attach", [0.5, 0.5]), "rot": b.get("rot", 0)}
    return info


def layer_matrix(layer: dict, archetype: dict, species: dict, creature: dict, world: dict) -> np.ndarray:
    """Maps the layer's own pixel coordinates to canvas pixels.

    A base layer is its bone's sprite. A surface-slot layer shares the bone and the
    sprite's coordinate system, shifted by `offset` (e.g. room above the back).
    A replacement layer (an ingredient antler) brings its own pivot and scale.
    """
    info = _bone_info(archetype["rig"], species, creature)[layer["bone"]]
    s = info["scale"]
    if "pivot_px" in layer:
        px, py = layer["pivot_px"]
        return (world[layer["bone"]] @ rotate(layer.get("rot", 0.0)) @ scale(s * layer.get("scale_mul", 1.0))
                @ translate(-px, -py))
    base = next(l for l in creature["layers"] if l["id"] == layer["bone"])
    w, h = base["size"]
    ox, oy = layer.get("offset", [0, 0])
    return world[layer["bone"]] @ scale(s) @ translate(ox - info["pivot"][0] * w, oy - info["pivot"][1] * h)


def ordered_layers(archetype: dict, creature: dict) -> list[dict]:
    """Visible layers back to front. A bone id pulls in whatever is shown on that bone (its own
    sprite, or the ingredient that replaces it); 'slot:<slot>:<kind>' pulls in a surface slot's layers."""
    out = []
    for key in archetype["rig"]["draw_order"]:
        if key.startswith("slot:"):
            _, slot, kind = key.split(":")
            out += [l for l in creature["layers"] if l.get("slot") == slot and l["kind"] == kind and not l.get("hidden")]
        else:
            out += [l for l in creature["layers"] if l["bone"] == key and l["kind"] in ("base", "material")
                    and "offset_surface" not in l and not l.get("hidden")]
    return out


# ---------------------------------------------------------------- rendering
def _warp(im: Image.Image, m: np.ndarray, size: tuple[int, int], resample=Image.BICUBIC) -> Image.Image:
    """Draw `im` through matrix m (layer px -> canvas px) onto a transparent canvas, premultiplied."""
    inv = np.linalg.inv(m)
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= a[..., 3:4] / 255.0
    pre = Image.fromarray(a.astype("uint8"), "RGBA")
    return pre.transform(size, Image.AFFINE, (inv[0, 0], inv[0, 1], inv[0, 2], inv[1, 0], inv[1, 1], inv[1, 2]), resample)


def render(archetype: dict, species: dict, creature: dict, images: dict[str, Image.Image], world: dict,
           size=(768, 768), only: set[str] | None = None, return_ids: bool = False):
    """Composite the layers. With `return_ids`, also return which layer is on top at each pixel
    (index into the ordered layer list, -1 = empty)."""
    acc = np.zeros((size[1], size[0], 4), np.float32)  # premultiplied
    ids = np.full((size[1], size[0]), -1, np.int16)
    layers = ordered_layers(archetype, creature)
    for i, layer in enumerate(layers):
        if only is not None and layer["id"] not in only:
            continue
        m = layer_matrix(layer, archetype, species, creature, world)
        src = np.asarray(_warp(images[layer["id"]], m, size)).astype(np.float32)
        a = src[..., 3:4] / 255.0
        acc[..., :3] = src[..., :3] + acc[..., :3] * (1 - a)
        acc[..., 3:4] = src[..., 3:4] + acc[..., 3:4] * (1 - a)
        ids[src[..., 3] > 127] = i
    out = acc.copy()
    al = np.maximum(out[..., 3:4], 1e-3) / 255.0
    out[..., :3] = np.clip(out[..., :3] / al, 0, 255)
    im = Image.fromarray(out.astype("uint8"), "RGBA")
    return (im, ids, layers) if return_ids else im


def on_paper(im: Image.Image, shadow_y: int | None = None, bg=(251, 246, 234)) -> Image.Image:
    base = Image.new("RGBA", im.size, bg + (255,))
    if shadow_y is not None:
        from PIL import ImageDraw, ImageFilter
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        w = im.size[0]
        ImageDraw.Draw(sh).ellipse([w * 0.2, shadow_y - 16, w * 0.8, shadow_y + 16], fill=(120, 105, 80, 70))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    base.alpha_composite(im)
    return base.convert("RGB")
