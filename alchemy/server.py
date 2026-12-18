"""Workshop server: pick ingredients, alchemize, watch the creature move, repaint a part.

    python -m alchemy.server [port]        (needs OPENAI_API_KEY in the environment)

The browser never sees the API key. It asks this server to fill a slot with an
ingredient; the server builds the request from the ingredient's attributes and the
slot's requirements, calls the image API, cuts the result into sprites, binds them
to the creature's slot and returns the updated creature. Drawing and animating
happen in the browser from those layers.

    GET  /                                   the workshop page
    GET  /api/catalog                        species, slots, ingredients
    POST /api/creatures {species}            a new creature from the species' base parts
    POST /api/creatures/<id>/slots/<slot>    {material, reuse?}  generate + attach
    POST /api/creatures/<id>/kits            {material, slot, reuse?}  sprites for a later repaint
    POST /api/creatures/<id>/inpaint         {material, frame, bare, mask}  paint an ingredient into a selection
    POST /api/creatures/<id>/edits           {record} | {undo: true}   keep the repaint history
    GET  /files/<id>/<path>                  that creature's layer and sprite images
"""
from __future__ import annotations

import base64
import io
import json
import os
import math
import re
import shutil
import sys
import threading
import urllib.error
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import apply, atlas, imageapi, kits, prompt, rig, wallet

ROOT = Path(__file__).resolve().parents[1]
SPECIES_DIR = ROOT / "assets" / "species"
DATA = Path(os.environ.get("ALCHEMY_DATA") or ROOT / "data") / "creatures"      # ALCHEMY_DATA: a separate creatures + wallet folder (tests)
PAGE = ROOT / "app" / "workshop.html"
PUBLIC_HOST = os.environ.get("ALCHEMY_PUBLIC_HOST")      # a pattern for the host name of a deployment (unset: this machine only)
ID = re.compile(r"^[a-z0-9_]{1,40}$")
ATTRS = {"color": "색", "texture": "질감", "form": "모양"}
LOCKS: dict[str, threading.Lock] = {}
QUALITY = "medium"
MODEL_FIRST = "gpt-image-2.6-flare"       # first alchemy: latency matters most
MODEL_DETAIL = "gpt-image-2.6-sunburst"   # painting into a selected area: precision matters most
MODEL_LAYOUT = MODEL_DETAIL                # marking where pieces go: it must leave the picture alone and read depth
QUALITY_LAYOUT = "medium"
PAPER = (251, 246, 234)
MAX_BODY = 40_000_000


def lock(cid: str) -> threading.Lock:
    return LOCKS.setdefault(cid, threading.Lock())


def slot_materials(slot: str, materials: dict) -> list[str]:
    """Ingredients that can fill a slot: a horn needs a per-slot description, a surface slot a planting unit."""
    if slot in kits.GROUP.values():
        return [m for m in materials if kits.unit(m, slot, materials)]
    return [m for m, v in materials.items() if slot in v["slots"]]


def catalog() -> dict:
    materials = prompt.load_materials()
    species = []
    for p in sorted(SPECIES_DIR.glob("*/creature.json")):
        sp = rig.load_species(p.parent.name)
        arch = atlas.load_archetype(sp["archetype"])
        species.append({"id": sp["id"], "name_ko": sp.get("name_ko", sp["id"]), "archetype": arch["id"],
                        "archetype_name_ko": arch.get("name_ko", arch["id"]),
                        "slots": {s: {"label_ko": v.get("label_ko", s), "kind": v["kind"],
                                      "holds": (v.get("site") or {}).get("holds") or ["stand", "lie"],
                                      "materials": slot_materials(s, materials),
                                      "stored": [m for m in slot_materials(s, materials)
                                                 if (kits.kit_dir(m, s) / "kit.json").exists()]}
                                  for s, v in arch["rig"]["slots"].items()}})
    return {"species": species,
            "materials": {k: {"name_ko": v["name_ko"], "desc_ko": v.get("desc_ko", ""), "palette": v["attrs"]["palette"],
                              "texture": v["attrs"]["texture"], "form": v["attrs"]["form"], "official": v.get("official"),
                              "attach": {k: {"span": float(a.get("span", 1.0))} for k, a in (v.get("attach") or {}).items()}}
                          for k, v in materials.items()},
            "wallet": wallet.view()}


def bundle(cid: str) -> dict:
    """Everything the page needs to draw and animate one creature."""
    with lock(cid):
        creature = json.loads((DATA / cid / "creature.json").read_text(encoding="utf-8"))
    return bundle_unlocked(cid, creature)


def bundle_unlocked(cid: str, creature: dict | None = None) -> dict:
    folder = DATA / cid
    if creature is None:
        creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    species = rig.load_species(creature["species"])
    arch = atlas.load_archetype(creature["archetype"])
    kit_list = {}
    for d in sorted((folder / "kits").glob("*__*")):
        if (d / "kit.json").exists():
            material, slot = d.name.split("__")
            kit_list.setdefault(slot, {})[material] = sorted(json.loads((d / "kit.json").read_text(encoding="utf-8"))["sprites"])
    return {"id": cid, "files": f"/files/{cid}/", "creature": creature, "species": species,
            "archetype": {"id": arch["id"], "name_ko": arch.get("name_ko"), "version": arch["version"], "rig": arch["rig"]},
            "kits": kit_list, "wallet": wallet.view()}


def new_creature(species_id: str) -> dict:
    if not ID.match(species_id) or not (SPECIES_DIR / species_id / "creature.json").exists():
        raise ValueError("unknown species")
    cid = f"{species_id}_{uuid.uuid4().hex[:8]}"
    folder = DATA / cid
    shutil.copytree(SPECIES_DIR / species_id, folder)
    (folder / "kits").mkdir()
    creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    creature.update(name=cid, recipe={}, edits=[])
    arch = atlas.load_archetype(creature["archetype"])
    apply.write_back(folder, arch, creature, [])      # surface slots exist from the start, empty
    return bundle(cid)


def ensure_kit(cid: str, material: str, slot: str, reuse: bool) -> dict:
    """This creature's own sprites for (ingredient, slot). `reuse` copies the shared library kit
    instead of calling the image API (no new drawing; for quick tries)."""
    folder = DATA / cid
    d = kits.kit_dir(material, slot, folder / "kits")
    info = {"material": material, "slot": slot, "generated": False, "seconds": 0.0}
    if not (d / "kit.json").exists():
        shared = kits.kit_dir(material, slot)
        if reuse:           # "do not draw anew" must never turn into a paid call
            if not (shared / "kit.json").exists():
                raise ValueError(f"저장해 둔 그림이 없는 조합입니다 ({material}, {slot}). '저장해 둔 재료 그림 쓰기'를 끄면 새로 그립니다.")
            shutil.copytree(shared, d)
            info["source"] = "shared library kit (no API call)"
        else:
            made = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
            species = rig.load_species(made["species"])
            spec = atlas.load_archetype(made["archetype"])["rig"]["slots"].get(slot)
            own, joins = None, ""
            if (spec or {}).get("kind") == "replace_part":      # the part is kept and the ingredient is fused into it
                base = {l["id"]: l for l in made["layers"] if l.get("kind") == "base"}
                own = {b: Image.open(folder / base[b]["file"]).convert("RGBA") for b in spec["bones"]}
                fx, fy = rig._bone_info(atlas.load_archetype(made["archetype"])["rig"], species, made)[spec["bones"][0]]["pivot"]
                side = max((("left", 0.5 - fx), ("right", fx - 0.5), ("top", 0.5 - fy), ("bottom", fy - 0.5)), key=lambda t: t[1])[0]
                joins = f" (the {side} end in the image)"
            t = time.time()
            try:
                man = kits.generate(material, slot, root=folder / "kits", wearer=species.get("coat"), quality=QUALITY,
                                    model=MODEL_FIRST, spec=spec, own=own, joins=joins)
                if man["empty_cells"]:          # e.g. only one antler came back: not a usable kit
                    raise ValueError("생성된 그림에서 부위 조각이 모자랍니다. 다시 시도해 주세요.")
            except Exception:
                shutil.rmtree(d, ignore_errors=True)   # a failed kit must not be found as finished next time
                raise
            total = time.time() - t
            info.update(generated=True, seconds=round(total, 1), source="image API", api_seconds=man.get("api_seconds"),
                        cut_seconds=round(total - (man.get("api_seconds") or 0), 2))
    info["model"] = json.loads((d / "kit.json").read_text(encoding="utf-8")).get("model")
    info["prompt"] = (d / "prompt.txt").read_text(encoding="utf-8") if (d / "prompt.txt").exists() else None
    return info


def _names() -> dict:
    return {k: v["name_ko"] for k, v in prompt.load_materials().items()}


def fill_slot(cid: str, slot: str, material: str | None, reuse: bool, request_id: str | None = None) -> dict:
    """Bind an ingredient to a slot. Costs the main fruit once per request: a request that was already
    carried out (same request_id) is answered again without drawing or charging."""
    folder = DATA / cid
    creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    arch = atlas.load_archetype(creature["archetype"])
    if slot not in arch["rig"]["slots"]:
        raise ValueError("unknown slot")
    materials = prompt.load_materials()
    if material is not None and material not in slot_materials(slot, materials):
        raise ValueError("this ingredient cannot fill this slot")
    if request_id is not None and not re.match(r"^[A-Za-z0-9-]{8,64}$", str(request_id)):
        raise ValueError("bad request id")
    key = f"{cid}:slot:{request_id or uuid.uuid4().hex}"
    if request_id and key in creature.get("charges", {}):          # carried out before: nothing to do, nothing to pay
        return {"slot": {"material": material, "slot": slot, "repeated": True, "charged_before": creature["charges"][key].get("items", {})}, "bundle": bundle(cid)}
    whole = arch["rig"]["slots"][slot]["kind"] == "replace_part"      # the ingredient's own sprites replace the part; otherwise pieces are planted on a surface
    if whole and any(q.get("slot") == slot for q in (creature.get("saved") or {}).get("parts", [])):
        raise ValueError("이 부위에 붙인 장식이 있습니다. 장식을 되돌린 뒤 다시 연금해 주세요.")   # they sit on the part being replaced
    cost = {material: wallet.COST["main"]} if material else {}
    wallet.need(cost, _names())                         # before any drawing: a short wallet never costs an API call
    info = ensure_kit(cid, material, slot, reuse) if material else {"material": None, "slot": slot}
    t_bind = time.time()
    with lock(cid):                                   # two slots may finish at the same moment
        creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
        if key in creature.get("charges", {}):
            return {"slot": {"material": material, "slot": slot, "repeated": True, "charged_before": creature["charges"][key].get("items", {})}, "bundle": bundle_unlocked(cid)}
        if whole and any(q.get("slot") == slot for q in (creature.get("saved") or {}).get("parts", [])):
            raise ValueError("이 부위에 붙인 장식이 있습니다. 장식을 되돌린 뒤 다시 연금해 주세요.")   # saved while the kit was being drawn
        wallet.charge(key, cost, f"{slot} main", _names())
        try:
            if whole:
                apply.apply_part(folder, arch, slot, material, kit_root=folder / "kits") if material else apply.clear_part(folder, arch, slot)
            else:
                apply.apply_back(folder, arch, material, seed=int(uuid.uuid4().int % 1000), kit_root=folder / "kits")
            creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
            recipe = creature.setdefault("recipe", {})
            info["bind_seconds"] = round(time.time() - t_bind, 2)
            if material:
                recipe[slot] = {k: info.get(k) for k in ("material", "generated", "seconds", "api_seconds", "cut_seconds",
                                                         "bind_seconds", "model", "source", "prompt")}
                recipe[slot]["made_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                recipe[slot]["spent"] = {"main": wallet.COST["main"], "secondary": 0}
                recipe[slot]["secondary"] = None
            else:
                recipe.pop(slot, None)
            creature["edits"] = [e for e in creature.get("edits", []) if e.get("slot") != slot]
            if not whole:                               # saved edits of this surface belong to what was just replaced
                saved = creature.get("saved") or {}
                keep = [q for q in saved.get("parts", []) if q.get("slot") != slot]
                # The revision moves on either way: a page that loaded before this cannot save its old surface back over it.
                # Also on a first fill: a page that loaded while this surface was empty holds the empty layer and its hash.
                rev = max(saved.get("rev", 0), creature.get("rev_base", 0)) + 1
                if keep:                                # decorations on other parts stay; only this surface starts over
                    creature["saved"] = {**saved, "rev": rev, "ops": [], "parts": keep, "hash": None, "surface_reset": True}
                else:
                    creature.pop("saved", None)
                creature["rev_base"] = rev
                pending = creature.get("pending") or {}
                creature["pending"] = {k: v for k, v in pending.items() if v.get("slot") != slot}
                if not creature["pending"]:
                    creature.pop("pending")
            creature.setdefault("charges", {})[key] = {"slot": slot, "items": cost, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
            rig.save_creature(creature, folder)
        except Exception:
            wallet.refund(key)                          # not applied: not paid
            raise
    info["charged"] = cost
    return {"slot": info, "bundle": bundle(cid)}


def mix_prompt(main_id: str, mix: dict, slot_label: str, coat: str | None) -> str:
    """Request for changing the selected part of a slot with a secondary fruit.

    trait: one property of the secondary fruit (colour, texture or form) is carried into what the main
           fruit grew there; the other two stay the main fruit's.
    look:  what the main fruit grew stays, and the secondary fruit's own motif appears among it."""
    ms = prompt.load_materials()
    m, x = ms[main_id], ms[mix["secondary"]]
    a, b = m["attrs"], x["attrs"]
    what_is_there = f"the {m['remove_as']} growing on the creature's {slot_label}"
    keep = ("KEEP\nThe creature itself does not change: same body outline, same coat"
            + (f" ({coat})" if coat else "") + ", same markings. Outside the masked area nothing changes. "
            "Everything stays fully inside the masked area; nothing is cut off by its edge. "
            "The plain flat grey behind the creature is not paper and not sky: it stays exactly that same flat grey everywhere, "
            "inside the masked area too.\n\n"
            f"STYLE\n{prompt.style_block()}".replace("plain warm cream background (#FBF6EA) with nothing else in it",
                                                    "the flat grey background stays as it is"))
    if mix["mode"] == "look":
        return (
            f"EDIT\nChange only the masked area, which lies on the creature's {slot_label} and the air just above it.\n"
            f"Keep {what_is_there} exactly as it is: every blade and tuft stays in its place, with its present shape and colours.\n"
            f"Add among it three to five of these, rooted in the fur between what already grows there and rising a little above it: "
            f"{kits.UNIT.get(mix['secondary'], b['form'])}.\n"
            f"Colours of what is added: {', '.join(b['palette'])}. Surface of what is added: {b['texture']}; {x['detail']}.\n"
            "Let the two grow together naturally: some of the new blooms partly cover what grows behind them, and some of what "
            "already grows there crosses in front of a new stem, so the old growth stays visible between and around the new.\n\n"
            + keep)
    if mix["attr"] == "color":
        change = (f"Keep {what_is_there} exactly as it is in shape: the same number of blades and tufts, each in the same place "
                  "with the same outline and size. Only their colours change: recolour every one of them inside the masked area "
                  f"with these colours instead of their present ones: {', '.join(b['palette'])}. "
                  f"Their surface stays {a['texture']}. Add nothing new and remove nothing.")
    elif mix["attr"] == "texture":
        change = (f"Keep {what_is_there} exactly as it is in shape and colour: the same number, places, outlines and colours "
                  f"({', '.join(a['palette'])}). Only their surface changes: inside the masked area they now have this surface: "
                  f"{b['texture']}. Add nothing new and remove nothing.")
    else:
        change = (f"Remove {what_is_there} inside the masked area. In the same places and at about the same heights grow these instead, "
                  f"rooted in the fur: several of these: {kits.UNIT.get(mix['secondary'], b['form'])}. "
                  f"They keep the colours of what was there ({', '.join(a['palette'])}) and its surface ({a['texture']}); "
                  "only the shape is new.")
    return (f"EDIT\nChange only the masked area, which lies on the creature's {slot_label} and the air just above it.\n"
            + change + "\n\n" + keep)


def _fill_holes(mask: np.ndarray, largest: int = 500) -> np.ndarray:
    """Small enclosed gaps become part of the shape (the heart of a bloom). A large enclosed area is
    not a gap: a faint ring of haze around the selection must not swallow everything inside it."""
    from PIL import ImageDraw
    im = Image.fromarray(np.pad(mask, 1).astype("uint8") * 255)
    ImageDraw.floodfill(im, (0, 0), 128)
    holes = np.asarray(im)[1:-1, 1:-1] == 0
    lab, n = atlas._components(holes)
    out = mask.copy()
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) <= largest:
            out |= m
    return out


def _colour_set(px: np.ndarray) -> np.ndarray:
    """The colours of some pixels as a 16x16x16 table, one step wider in every direction."""
    t = np.zeros((16, 16, 16), bool)
    q = (px // 16).astype(int)
    t[q[:, 0], q[:, 1], q[:, 2]] = True
    wide = np.zeros_like(t)
    pad = np.pad(t, 1)
    for dx in range(3):
        for dy in range(3):
            for dz in range(3):
                wide |= pad[dx:dx + 16, dy:dy + 16, dz:dz + 16]
    return wide


def added_matte(returned: Image.Image, bare: Image.Image, sel: Image.Image, original: Image.Image,
                backdrop=None, reach: int = 10, step: int = 2) -> tuple[np.ndarray, dict]:
    """For "look" mixes: what the model added on top of what was already there (0..1).

    The model redraws the whole selection, old growth included, never quite as it was. So a returned
    pixel counts as added only when it matches nothing nearby in the frame as it was, nothing nearby in
    the bare creature, is not one of the old growth's own colours and is not the backdrop. Those shapes
    are closed over thin gaps (an old-coloured blade the model drew across a bloom stays in front of it).
    Everything else is not touched: the old growth stays as it was, texel for texel."""
    r = np.asarray(returned).astype(np.int16)
    o, b = np.asarray(original).astype(np.int16), np.asarray(bare).astype(np.int16)
    inside = np.asarray(sel) > 127
    a = np.minimum(_unmatched(r, o, reach, step), _unmatched(r, b, reach, step))
    old = np.abs(o - b).max(-1) > 24                                  # what the slot carried in this frame
    core = np.asarray(Image.fromarray((old * 255).astype("uint8")).filter(ImageFilter.MinFilter(5))) > 0   # not its blended edges
    q = (r // 16).astype(int)
    old_like = _colour_set(o[core])[q[..., 0], q[..., 1], q[..., 2]] if core.any() else np.zeros(inside.shape, bool)
    paper = np.abs(r - np.array(backdrop, np.int16)).max(-1) < 48 if backdrop is not None else np.zeros(inside.shape, bool)
    new = (a > 0.5) & ~old_like & ~paper
    lab, n = atlas._components(new)
    keep = np.zeros(new.shape, bool)
    kept = dropped = 0
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) < 60:
            continue
        if int((m & ~inside).sum()) > 0.5 * int(m.sum()):
            dropped += 1
        else:
            keep |= m
            kept += 1
    k = Image.fromarray((keep * 255).astype("uint8"))
    closed = np.asarray(k.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))) > 0
    solid = _fill_holes(closed | keep) & ~paper
    soft = np.asarray(Image.fromarray((solid * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3))) > 0
    alpha = np.where(solid, 1.0, np.where(soft & ~paper, 0.5, 0.0)).astype(np.float32)
    return alpha * inside, {"shapes_kept": kept, "shapes_left_out_mostly_outside": dropped, "kind": "added on top",
                            "old_growth_px_in_frame": int(old.sum())}


def inpaint_prompt(material_id: str, slot_label: str, coat: str | None) -> str:
    """Request for painting an ingredient into the selected part of a rendered creature."""
    m = prompt.load_materials()[material_id]
    a = m["attrs"]
    return (
        f"EDIT\nChange only the masked area, which lies on the creature's {slot_label} and the air just above it.\n"
        "Remove whatever grows inside the masked area now. Then make this grow there, rooted in the fur of the "
        f"{slot_label} and rising upward: several of these, at slightly different heights: {kits.UNIT[material_id]}.\n"
        f"Colours: {', '.join(a['palette'])}. Surface: {a['texture']}; {m['detail']}. {m['avoid'].capitalize()}.\n\n"
        "KEEP\nThe creature itself does not change: same body outline, same coat"
        + (f" ({coat})" if coat else "") + ", same markings. Where nothing new grows, the coat and the plain cream "
        "background continue exactly as they are around the mask. Everything new stays fully inside the masked area, "
        "with a small gap to its edge; nothing is cut off by the edge.\n\n"
        f"STYLE\n{prompt.style_block()}"
    )


def _unmatched(img: np.ndarray, ref: np.ndarray, reach: int, step: int) -> np.ndarray:
    """Per pixel, 0..1: how far `img` is from every `ref` pixel within `reach` px."""
    pad = np.pad(ref, ((reach, reach), (reach, reach), (0, 0)), mode="edge")
    h, w = img.shape[:2]
    best = np.full((h, w), 255, np.int16)
    for dy in range(0, 2 * reach + 1, step):
        for dx in range(0, 2 * reach + 1, step):
            best = np.minimum(best, np.abs(img - pad[dy:dy + h, dx:dx + w]).max(axis=2))
    alpha = np.clip((best.astype(np.float32) - 12.0) / 16.0, 0, 1)
    # close pinholes where a petal happened to match a coat marking, then drop isolated specks
    im = Image.fromarray((alpha * 255).astype("uint8"))
    im = im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    keep = im.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
    return np.minimum(np.asarray(im), np.asarray(keep)).astype(np.float32) / 255.0


def new_matte(returned: Image.Image, bare: Image.Image, sel: Image.Image, original: Image.Image,
              reach: int = 10, step: int = 2, trim: bool = False) -> tuple[np.ndarray, dict]:
    """Which returned pixels are new material (0..1), and what was left out.

    The model redraws the whole crop, so coat and background come back a few pixels off from where
    the rig draws them. Inside the selection a pixel is new if it matches no bare-creature pixel
    nearby (a slightly moved back contour is still coat next to coat; a petal matches nothing).
    The model also does not stop at the selection edge. A shape it painted mostly outside would
    leave only a sliver inside, so it is left out whole; a shape that pokes slightly over the edge
    is trimmed there. trim=True (a property borrowed for growth that continues beyond the selection):
    every shape is cut at the selection edge instead, where the untouched growth carries on."""
    r = np.asarray(returned).astype(np.int16)
    inside = np.asarray(sel) > 127
    a_in = _unmatched(r, np.asarray(bare).astype(np.int16), reach, step)
    # outside the selection, new = neither what was there nor the bare creature (the model often
    # clears old growth beyond the edge too; that uncovered coat is not a new shape)
    a_out = np.minimum(a_in, _unmatched(r, np.asarray(original).astype(np.int16), reach, step))
    new = np.where(inside, a_in, a_out) > 0.5
    lab, n = atlas._components(new)
    keep = np.zeros(new.shape, bool)
    kept = dropped = 0
    for i in range(1, n + 1):
        m = lab == i
        if int(m.sum()) < 12:
            continue
        if not trim and int((m & ~inside).sum()) > 0.25 * int(m.sum()):     # mostly outside: only a sliver would remain
            dropped += 1
        else:
            keep |= m
            kept += 1
    grow = np.asarray(Image.fromarray((keep * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3))) > 0   # soft rim
    return a_in * grow * inside, {"shapes_kept": kept, "shapes_left_out_mostly_outside": dropped}


def borrowed_colour(returned: Image.Image, bare: Image.Image, sel: Image.Image, original: Image.Image,
                    backdrop, reach: int = 10, step: int = 2) -> tuple[np.ndarray, np.ndarray, dict]:
    """For "trait: colour" mixes: the old growth keeps its own shapes and takes the colours the model painted.

    The model does recolour the growth, but it also redraws it a little elsewhere and moves the coat's
    edge, so its pixels cannot be laid over the old ones. Its colours can: the model's newly painted
    pixels, ordered from dark to light, give a colour ramp, and every pixel of the old growth inside the
    selection takes the ramp colour of its own rank from dark to light. Shape, place and shading of every
    blade stay exactly as they were. Returns (rgb, alpha 0..1, notes)."""
    r, o, b = (np.asarray(x).astype(np.int16) for x in (returned, original, bare))
    inside = np.asarray(sel) > 127
    painted = (np.minimum(_unmatched(r, o, reach, step), _unmatched(r, b, reach, step)) > 0.5)         & (np.abs(r - np.array(backdrop, np.int16)).max(-1) >= 48)
    lab, n = atlas._components(painted)
    for i in range(1, n + 1):                                  # specks are not growth
        if int((lab == i).sum()) < 60:
            painted[lab == i] = False
    if int(painted.sum()) < 400:
        raise ValueError("모델이 새 색으로 그린 부분을 찾지 못했습니다. 열매는 쓰지 않았습니다. 다시 시도해 주세요.")
    lum = lambda x: (x.astype(np.float32) * (0.299, 0.587, 0.114)).sum(-1)
    src = r[painted][np.argsort(lum(r[painted]), kind="stable")].astype(np.float32)
    bins = 48
    ramp = np.stack([c.mean(0) for c in np.array_split(src, bins)])
    alpha = _unmatched(o, b, reach, step) * inside                # the old growth as the page drew it
    old = alpha > 0
    rank = np.zeros(inside.shape, np.float32)
    order = np.argsort(lum(o[old]), kind="stable")
    q = np.empty(len(order), np.float32)
    q[order] = np.linspace(0, bins - 1, len(order), dtype=np.float32)
    rank[old] = q
    lo = np.floor(rank).astype(int)
    hi = np.minimum(lo + 1, bins - 1)
    f = (rank - lo)[..., None]
    rgb = np.where(old[..., None], ramp[lo] * (1 - f) + ramp[hi] * f, r).clip(0, 255).astype("uint8")
    return rgb, alpha.astype(np.float32), {"kind": "old shapes, model's colours", "model_painted_px": int(painted.sum()),
                                           "old_growth_px_recoloured": int(old.sum()), "shapes_kept": 1, "shapes_left_out_mostly_outside": 0,
                                           "ramp_dark_mid_light": [[int(v) for v in ramp[i]] for i in (0, bins // 2, bins - 1)]}


def rooting(alpha: np.ndarray, bare: Image.Image, sel: Image.Image) -> dict:
    """Do the new stems stand on the creature? A stem foot is the lower end of a thin (<= 9 px wide)
    run of new pixels with nothing new under it. Each foot is on the coat (rooted), over plain
    background (floating), or on the bottom edge of the selection (cut there by the selection)."""
    new = alpha > 0.5
    coat = np.abs(np.asarray(bare).astype(np.int16) - np.array(PAPER, np.int16)).max(axis=2) > 24
    inside = np.asarray(sel) > 127
    h, w = new.shape
    feet = []          # (x_start, x_end, y)
    for y in range(h - 4):
        row, x = new[y], 0
        while x < w:
            if not row[x]:
                x += 1
                continue
            x0 = x
            while x < w and row[x]:
                x += 1
            if x - x0 <= 9 and not new[y + 1:y + 4, x0:x].any() and new[max(0, y - 6):y, x0:x].any():
                feet.append((x0, x, y))
    out = {"stem_feet": len(feet), "stem_feet_on_coat": 0, "stem_feet_over_background": 0, "stem_feet_cut_by_selection_edge": 0}
    for x0, x1, y in feet:
        xm = (x0 + x1) // 2
        if not inside[min(h - 1, y + 3), xm]:
            out["stem_feet_cut_by_selection_edge"] += 1
        elif coat[y, xm]:
            out["stem_feet_on_coat"] += 1
        else:
            out["stem_feet_over_background"] += 1
    return out


def _png(data_url: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1])))


def _url(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def inpaint(cid: str, body: dict) -> dict:
    """Mask inpainting on a rendered frame. The browser sends the frame it shows (cropped around the
    selection), the same crop without the slot's material, and the selection. The model repaints the
    crop; only what it painted inside the selection and that is not already the bare creature comes
    back as a transparent patch, which the browser binds to the slot layer."""
    folder = DATA / cid
    creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    species = rig.load_species(creature["species"])
    arch = atlas.load_archetype(creature["archetype"])
    mix = check_mix(body.get("mix"), creature) if body.get("mix") is not None else None
    material = (creature.get("recipe", {}).get("back") or {}).get("material") if mix else str(body.get("material"))
    if not mix and material not in kits.UNIT:
        raise ValueError("this ingredient cannot be painted in")
    if mix:                                              # a short wallet never costs an API call
        wallet.need({mix["secondary"]: mix_cost(creature, "back", mix["secondary"])}, _names())
    replay = body.get("replay_of")
    if replay is not None:
        if type(replay) is not int or replay < 1 or not (folder / "inpaint" / f"{replay}_returned.png").exists():
            raise ValueError("unknown stored call")
        if type(body.get("use_stored_return", False)) is not bool:
            raise ValueError("bad replay options")
    if replay and "frame" not in body:
        frame = bare = Image.new("RGB", (16, 16))
        sel = Image.new("L", (16, 16))
    else:
        raw = [_png(body[k]) for k in ("frame", "bare", "mask")]        # headers only so far
        if any(im.format != "PNG" or im.size != raw[0].size or im.size[0] != im.size[1] or not 64 <= im.size[0] <= 1536 for im in raw):
            raise ValueError("bad crop")
        frame, bare, sel = raw[0].convert("RGB"), raw[1].convert("RGB"), raw[2].convert("L")
        if int((np.asarray(sel) > 127).sum()) < 200:
            raise ValueError("고른 범위가 너무 작습니다. 조금 더 넓게 칠해 주세요.")
    p = mix_prompt(material, mix, "back", species.get("coat")) if mix else inpaint_prompt(material, "back", species.get("coat"))
    model = body.get("model") or MODEL_DETAIL
    complexity = body.get("complexity")
    if model not in (MODEL_FIRST, MODEL_DETAIL) or complexity not in (None, "low", "medium", "high"):
        raise ValueError("bad model options")
    same_inputs = None
    if replay:          # comparison runs: the stored original, mask and prompt of an earlier call, bit for bit
        src = folder / "inpaint"
        saved = [Image.open(src / f"{int(replay)}_{n}.png") for n in ("original", "bare", "selection")]
        same_inputs = {n: bool(a.size == b.size and np.array_equal(np.asarray(a.convert(b.mode)), np.asarray(b)))
                       for n, a, b in zip(("original", "bare", "mask"), saved, (frame, bare, sel))}
        frame, bare, sel = saved[0].convert("RGB"), saved[1].convert("RGB"), saved[2].convert("L")
        p = (src / f"{int(replay)}_prompt.txt").read_text(encoding="utf-8")
    side = frame.size[0]
    t = time.time()
    up = lambda im, r: im.resize((1024, 1024), r)
    if replay and body.get("use_stored_return"):        # the earlier call's own answer, composited again (no API call)
        out = Image.open(folder / "inpaint" / f"{int(replay)}_returned.png")
        old = folder / "inpaint" / f"{int(replay)}_meta.json"
        old_meta = json.loads(old.read_text(encoding="utf-8")) if old.exists() else {}
        meta = {"model": old_meta.get("model", MODEL_DETAIL),
                "params": old_meta.get("params", {"note": "stored return of the earlier call; parameters not recorded then"}),
                "api_seconds": None, "params_refused_by_model": []}
    else:
        out, meta = imageapi.edit(p, up(frame, Image.LANCZOS), up(sel, Image.BILINEAR), size="1024x1024",
                                  quality="high", model=model, complexity=complexity)
    returned = out.convert("RGB").resize((side, side), Image.LANCZOS)
    overlay = bool(mix and mix["mode"] == "look")
    backdrop = body.get("backdrop")
    if backdrop is not None and not (isinstance(backdrop, list) and len(backdrop) == 3 and all(isinstance(v, int) and 0 <= v <= 255 for v in backdrop)):
        raise ValueError("bad backdrop")
    if backdrop is not None:      # the model must leave the backdrop alone, or pale growth cannot be told from it
        flat = (np.abs(np.asarray(bare).astype(int) - backdrop).max(-1) < 4) & (np.asarray(sel) < 128)
        if flat.sum() > 500 and np.abs(np.median(np.asarray(returned)[flat], axis=0) - backdrop).max() > 30:
            raise ValueError("모델이 배경까지 다시 칠해 결과를 쓸 수 없습니다. 열매는 쓰지 않았습니다. 다시 시도해 주세요.")
    pixels = np.asarray(returned)
    if mix and mix["mode"] == "trait" and mix["attr"] == "color":
        if backdrop is None:
            raise ValueError("bad backdrop")
        pixels, alpha, shapes = borrowed_colour(returned, bare, sel, frame, backdrop)
    elif overlay:
        alpha, shapes = added_matte(returned, bare, sel, frame, backdrop)
    else:
        alpha, shapes = new_matte(returned, bare, sel, frame, trim=bool(mix))
    shapes.update(rooting(alpha, bare, sel))
    patch = np.dstack([pixels, (alpha * 255).astype("uint8")])
    patch_im = Image.fromarray(patch, "RGBA")
    (folder / "inpaint").mkdir(exist_ok=True)
    with lock(cid):                                   # one call number per call, even when two finish together
        n = 1
        while (folder / "inpaint" / f"{n}_prompt.txt").exists():
            n += 1
        (folder / "inpaint" / f"{n}_prompt.txt").write_text(p, encoding="utf-8")
    for name, im in (("original", frame), ("bare", bare), ("selection", sel), ("returned", returned), ("patch", patch_im)):
        im.save(folder / "inpaint" / f"{n}_{name}.png")
    (folder / "inpaint" / f"{n}_meta.json").write_text(json.dumps({**meta, "replay_of": replay, "shapes": shapes, "mix": mix}, indent=1), encoding="utf-8")
    charge = _quote(cid, creature, mix, n) if mix else None
    return {"mix": mix, "overlay": overlay, "charge": charge, "material": material,
            "returned": _url(returned), "patch": _url(patch_im), "prompt": p, "model": meta["model"], "call": n,
            "replay_of": replay, "browser_inputs_identical_to_stored": same_inputs,
            "stored": {"bare": _url(bare), "mask": _url(sel)} if replay else None,
            "params_refused_by_model": meta["params_refused_by_model"],
            "api_seconds": meta["api_seconds"], "seconds": round(time.time() - t, 1), "mask_sent": True,
            "params": meta["params"], "new_pixels_in_selection": int((alpha > 0.5).sum()), "shapes": shapes}


def _quote(cid: str, creature: dict, mix: dict, call=None, slot: str = "back") -> dict:
    """A token for one result that uses a secondary fruit. Nothing is taken yet: the fruit is charged
    when the page saves the applied result."""
    folder, token = DATA / cid, uuid.uuid4().hex
    with lock(cid):
        c = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
        c.setdefault("pending", {})[token] = {"slot": slot, "secondary": mix["secondary"], "call": call,
                                              "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        for old in list(c["pending"])[:-12]:             # results that were never applied
            del c["pending"][old]
        rig.save_creature(c, folder)
    return {"token": token, "fruit": mix["secondary"], "amount": mix_cost(creature, slot, mix["secondary"])}


def quote_mix(cid: str, body: dict) -> dict:
    """For a mix the page carries out itself (recolouring needs no drawing): the same check and token."""
    creature = json.loads((DATA / cid / "creature.json").read_text(encoding="utf-8"))
    slot = str(body.get("slot", "back"))
    mix = check_mix(body.get("mix"), creature, slot)
    wallet.need({mix["secondary"]: mix_cost(creature, slot, mix["secondary"])}, _names())
    return {"mix": mix, "charge": _quote(cid, creature, mix, slot=slot)}


# ---------------------------------------------------------------- layout: the model proposes, the pieces stay ours
# The model sees the part as it is now (with what the main fruit grew there) and the secondary fruit's own pieces, and
# answers with marks only: one flat ellipse where each piece should go. How many, where, how large, how tilted and
# whether in front of or tucked into the growth is its proposal; the drawing is done with the recorded pieces.
SITS = {"lie": "lying on", "stand": "standing on", "hang": "hanging from the underside of"}
MARK = {"front": ("magenta", "#FF00FF"), "tucked": ("cyan", "#00FFFF")}


def layout_prompt(main_id: str | None, fruit: str, posture: str, slot: str, arch: dict, materials: dict) -> str:
    spec = arch["rig"]["slots"][slot]
    site = spec.get("site") or {}
    what = kits.unit(fruit, kits.GROUP[posture], materials)
    grows = (f"This creature's {spec.get('label_en', slot)} already carries this: {materials[main_id]['slots'].get(slot) or materials[main_id]['attrs']['form']}. "
             if main_id else f"This is the creature's {spec.get('label_en', slot)}. ")
    shape = ("It is a rounded surface seen from the side: things rest on the part that faces up, near its upper edge. " if site.get("shape") != "branch"
             else "It is a branching beam: things sit on the sides of the beams that face up, or hang under them. ")
    return ("TASK\nThe first image is a creature. " + grows + shape +
            f"We are going to add several of these, {SITS[posture]} that part, so that the two look like they belong together: {what}. "
            "The second image shows the actual pieces that will be used.\n"
            "Do NOT draw them. Only plan the arrangement on the first image. For each piece paint ONE flat ellipse exactly over "
            "the place it would cover: as large as the whole piece should appear there (vary the sizes a little, the way a "
            "natural arrangement has one or two larger ones and some smaller), tilted the way it would rest on the part.\n"
            f"Use pure {MARK['front'][0]} ({MARK['front'][1]}) for a piece that sits in front of what already grows there, fully "
            f"visible, and pure {MARK['tucked'][0]} ({MARK['tucked'][1]}) for a piece tucked in among it, so that what grows there "
            "partly crosses in front of it. Choose the number (three to seven), the places, the sizes and which are in front or "
            "tucked in for a natural, pleasing arrangement: grouped unevenly rather than evenly spaced, every piece touching "
            "the part, none floating in the air, none on the head, legs or any other part.\n\n"
            "RULES\nReturn the first image with only the ellipses added: every other pixel stays exactly as it is. The "
            "ellipses are flat colour with a crisp edge, no shading, no outline, no text, and they do not touch each other.")


def read_marks(marked: Image.Image) -> list[dict]:
    """The ellipses the model painted, in pixels of the image: centre, both axes, tilt, lowest and highest point, depth."""
    a = np.asarray(marked.convert("RGB")).astype(int)
    tests = {"front": (a[..., 0] > 185) & (a[..., 2] > 185) & (a[..., 1] < 125),
             "tucked": (a[..., 0] < 125) & (a[..., 1] > 185) & (a[..., 2] > 185)}
    out = []
    for depth, hit in tests.items():
        if depth == "tucked":       # the model paints these behind the growth, so blades cut them into slivers: join them again
            near = np.asarray(Image.fromarray((hit * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(23))) > 127
            lab, n = atlas._components(near)
            lab = np.where(hit, lab, 0)
        else:
            lab, n = atlas._components(hit)
        for i in range(1, n + 1):
            ys, xs = np.nonzero(lab == i)
            if len(xs) < 0.00012 * a.shape[0] * a.shape[1]:
                continue
            if depth == "tucked":   # partly hidden: its outline is all that is known
                x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
                out.append({"cx": float(x0 + x1) / 2, "cy": float(y0 + y1) / 2, "wide": float(max(x1 - x0, y1 - y0) + 1),
                            "tall": float(min(x1 - x0, y1 - y0) + 1), "rot": 0.0 if x1 - x0 >= y1 - y0 else 90.0,
                            "top": float(y0), "bottom": float(y1), "depth": depth, "px": int((x1 - x0 + 1) * (y1 - y0 + 1) * 0.785)})
                continue
            cx, cy = xs.mean(), ys.mean()
            w, v = np.linalg.eigh(np.cov(np.vstack([xs - cx, ys - cy])))
            major = v[:, 1] if v[0, 1] >= 0 else -v[:, 1]
            ang = math.degrees(math.atan2(major[1], major[0]))
            ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
            wide, tall = 4 * math.sqrt(max(w[1], 1e-6)), 4 * math.sqrt(max(w[0], 1e-6))
            if len(xs) < 0.6 * math.pi * wide * tall / 4:       # not a filled ellipse (a ring, a streak along an edge)
                continue
            out.append({"cx": float(cx), "cy": float(cy), "wide": float(wide), "tall": float(tall), "rot": float(ang),
                        "top": float(ys.min()), "bottom": float(ys.max()), "depth": depth, "px": int(len(xs))})
    return sorted(out, key=lambda e: e["cx"])


def layout(cid: str, body: dict) -> dict:
    """Ask the model where the secondary fruit's pieces should go on a part. Returns marks in the pixels of the frame
    the page sent. Nothing is charged here and nothing of the creature changes."""
    folder = DATA / cid
    creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    arch = atlas.load_archetype(creature["archetype"])
    materials = prompt.load_materials()
    slot, fruit, posture = str(body.get("slot", "back")), body.get("material"), body.get("posture")
    if slot not in arch["rig"]["slots"] or posture not in kits.GROUP:
        raise ValueError("bad layout request")
    holds = (arch["rig"]["slots"][slot].get("site") or {}).get("holds") or ["stand", "lie"]
    if fruit not in materials or posture not in holds or not kits.unit(fruit, kits.GROUP[posture], materials):
        raise ValueError("이 열매는 이 부위에 그렇게 붙일 수 없습니다.")
    sheet = kits.kit_dir(fruit, kits.GROUP[posture], folder / "kits") / "sheet_raw.png"
    if not sheet.exists():
        raise ValueError("이 열매의 조각 그림이 아직 없습니다.")
    main = (creature.get("recipe", {}).get(slot) or {}).get("material")
    check_mix({"secondary": fruit, "mode": "look"}, creature, slot)
    model = body.get("model") or MODEL_LAYOUT
    if model not in (MODEL_FIRST, MODEL_DETAIL):
        raise ValueError("bad model")
    frame = _png(body.get("frame")).convert("RGB")
    if frame.width != frame.height or not 256 <= frame.width <= 1024:
        raise ValueError("bad frame")
    p = layout_prompt(main, fruit, posture, slot, arch, materials)
    up = frame.resize((1024, 1024), Image.LANCZOS)
    replay = body.get("replay_of")          # experiments: the same stored picture again (same pose), optionally the stored answer too
    if replay is not None:
        if not isinstance(replay, int) or isinstance(replay, bool) or not (folder / "layout" / f"{replay}_frame.png").exists():
            raise ValueError("no such layout call")
        up = Image.open(folder / "layout" / f"{replay}_frame.png").convert("RGB")
    if replay is not None and body.get("use_stored_return"):
        marked = Image.open(folder / "layout" / f"{replay}_marked.png")
        meta = {**json.loads((folder / "layout" / f"{replay}_call.json").read_text(encoding="utf-8"))["meta"], "replayed": replay, "api_seconds": 0}
    else:
        marked, meta = imageapi.edit(p, [up, Image.open(sheet).convert("RGB")], None, size="1024x1024", quality=body.get("quality") or QUALITY_LAYOUT, model=model)
    marked = marked.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    k = frame.width / 1024
    marks = [{**e, **{f: e[f] * k for f in ("cx", "cy", "wide", "tall", "top", "bottom")}} for e in read_marks(marked)]
    # how much of the picture outside the marks the model left alone (it was told to change nothing else)
    diff = np.abs(np.asarray(marked).astype(int) - np.asarray(up).astype(int)).max(axis=2)
    a = np.asarray(marked).astype(int)
    marked_px = ((a[..., 0] > 185) & (a[..., 2] > 185) & (a[..., 1] < 125)) | ((a[..., 0] < 125) & (a[..., 1] > 185) & (a[..., 2] > 185))
    kept = float(((diff < 40) & ~marked_px).sum() / max(1, (~marked_px).sum()))
    with lock(cid):
        d = folder / "layout"
        d.mkdir(exist_ok=True)
        n = len(list(d.glob("*_marked.png"))) + 1
        up.save(d / f"{n}_frame.png"); marked.save(d / f"{n}_marked.png")
        (d / f"{n}_call.json").write_text(json.dumps({"slot": slot, "main": main, "secondary": fruit, "posture": posture, "prompt": p,
                                                       "meta": meta, "marks": marks, "unchanged_share_outside_marks": round(kept, 4)},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    return {"call": n, "marks": marks, "model": meta["model"], "api_seconds": meta.get("api_seconds"),
            "api_seconds_with_retries": meta.get("api_seconds_with_retries"), "unchanged_share_outside_marks": round(kept, 4),
            "marked": f"/files/{cid}/layout/{n}_marked.png"}


TONE = {"blend": ("tone", "flat", "mix", "multiply", "screen"), "fade": ("whole", "tip", "base", "edge"), "select": ("paint", "object")}


def check_tone(tone) -> dict | None:
    """How a recolouring was done, as the page reports it (for the recipe card)."""
    if not isinstance(tone, dict):
        return None
    out = {k: tone.get(k) for k, allowed in TONE.items() if tone.get(k) in allowed}
    for k in ("reach", "strength", "objects"):
        if isinstance(tone.get(k), (int, float)) and not isinstance(tone.get(k), bool) and 0 <= tone[k] <= 1000:
            out[k] = tone[k]
    return out


def check_mix(mix, creature: dict, slot: str = "back") -> dict:
    """A secondary fruit and how it is used, as the page asked for it."""
    main = (creature.get("recipe", {}).get(slot) or {}).get("material")
    materials = prompt.load_materials()
    if not main:
        raise ValueError("이 부위에는 아직 주 열매가 없습니다. 먼저 주 열매로 연금해 주세요.")
    if not isinstance(mix, dict) or mix.get("secondary") not in materials or mix["secondary"] == main:
        raise ValueError("덧열매는 주 열매와 다른 열매여야 합니다.")
    if mix.get("mode") not in ("trait", "look") or (mix["mode"] == "trait" and mix.get("attr") not in ATTRS):
        raise ValueError("bad mix")
    return {"secondary": mix["secondary"], "mode": mix["mode"], "attr": mix["attr"] if mix["mode"] == "trait" else None}


def mix_cost(creature: dict, slot: str, secondary: str) -> int:
    """1 when this secondary fruit is new for the slot; drawing again with the one already paid is free."""
    r = creature.get("recipe", {}).get(slot) or {}       # `paid`: every secondary fruit already paid for on this part's main fruit
    return 0 if r.get("secondary") == secondary or secondary in r.get("paid", []) else wallet.COST["secondary"]


def record_edit(cid: str, body: dict) -> dict:
    folder = DATA / cid
    with lock(cid):
        creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
        edits = creature.setdefault("edits", [])
        if body.get("undo"):
            slot = body.get("slot")      # the part whose last edit was taken back; without it, the last edit of all
            at = next((i for i in range(len(edits) - 1, -1, -1) if not slot or edits[i].get("slot") == slot), None)
            if at is not None:
                edits.pop(at)
        else:
            rec = {k: body.get(k) for k in ("slot", "material", "method", "model", "margin_px", "selection_texels", "pieces_added",
                                             "changed_outside_selection_px", "changed_inside_selection_px")}
            rec["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            edits.append(rec)
        rig.save_creature(creature, folder)
    return {"edits": edits}


class Conflict(Exception):
    pass


def _layer_png(data_url, size) -> bytes:
    """The bytes of a PNG the page sent, after checking it is one and has the slot layer's size."""
    if not isinstance(data_url, str) or not data_url.startswith("data:image/png;base64,"):
        raise ValueError("저장할 그림의 형식이 맞지 않습니다.")
    try:
        raw = base64.b64decode(data_url.split(",", 1)[1], validate=True)
        im = Image.open(io.BytesIO(raw))
        ok = im.format == "PNG" and list(im.size) == list(size)
        im.load()
    except Exception:
        raise ValueError("저장할 그림을 읽지 못했습니다.") from None
    if not ok:
        raise ValueError("저장할 그림의 크기가 이 개체의 등 레이어와 다릅니다.")
    return raw


ARRANGE = ("scatter", "tile", "line", "nestle", "ai", "swap")
PIECE_ID = re.compile(r"^[a-z0-9_]{1,24}$")


def _check_ops(ops: list, size, prefix: str, slot: str, creature: dict, materials: dict, kit_sprites: dict, files: dict) -> list:
    """The edit history of one part as the page sent it: checked, cleaned, its pictures added to `files`."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e5
    meta = []
    named, gone = set(), set()      # the pieces of this part so far, by name, and those already taken out
    for i, op in enumerate(ops, 1):
        if not isinstance(op, dict) or op.get("material") not in (None, *materials) or op.get("method") not in ("pieces", "inpaint", "recolor", "swap"):
            raise ValueError("bad edit record")
        pieces = op.get("pieces") or []
        if not isinstance(pieces, list) or len(pieces) > 400:
            raise ValueError("bad edit record")
        clean = []
        for q in pieces:
            if not (isinstance(q, dict) and q.get("sprite") in kit_sprites.get(q.get("material"), ()) and isinstance(q.get("root"), list)
                    and len(q["root"]) == 2 and all(num(v) for v in q["root"]) and num(q.get("height"))):
                raise ValueError("bad edit record")
            one = {"sprite": q["sprite"], "material": q["material"], "root": q["root"], "height": q["height"],
                   "flip": bool(q.get("flip")), "row": "edit"}
            one.update({k: q[k] for k in ("rot", "sink", "foot", "z") if num(q.get(k))})      # how it sits on the part
            if q.get("posture") in kits.GROUP:
                one["posture"] = q["posture"]
            if isinstance(q.get("id"), str) and PIECE_ID.match(q["id"]):      # its own name: a later edit can point at it
                one["id"] = q["id"]
            clean.append(one)
        before = set(named)
        for j, one in enumerate(clean):
            name = one.get("id") or f"e{int(op['n']) if num(op.get('n')) and op.get('n') else i}_{j}"      # as the page names a piece kept without one
            if name in named:
                raise ValueError("bad edit record")
            named.add(name)
        swap = None
        if op["method"] == "swap":       # one piece taken out (named, never deleted from its own edit) and one put in its place
            sw = op.get("swap") if isinstance(op.get("swap"), dict) else {}
            out = sw.get("out")
            # one piece, there before this edit (m_<n>: a piece of the part's own layout, which is not in this history) and not taken out already
            if not (isinstance(out, list) and len(out) == 1 and isinstance(out[0], str) and PIECE_ID.match(out[0])
                    and (out[0] in before or re.match(r"^m_\d+$", out[0])) and out[0] not in gone
                    and len(clean) == 1 and "id" in clean[0] and op.get("patch") and sw.get("from") in (None, *materials)):
                raise ValueError("bad edit record")
            gone.add(out[0])
            swap = {"out": out, "from": sw.get("from")}
        place = op.get("place") if isinstance(op.get("place"), dict) else None
        rec = {"material": op.get("material"), "method": op["method"], "margin": op.get("margin") if num(op.get("margin")) else 0,
               "model": str(op.get("model"))[:60] if op.get("model") else None, "pieces": clean,
               "stroke": f"{prefix}op{i}_stroke.png", "patch": None, "overlay": bool(op.get("overlay")),
               "recolor": op["method"] == "recolor", "tone": check_tone(op.get("tone")),
               "tuck": bool(op.get("tuck")),
               "among": bool(op.get("among")), "slot": slot, "n": int(op["n"]) if num(op.get("n")) else 0, "swap": swap,
               "place": {"arrange": place.get("arrange"), "posture": place.get("posture")}
               if place and place.get("arrange") in ARRANGE and place.get("posture") in kits.GROUP else None,
               "mix": check_mix(op["mix"], creature, slot) if op.get("mix") else None,
               "charge": op["charge"] if isinstance(op.get("charge"), str) and re.match(r"^[0-9a-f]{32}$", op["charge"]) else None,
               "check": {k: v for k, v in (op.get("check") or {}).items() if k in (
                   "changed_outside_selection_px", "changed_inside_selection_px", "selection_texels") and num(v)}}
        files[rec["stroke"]] = _layer_png(op.get("stroke"), size)
        if op.get("patch"):
            rec["patch"] = f"{prefix}op{i}_patch.png"
            files[rec["patch"]] = _layer_png(op["patch"], size)
        if swap:                         # the shadows it changed have an area and a picture of their own
            for k in ("estroke", "epatch"):
                rec[k] = f"{prefix}op{i}_{k}.png"
                files[rec[k]] = _layer_png(op.get(k), size)
        meta.append(rec)
    return meta


def save_state(cid: str, body: dict) -> dict:
    """Keep what the user last finished: the edit history of the back slot and the finished layers.

    Files go into a new folder first; swapping creature.json is the one moment the save takes effect,
    so a save that fails half way leaves the previous one untouched."""
    folder = DATA / cid
    with lock(cid):
        creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
    layer = next((l for l in creature["layers"] if l["id"] == "back:material"), None)
    if layer is None:
        raise ValueError("이 개체에는 고칠 수 있는 등 슬롯이 없습니다.")
    ops = body.get("ops")
    if not isinstance(ops, list) or len(ops) > 60:
        raise ValueError("고친 횟수가 저장할 수 있는 한도(60번)를 넘었습니다. 되돌리기로 줄인 뒤 다시 저장해 주세요.")
    if type(body.get("rev")) is not int or type(body.get("hash")) is not int:
        raise ValueError("bad save request")
    materials = prompt.load_materials()
    kit_sprites: dict = {}                              # every piece this creature has drawings for, however it attaches
    for d in (folder / "kits").glob("*__*"):
        if (d / "kit.json").exists() and d.name.split("__")[1] in kits.GROUP.values():
            kit_sprites.setdefault(d.name.split("__")[0], set()).update(json.loads((d / "kit.json").read_text(encoding="utf-8"))["sprites"])
    slots = atlas.load_archetype(creature["archetype"])["rig"]["slots"]
    files = {"material.png": _layer_png(body.get("material_png"), layer["size"]),
             "effect.png": _layer_png(body.get("effect_png"), layer["size"])}
    meta = _check_ops(ops, layer["size"], "", "back", creature, materials, kit_sprites, files)
    parts, sent = [], body.get("parts") or []
    if not isinstance(sent, list) or len(sent) > 6:
        raise ValueError("bad save request")
    for k, q in enumerate(sent):                        # other parts that carry decorations: one canvas over each of their sprites
        on = next((l for l in creature["layers"] if isinstance(q, dict) and l["id"] == q.get("id") and not l.get("hidden")
                   and l.get("slot") in slots and l.get("slot") != "back"), None)
        size = q.get("size") if isinstance(q, dict) else None
        if on is None or not (isinstance(size, list) and len(size) == 2 and all(type(v) is int and 16 <= v <= 2600 for v in size)):
            raise ValueError("bad save request")
        if not isinstance(q.get("ops"), list) or len(q["ops"]) > 60:
            raise ValueError("bad save request")
        files[f"p{k}_material.png"] = _layer_png(q.get("material_png"), size)
        files[f"p{k}_effect.png"] = _layer_png(q.get("effect_png"), size)
        if "hash" in q and type(q["hash"]) is not int:
            raise ValueError("bad save request")
        parts.append({"id": on["id"], "slot": on["slot"], "size": size, "material": f"p{k}_material.png", "effect": f"p{k}_effect.png",
                      **({"hash": q["hash"]} if "hash" in q else {}),      # this part's own layers: checked when it is restored without the back
                      "ops": _check_ops(q["ops"], size, f"p{k}_", on["slot"], creature, materials, kit_sprites, files)})
    with lock(cid):
        creature = json.loads((folder / "creature.json").read_text(encoding="utf-8"))
        now = (creature.get("saved") or {}).get("rev", creature.get("rev_base", 0))
        if body["rev"] != now:       # another window saved since this page loaded: do not overwrite it silently
            raise Conflict("다른 창에서 이 개체를 더 나중에 저장했습니다. 새로고침하면 그 모습이 열립니다 (이 창에서 고친 내용은 저장되지 않았습니다).")
        rev = now + 1
        tmp, final = folder / f"saved.tmp{uuid.uuid4().hex[:8]}", folder / "saved" / str(rev)
        # The applied results arrive here: this is where a secondary fruit is paid, once per result.
        paid, charges, recipe = [], creature.setdefault("charges", {}), creature.setdefault("recipe", {})
        try:
            for rec in [*meta, *(r for q in parts for r in q["ops"])]:
                token, slot = rec["charge"], rec["slot"]
                if not rec["mix"] or not token or f"{cid}:mix:{token}" in charges:
                    continue                                # no fruit involved, or already paid
                if token not in creature.get("pending", {}):
                    # Not a result this server is still holding (made long ago and pushed out by newer ones, or made for a
                    # part that was alchemized anew since): free only if this fruit was already paid for on this part.
                    if mix_cost(creature, slot, rec["mix"]["secondary"]) > 0:
                        raise Conflict("이 조합 결과는 너무 오래되어 쓸 수 없습니다. 새로고침한 뒤 다시 조합해 주세요 (열매는 쓰이지 않았습니다).")
                    continue
                key, fruit = f"{cid}:mix:{token}", rec["mix"]["secondary"]
                amount = mix_cost(creature, slot, fruit)
                if wallet.charge(key, {fruit: amount}, f"{slot} secondary", _names()):
                    paid.append(key)
                charges[key] = {"slot": slot, "items": {fruit: amount}, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
                slot_recipe = recipe.setdefault(slot, {})
                slot_recipe["secondary"] = fruit
                if fruit not in slot_recipe.setdefault("paid", []):     # undoing and applying the same two fruits again stays free
                    slot_recipe["paid"].append(fruit)
                spent = slot_recipe.setdefault("spent", {"main": wallet.COST["main"], "secondary": 0})
                spent["secondary"] = spent.get("secondary", 0) + amount
                creature["pending"].pop(token, None)
        except (wallet.Short, Conflict):
            for key in paid:
                wallet.refund(key)
            raise
        # The recipe names the secondary fruit that is on the part now: the one of the newest edit still there. A fruit
        # whose edit was undone stays in `paid` (using it again there is free) but is no longer shown as what the part carries.
        newest: dict = {}
        order: dict = {}      # a part with two surfaces (both ears) keeps one history per surface: the newest is by the edit's own number
        for at, rec in enumerate([*meta, *(r for q in parts for r in q["ops"])]):
            if rec.get("mix") and rec["mix"].get("secondary") and (rec.get("n") or 0, at) >= order.get(rec["slot"], (-1, -1)):
                order[rec["slot"]] = (rec.get("n") or 0, at)
                newest[rec["slot"]] = rec["mix"]["secondary"]
        for slot_name, slot_recipe in recipe.items():
            if isinstance(slot_recipe, dict):
                if slot_name in newest:
                    slot_recipe["secondary"] = newest[slot_name]
                elif "secondary" in slot_recipe:
                    if slot_recipe["secondary"] not in slot_recipe.setdefault("paid", []):
                        slot_recipe["paid"].append(slot_recipe["secondary"])
                    del slot_recipe["secondary"]
        try:
            tmp.mkdir()
            for name, raw in files.items():
                (tmp / name).write_bytes(raw)
            final.parent.mkdir(exist_ok=True)
            if final.exists():
                shutil.rmtree(final)
            tmp.rename(final)
            creature["saved"] = {"rev": rev, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "dir": f"saved/{rev}/", "hash": body["hash"],
                                 "material": "material.png", "effect": "effect.png", "ops": meta,
                                 **({"parts": parts} if parts else {})}
            rig.save_creature(creature, folder)          # <- the save takes effect here
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.rmtree(final, ignore_errors=True)
            for key in paid:                              # not saved: not paid
                wallet.refund(key)
            raise
        for old in (folder / "saved").iterdir():        # earlier saves are no longer referenced
            if old.name != str(rev):
                shutil.rmtree(old, ignore_errors=True)
    return {"rev": rev, "at": creature["saved"]["at"], "edits": len(meta) + sum(len(q["ops"]) for q in parts), "wallet": wallet.view(),
            "recipe": creature["recipe"], "charged": [charges[k] for k in paid]}


def mine(limit: int | None = 12) -> list[dict]:
    """Creatures made in this workshop, newest first, for the "open again" list."""
    out = []
    for f in DATA.glob("*/creature.json"):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        saved = c.get("saved") or {}
        out.append({"id": f.parent.name, "species": c.get("species"),
                    "recipe": {k: v.get("material") for k, v in (c.get("recipe") or {}).items()},
                    "edits": [o.get("material") for o in [*saved.get("ops", []), *(o for q in saved.get("parts", []) for o in q.get("ops", []))]], "saved_at": saved.get("at"),
                    "made_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(f.parent.stat().st_ctime)),
                    "order": max(f.stat().st_mtime, f.parent.stat().st_ctime)})
    return sorted(out, key=lambda c: -c["order"])[:limit]


def newest(creatures: list[dict]) -> dict:
    """The newest creature of each species: the one that comes out when the player swaps to that species."""
    out: dict = {}
    for c in creatures:
        out.setdefault(c["species"], c)
    return out


TYPES = {".png": "image/png", ".json": "application/json", ".html": "text/html; charset=utf-8", ".txt": "text/plain; charset=utf-8"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[workshop] " + fmt % args + "\n")

    def send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html", "/lab"):
            return self.send(200, PAGE.read_bytes(), TYPES[".html"])
        if path == "/api/catalog":
            return self.json(catalog())
        if path == "/api/creatures":
            every = mine(None)      # one reading of the store for both answers
            return self.json({"creatures": every[:12], "newest": newest(every)})
        if path == "/api/wallet":
            return self.json(wallet.view())
        if path == "/api/stats":
            return self.json({"image_api_calls": imageapi.CALLS})
        m = re.match(r"^/api/creatures/([a-z0-9_]+)$", path)
        if m and (DATA / m[1] / "creature.json").exists():
            return self.json(bundle(m[1]))
        if m:
            return self.json({"error": "이 링크의 개체를 찾지 못했습니다. 지워졌거나 주소가 잘못되었습니다."}, 404)
        m = re.match(r"^/ui/(kit\.css|icons\.svg|title_mixterin\.png|tool_[a-z]+\.png)$", path)             # the game view's UI kit
        if m:
            return self.send(200, (ROOT / "app" / "ui" / m[1]).read_bytes(), "text/css; charset=utf-8" if m[1].endswith(".css") else TYPES[".png"] if m[1].endswith(".png") else "image/svg+xml")
        m = re.match(r"^/avatar/([a-z0-9_]+\.png)$", path)     # the avatar's parts on the island
        if m:
            f = ROOT / "assets" / "avatar" / m[1]
            if f.is_file():
                return self.send(200, f.read_bytes(), TYPES[".png"])
        m = re.match(r"^/duet/((?:art/|audio/)?[a-z0-9_]+\.(png|jpg|js|flac))$", path)     # the mixing film (app/duet): its scripts, its pictures, its sound
        if m and (ROOT / "app" / "duet" / m[1]).is_file():
            return self.send(200, (ROOT / "app" / "duet" / m[1]).read_bytes(),
                             {"png": TYPES[".png"], "jpg": "image/jpeg", "js": "text/javascript; charset=utf-8", "flac": "audio/flac"}[m[2]])
        m = re.match(r"^/art/([a-z0-9_]+\.png)$", path)          # the island and tray pictures
        if m and (ROOT / "assets" / "island" / m[1]).is_file():
            return self.send(200, (ROOT / "assets" / "island" / m[1]).read_bytes(), TYPES[".png"])
        m = re.match(r"^/files/([a-z0-9_]+)/([A-Za-z0-9_./-]+)$", path)
        if m:
            base = (DATA / m[1]).resolve()
            f = (base / m[2]).resolve()
            if DATA.resolve() in base.parents and base in f.parents and f.is_file() and f.suffix in TYPES:
                return self.send(200, f.read_bytes(), TYPES[f.suffix])
        self.json({"error": "not found"}, 404)

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            # Only this machine's own page may start work here (some of it costs money).
            host = (self.headers.get("Host") or "").split(":")[0]
            origin = self.headers.get("Origin")
            local = host in ("127.0.0.1", "localhost") and (not origin or re.match(r"^http://(127\.0\.0\.1|localhost)(:\d+)?$", origin))
            hosted = PUBLIC_HOST and re.fullmatch(PUBLIC_HOST, host) and (not origin or origin == "https://" + host)       # a deployment: its own page only
            if not (local or hosted):
                return self.json({"error": "forbidden"}, 403)
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0:
                self.close_connection = True
                return self.json({"error": "bad length"}, 400)
            if n > MAX_BODY:
                self.close_connection = True          # the body is not read: nothing may be acted on
                return self.json({"error": "request too large"}, 413)
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("bad request")
            if path == "/api/creatures":
                return self.json(new_creature(str(body.get("species", ""))))
            if path == "/api/wallet":                    # demo only: refill the starting stock
                if body.get("reset") is not True:
                    raise ValueError("bad request")
                return self.json(wallet.reset(island=body.get("island") is True))
            if path == "/api/harvest":
                return self.json(wallet.harvest(str(body.get("tree", ""))))
            m = re.match(r"^/api/creatures/([a-z0-9_]+)/(slots/([a-z_]+)|kits|edits|inpaint|save|quote|layout)$", path)
            if not m or not (DATA / m[1] / "creature.json").exists():
                return self.json({"error": "not found"}, 404)
            cid = m[1]
            material = body.get("material")
            if material is not None and not ID.match(str(material)):
                raise ValueError("bad ingredient id")
            if m[2] == "kits":
                slot = str(body.get("slot", "back"))
                if material not in slot_materials(slot, prompt.load_materials()):
                    raise ValueError("this ingredient cannot fill this slot")
                info = ensure_kit(cid, material, slot, bool(body.get("reuse")))
                return self.json({"kit": info, "bundle": bundle(cid)})
            if m[2] == "quote":
                return self.json(quote_mix(cid, body))
            if m[2] == "layout":
                return self.json(layout(cid, body))
            if m[2] == "inpaint":
                return self.json(inpaint(cid, body))
            if m[2] == "save":
                return self.json(save_state(cid, body))
            if m[2] == "edits":
                return self.json(record_edit(cid, body))
            if m[2].startswith("slots/") and "material" not in body:
                raise ValueError("missing material")
            return self.json(fill_slot(cid, m[3], material, bool(body.get("reuse")), body.get("request_id")))
        except wallet.Short as e:                       # before ValueError: Short is one
            self.json({"error": str(e), "short": True}, 402)
        except (ValueError, json.JSONDecodeError) as e:
            self.json({"error": str(e)}, 400)
        except Conflict as e:
            self.json({"error": str(e), "conflict": True}, 409)
        except imageapi.ApiError as e:
            # the upstream text can echo part of the key on auth errors: never pass it on
            self.json({"error": f"이미지 API가 요청을 처리하지 못했습니다 (HTTP {e.status})."}, 502)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            self.json({"error": "이미지 API에 연결하지 못했습니다. 잠시 뒤 다시 시도해 주세요."}, 504)
        except OSError as e:                            # disk full, folder not writable, file locked ...
            sys.stderr.write(f"[workshop] file error {type(e).__name__} {e.errno}\n")
            self.json({"error": f"서버가 파일을 쓰지 못했습니다 ({e.strerror or type(e).__name__}). 디스크 공간과 data 폴더의 쓰기 권한을 확인해 주세요."}, 507)
        except Exception as e:                          # always answer in JSON; details stay in the server log
            sys.stderr.write(f"[workshop] error {type(e).__name__}\n")
            self.json({"error": "서버에서 처리하지 못했습니다."}, 500)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    DATA.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"workshop: http://127.0.0.1:{port}/", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
