"""The stages of one creature side by side, in the same pose, and each stage's workshop screen at phone size.

  python tools/xmas_sheet.py --url http://127.0.0.1:8768/ --out out/e2e/xmas/final --stages id1,id2,id3,id4 [--labels a,b,c,d]

Only opens what is saved: nothing is edited, nothing is spent."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL, OUT, IDS = opt("--url"), Path(opt("--out")), opt("--stages").split(",")
LABELS = (opt("--labels") or ",".join(f"{i + 1}" for i in range(len(IDS)))).split(",")
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    for i, cid in enumerate(IDS):
        pg = b.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=3, has_touch=True).new_page()
        pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
        pg.click("[data-testid=open-livly]"); pg.wait_for_timeout(600); pg.screenshot(path=str(OUT / f"s{i + 1}_island.png"))
        pg.click("[data-testid=to-workshop]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("__lab.setPose('walk', 0)"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(OUT / f"s{i + 1}_workshop.png")); pg.locator("#view").screenshot(path=str(OUT / f"s{i + 1}_pose.png"))
        pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("__lab.setPose('walk', 0)"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(OUT / f"s{i + 1}_workshop_back.png")); pg.locator("#view").screenshot(path=str(OUT / f"s{i + 1}_back.png"))
        pg.context.close()
    b.close()
font = lambda n: ImageFont.truetype("malgunbd.ttf", n)
for kind in ("pose", "back"):
    ims = [Image.open(OUT / f"s{i + 1}_{kind}.png").convert("RGB") for i in range(len(IDS))]
    w, h = ims[0].size; pad = 24; sheet = Image.new("RGB", (len(ims) * (w + pad) + pad, h + 110 + pad), "#fbf3e0"); d = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x = pad + i * (w + pad); sheet.paste(im, (x, 96)); d.text((x + 6, 26), f"{i + 1}. {LABELS[i]}", fill="#5a3d12", font=font(40))
    sheet.save(OUT / f"stages_{kind}.png"); print(OUT / f"stages_{kind}.png", sheet.size)
