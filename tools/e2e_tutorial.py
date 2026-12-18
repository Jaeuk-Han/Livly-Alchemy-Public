"""The tutorial followed blindly: the only thing pressed is what its ring points at (rubbed, when it asks for rubbing).

  python tools/e2e_tutorial.py --url http://127.0.0.1:8767/ [--out out/e2e/tutorial]

Ends when the tutorial says it is done; fails if it stops pointing, repeats one step too long, or the Stella it leaves is not
the one of the demo film (twig antlers with snow, bellflowers on the back, one of them a star). The snow's layout is an image API call."""
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url")
if not URL:
    sys.exit("--url is required (a test server)")
OUT = Path(opt("--out", "out/e2e/tutorial")); OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
import os
TOKEN = os.environ.get("VERCEL_OIDC_TOKEN") if "--protected" in args else None      # a protected Vercel preview: the caller's own short-lived token, never printed
calls = lambda pg: pg.evaluate("fetch('/api/stats').then(r => r.json()).then(j => j.image_api_calls)")
c0, fails = 0, []
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": 430, "height": 932}, has_touch=True, extra_http_headers={"x-vercel-trusted-oidc-idp-token": TOKEN} if TOKEN else {}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("window.__lab && __lab.ready", timeout=30_000)
    c0 = calls(pg); pg.wait_for_function("window.__opened", timeout=60_000); pg.wait_for_timeout(800)
    if not pg.evaluate("__lab.tut.on"):           # an empty island opens on the tutorial by itself
        pg.click("[data-testid=tut-start]")
    pg.wait_for_timeout(300)
    if pg.is_visible("#askyes"):                 # a Livly is already there: the tutorial offers a new Stella
        pg.click("#askyes")
    pg.wait_for_function("__lab.tut.on && __lab.ready && !document.body.classList.contains('busy')", timeout=60_000)
    last, same, steps, t0, n = "", 0, [], time.time(), 0
    while time.time() - t0 < 900:
        pg.wait_for_timeout(450); t = pg.evaluate("__lab.tut")
        if not t["on"]:
            fails.append("the tutorial closed by itself"); break
        if t["key"] != last:
            last, same = t["key"], 0; steps.append(t["step"] + " | " + t["text"]); print(f"  {t['step']} | {t['text']}")
            n += 1; pg.wait_for_timeout(500); pg.screenshot(path=str(OUT / f"{n:02d}.png")); t = pg.evaluate("__lab.tut")
        if "스텔라가 완성됐어요" in t["text"]:
            break
        if pg.is_visible("[data-testid=tut-next]") and "수확해 보세요" not in t["text"]:      # told, not asked to press: on to the next
            pg.click("[data-testid=tut-next]"); continue
        r = t["ring"]
        if not r:                               # it asks to wait
            continue
        same += 1
        if same > 12:
            fails.append(f"pressed where it points 12 times and it still says: {t['text']}"); break
        if "문질러" in t["text"]:
            for f in (.2, .5, .8):
                y = r["top"] + r["height"] * f; pg.mouse.move(r["left"] + 2, y); pg.mouse.down(); pg.mouse.move(r["left"] + r["width"] - 2, y, steps=12); pg.mouse.up()
        else:
            pg.mouse.click(r["left"] + r["width"] / 2, r["top"] + r["height"] / 2)
    else:
        fails.append("not finished in 10 minutes")
    pg.wait_for_function("!__lab.save.saving", timeout=60_000); pg.screenshot(path=str(OUT / "end.png"))
    c1 = calls(pg); rec = pg.evaluate("__lab.recipe") or {}; cid = pg.evaluate("__lab.id")
    live = []
    if not fails:
        pg.click("[data-testid=tut-end]"); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving"); live = [p["material"] for p in pg.evaluate("__lab.pieces()") if not p["gone"]]
    b.close()
ok = (rec.get("horn") or {}).get("material") == "snow_crystal" and (rec.get("back") or {}).get("material") == "white_bellflower" and live.count("star_ornament") == 1 and live.count("white_bellflower") >= 1
print(f"\ncreature {cid}: horn {(rec.get('horn') or {}).get('material')}, back {(rec.get('back') or {}).get('material')}, stars {live.count('star_ornament')}, bellflowers {live.count('white_bellflower')}; {len(steps)} steps, {time.time() - t0:.0f}s, image API calls {c1 - c0}, page errors {errs[:3]}")
if not ok:
    fails.append("the Stella it leaves is not the winter-garden one")
if errs:
    fails.append("page errors")
print("PASSED" if not fails else "FAILED: " + "; ".join(fails)); sys.exit(1 if fails else 0)
