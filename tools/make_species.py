"""Put a species on an existing archetype: part sheet (one image API call) -> cut -> base package.

  python tools/make_species.py <species_id> sheet <reference.png>   draw the part sheet from a reference image
  python tools/make_species.py <species_id> sheet-text              draw it from the species' written design (original creatures)
  python tools/make_species.py <species_id> cut                     key and cut it into the archetype's parts
  python tools/make_species.py <species_id> build                   write assets/species/<id>/ and a rest-pose check

The species preset alchemy/species/<id>.json (where the parts join) must exist; the archetype's
bones, draw order, slots and clips are used as they are."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image  # noqa: E402

from alchemy import atlas, imageapi, prompt, rig  # noqa: E402

BG = (251, 246, 234)


def reference(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, BG + (255,))
    bg.alpha_composite(im)
    return bg.convert("RGB").resize((1024, 1024), Image.LANCZOS)


def sheet_prompt(arch: dict) -> str:
    cells = arch["sheet"]["cells"]
    lines = "\n".join(f"{i}. {cells[n]['ask']}." for i, n in enumerate(cells, 1))
    return (
        "TASK\nMake a sprite part sheet for a 2D cut-out animation rig of the creature in the first image. "
        "The second image is the layout: each grey shape marks where one separate body part goes. "
        "Paint each part in the place and at about the size of its grey shape, replacing the grey completely.\n\n"
        "PARTS (numbered in the reading order of the grey shapes: top row left to right, then the next row)\n" + lines + "\n\n"
        "RULES\nThe parts are disassembled: every part is a separate island with a clear gap of plain "
        f"background around it, and no part touches or overlaps another. Exactly {len(cells)} islands, nothing else. "
        "Same creature, same colours, same three-quarter view facing left and same relative scale as the "
        "first image, as if the creature had been taken apart. Each part is complete on its own: paint the "
        "regions that are hidden in the first image too.\n"
        "The background is one flat pure magenta (#FF00FF) everywhere, with no shadow, no gradient, "
        "no ground, no text, no labels and no outlines around the parts.\n\n"
        f"STYLE\n{prompt.style_block()}\n"
        "(Ignore the background and ground-shadow part of rule 2 here: the background must be flat magenta.)"
    )


def main():
    sid, step = sys.argv[1], sys.argv[2]
    species = rig.load_species(sid)
    arch = atlas.load_archetype(species["archetype"])
    work = ROOT / "out" / "species" / sid
    work.mkdir(parents=True, exist_ok=True)
    if step == "sheet":
        ref = reference(Path(sys.argv[3]))
        ref.save(work / "reference.png")
        p = sheet_prompt(arch)
        if species.get("design"):             # our own drawing of the species: the reference shows the build, the words say what to draw
            p = p.replace("\n\nPARTS", "\nThe first image is a reference for the creature's build and proportions only. Draw it anew: "
                          + species["design"] + " " + species.get("style_note", "") + "\n\nPARTS", 1)
        (work / "sheet_prompt.txt").write_text(p, encoding="utf-8")
        im, meta = imageapi.edit(p, [ref, atlas.layout_guide(arch["sheet"])], size="1536x1024")
        (work / "sheet_meta.json").write_text(json.dumps(meta), encoding="utf-8")
        im.save(work / "sheet_raw.png")
        print(im.size, meta["model"])
    elif step == "sheet-text":                # an original creature: drawn from the species' written design, one call
        p = sheet_prompt(arch).replace(
            "of the creature in the first image. The second image is the layout",
            "of this creature: " + species["design"] + " The image is the layout").replace(
            "Same creature, same colours, same three-quarter view facing left and same relative scale as the first image, as if the creature had been taken apart.",
            "One and the same creature in every part: the same colours, the same three-quarter view facing left and the same relative scale, as if it had been taken apart.").replace(
            "paint the regions that are hidden in the first image too", "paint the regions the other parts would hide too")
        assert "first image" not in p, "the sheet prompt wording changed"
        (work / "sheet_prompt.txt").write_text(p, encoding="utf-8")
        im, meta = imageapi.edit(p, atlas.layout_guide(arch["sheet"]), size="1536x1024")
        im.save(work / "sheet_raw.png")
        (work / "sheet_meta.json").write_text(json.dumps(meta), encoding="utf-8")
        print(im.size, meta["model"], "requests so far in this process:", imageapi.CALLS)
    elif step == "cut":
        raw = Image.open(work / "sheet_raw.png")
        if raw.size != tuple(arch["sheet"]["size"]):
            raw = raw.resize(tuple(arch["sheet"]["size"]), Image.LANCZOS)
        parts, report = atlas.cut(atlas.key_alpha(raw), arch["sheet"])
        (work / "parts").mkdir(exist_ok=True)
        for name, im in parts.items():
            im.save(work / "parts" / f"{name}.png")
        print(json.dumps({"empty_cells": report["empty_cells"], "straddling": report["straddling"],
                          "sizes": {n: im.size for n, im in parts.items()}}))
    elif step == "build":
        out = ROOT / "assets" / "species" / sid
        parts = {p.stem: Image.open(p).convert("RGBA") for p in (work / "parts").glob("*.png")}
        creature = rig.build_creature(parts, arch, species, out, f"{sid}-base")
        _, images = rig.load_creature(out)
        sheet = Image.new("RGB", (768 * 3, 768), BG)
        if (work / "reference.png").exists():
            sheet.paste(Image.open(work / "reference.png").resize((768, 768), Image.LANCZOS), (0, 0))
        for i, (clip, t) in enumerate(((None, 0.0), ("walk", 0.0))):
            world = rig.pose(arch, species, creature, clip, t, origin=(410, 430), zoom=0.62)
            sheet.paste(rig.on_paper(rig.render(arch, species, creature, images, world), shadow_y=None), (768 * (i + 1), 0))
        sheet.save(work / "rest_check.png")
        print(out, work / "rest_check.png")


if __name__ == "__main__":
    main()
