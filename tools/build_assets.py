"""Render silhouette guides, default slot masks and part previews for every body type."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image

from alchemy import silhouette as sil

LABELS = {
    "deer": {"horn": (610, 120), "back": (560, 350), "tail": (870, 440), "head": (60, 400),
             "ears": (40, 280), "body": (800, 700), "legs": (780, 900)},
    "biped": {"horn": (670, 110), "back": (780, 600), "tail": (800, 800), "head": (60, 420),
              "ears": (120, 180), "body": (250, 720), "legs": (250, 900)},
}


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def main():
    root = Path(__file__).resolve().parents[1]
    for body_id in ("deer", "biped"):
        body = sil.load_bodytype(body_id)
        out = root / "assets" / body_id
        out.mkdir(parents=True, exist_ok=True)
        sil.silhouette(body).save(out / "silhouette.png")
        sil.guide_image(body).save(out / "guide.png")
        for slot in body["slots"]:
            sil.slot_mask(body, slot).point(lambda v: 255 if v >= 128 else 0).save(out / f"mask_{slot}.png")
        # flat colour preview of the partition
        prev = Image.new("RGB", tuple(body["canvas"]), (251, 246, 234))
        masks = sil.part_masks(body)
        for name in ("legs", "body", "ears", "head"):
            prev.paste(Image.new("RGB", prev.size, hex_rgb(sil.BASE_COLORS[name])), (0, 0), masks[name])
        for name in body["slots"]:
            prev.paste(Image.new("RGB", prev.size, hex_rgb(sil.SLOT_COLORS[name])), (0, 0), masks[name])
        prev.save(out / "parts.png")
        (out / "diagram.svg").write_text(sil.diagram_svg(body, LABELS[body_id]), encoding="utf-8")
        print(body_id, "ok")


if __name__ == "__main__":
    main()
