"""Generate (or reuse) an ingredient kit:  python tools/make_kit.py <material> <slot> [--force]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from alchemy import kits

m = kits.generate(sys.argv[1], sys.argv[2], force="--force" in sys.argv)
print(m["material"], m["slot"], {k: v["size"] for k, v in m["sprites"].items()}, "empty:", m["empty_cells"])
