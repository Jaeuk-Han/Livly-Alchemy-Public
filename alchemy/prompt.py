"""Prompt assembly: body type + {slot: ingredient} -> generation / edit prompt.

The prompt is built from four blocks so each can change on its own:
  SUBJECT  the body type (fixed by the chosen silhouette)
  PARTS    one line per filled slot: where it is + what the ingredient becomes there
  STYLE    the three picture-book rules taken from the official picture book survey
  RULES    framing constraints
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STYLE = [
    "No outlines: there are no ink lines or contour strokes anywhere. Every form is a clean flat "
    "colour shape with a crisp edge, separated from its neighbours only by a change of colour.",
    "Matte picture-book colour: two or three soft hues per creature plus one accent, shaded only "
    "with a gentle powdery airbrush gradient that has a fine paper grain. No glossy highlights "
    "except one round sparkle in each eye, no rim light, no hard shadows; a pale grainy oval "
    "shadow under the feet; plain warm cream background (#FBF6EA) with nothing else in it.",
    "Texture by shape, not by strands: fur, grass, bark and shell are never drawn hair by hair "
    "or with realistic surface texture. Show them through a tufted or scalloped contour and a "
    "handful of large simple marks in one slightly darker tone.",
]

RULES = ("One creature only, whole body in frame, centred, with empty margin on every side. "
         "No text, no border, no props, no scenery.")


def load_materials() -> dict:
    return json.loads((ROOT / "materials.json").read_text(encoding="utf-8"))


def part_line(body: dict, slot: str, material: dict) -> str:
    """What one ingredient becomes in one slot."""
    a = material["attrs"]
    return (f"- {body['slots'][slot]['location'].capitalize()}: {material['slots'][slot]}. "
            f"Colours: {', '.join(a['palette'])}. Surface: {a['texture']}; {material['detail']}. "
            f"{material['avoid'].capitalize()}.")


def style_block() -> str:
    return "\n".join(f"{i}. {s}" for i, s in enumerate(STYLE, 1))


def generation_prompt(body: dict, recipe: dict[str, str], materials: dict | None = None) -> str:
    """Prompt for a first image. `recipe` maps slot id -> material id."""
    materials = materials or load_materials()
    parts = "\n".join(part_line(body, slot, materials[mid]) for slot, mid in recipe.items())
    return (
        f"SUBJECT\nA children's picture-book illustration of {body['prompt']}. {body['coat'].capitalize()}.\n"
        "The attached image is a grey silhouette guide: keep its pose, proportions, placement and "
        "scale; the result must fit that outline, with the listed parts free to add their own "
        "small shapes on top of it. Do not show the grey guide itself.\n\n"
        f"PARTS\n{parts}\n\n"
        f"STYLE\n{style_block()}\n\n"
        f"RULES\n{RULES}"
    )


def edit_prompt(body: dict, slot: str, old_id: str, new_id: str, materials: dict | None = None) -> str:
    """Prompt for swapping the ingredient of one slot inside a mask."""
    materials = materials or load_materials()
    old, new = materials[old_id], materials[new_id]
    return (
        f"EDIT\nChange only the masked area: {body['slots'][slot]['location']}.\n"
        f"Remove every trace of the {old['remove_as']} that are there now. "
        "Where nothing new grows, paint the creature's own coat and the plain background, "
        "continuing the colours that surround the mask.\n\n"
        f"PARTS\n{part_line(body, slot, new)}\n\n"
        "BOUNDARY\nEverything new must sit fully inside the masked area with a clear gap to its "
        "edge: no stem, petal, leaf or tuft may touch or cross the edge of the mask. "
        "Group the new shapes toward the middle of the area and leave a visible strip of plain "
        "coat between them and the neighbouring head, ears and tail. "
        "Outside the mask nothing changes: the head, face, antlers, legs, tail, shadow and "
        "background stay exactly as they are.\n\n"
        f"STYLE\n{style_block()}"
    )
