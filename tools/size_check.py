"""How tall and long each species' body is, in the rig's own units, without ears, horns or tail: the numbers the island
scale is set from.  python tools/size_check.py  ->  body height / length per species at zoom 1 (standing pose)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from alchemy import atlas, rig  # noqa: E402

EXTRA = ("ear", "antler", "tail")


def measure(sid: str) -> dict:
    creature, images = rig.load_creature(ROOT / "assets" / "species" / sid)
    species = rig.load_species(sid); arch = atlas.load_archetype(species["archetype"])
    stand = "idle" if any(c["fn"] == "hold" for c in arch["rig"]["clips"]["idle"]["channels"]) else None      # a body that stands up to wait is measured standing
    world = rig.pose(arch, species, creature, stand, 0.0, origin=(768, 900), zoom=1.0)
    out = {}
    for key, only in (("body", {l["id"] for l in creature["layers"] if not l["id"].startswith(EXTRA)}), ("all", None)):
        a = np.asarray(rig.render(arch, species, creature, images, world, size=(1536, 1536), only=only))[..., 3] > 127
        ys, xs = np.where(a); out[key] = [int(xs.max() - xs.min()), int(ys.max() - ys.min())]
    return out


if __name__ == "__main__":
    print(json.dumps({p.parent.name: measure(p.parent.name) for p in sorted((ROOT / "assets" / "species").glob("*/creature.json"))}))
