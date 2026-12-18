"""The Christmas Stella for the demo film, made the way a player makes it: every step is a press in the game's workshop.

  python tools/xmas_stella.py --url http://127.0.0.1:8768/ --data <ALCHEMY_DATA of that server> --stage 2 [--from <creature id>]
                              [--size small|mid|large] [--shape N] [--out out/e2e/xmas]

Stages (each is kept as a creature of its own, a copy of the one before it, so every stage has a link):
  1  a plain Stella
  2  antlers of dry twig with snow crystals on them, cat grass on the back
  3  white bellflowers on the left of the grass only (a brushed area, the model proposes the places)
  4  the highest bellflower alone changed for a gold star (장식 바꾸기)

Nothing here draws or composes a picture: the script only presses what a player presses (real pointer events) and copies
creature folders between stages. Kept pictures of the fruits are used ("저장해 둔 재료 그림 쓰기"); the two layouts the model
proposes (snow on the antlers, flowers on the back) are image API calls. Runs against a test server with its own wallet."""
import json
import shutil
import sys
import time
import urllib.request
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL, DATA, STAGE = opt("--url", "http://127.0.0.1:8768/"), Path(opt("--data")), int(opt("--stage"))
OUT = Path(opt("--out", "out/e2e/xmas")); OUT.mkdir(parents=True, exist_ok=True)
SIZE, SHAPE = opt("--size", "mid"), int(opt("--shape", "0"))
sys.stdout.reconfigure(encoding="utf-8")


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


def copy_of(cid):
    """The same creature under a new id: the stage before stays as it is."""
    new = f"stella_{uuid.uuid4().hex[:8]}"
    shutil.copytree(DATA / "creatures" / cid, DATA / "creatures" / new)
    f = DATA / "creatures" / new / "creature.json"; c = json.loads(f.read_text(encoding="utf-8")); c["name"] = new
    f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    return new


lab = lambda pg, e: pg.evaluate("__lab." + e)


def workshop(pg, cid, part):
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.evaluate("document.getElementById('reuse').checked = true")
    pg.click("[data-testid=open-livly]"); pg.click("[data-testid=to-workshop]")
    pg.click(f"[data-testid=part-{part}]"); pg.wait_for_function("!__lab.bench.moving")


def choose(pg, main=None, second=None):
    if main:
        pg.click("[data-testid=slot-main]"); pg.click(f"[data-testid=tray-{main}]")
    if second:
        pg.click("[data-testid=slot-second]"); pg.click(f"[data-testid=tray-{second}]")


def mix(pg, name):
    pg.click("[data-testid=mix-go]")
    pg.wait_for_function("document.querySelector('[data-testid=cut-done]') && !document.querySelector('[data-testid=cut-done]').hidden || (!__lab.cut.active && !document.body.classList.contains('busy'))", timeout=240_000)
    c = lab(pg, "cut"); st = pg.inner_text("#status")
    print(f"  {name}: film {c['phase']}, outcome {(c['outcome'] or {}).get('state')}, laps {c['loops']} | {st[:150]}")
    if pg.is_visible("[data-testid=cut-done]"):
        pg.click("[data-testid=cut-done]")
    pg.wait_for_function("!__lab.save.saving && !document.body.classList.contains('busy')", timeout=60_000)
    if (c["outcome"] or {}).get("state") != "ok":
        raise SystemExit(f"{name}: not made ({c['outcome']})")


def shots(pg, cid, name):
    """The workshop at phone size, on the whole Livly, standing still in the same pose."""
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.click("[data-testid=open-livly]"); pg.click("[data-testid=to-workshop]"); pg.wait_for_function("!__lab.bench.moving"); pg.wait_for_timeout(500)
    lab(pg, "setPose('walk', 0)"); pg.wait_for_timeout(300)
    pg.screenshot(path=str(OUT / f"{name}_workshop.png"))
    pg.locator("[data-testid=stage]").screenshot(path=str(OUT / f"{name}_pose.png"))


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    pg = b.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=2).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    src = opt("--from")
    if STAGE == 1:
        cid = call("api/creatures", {"species": "stella"})["id"]
    else:
        cid = copy_of(src)
    print(f"stage {STAGE}: {cid}" + (f" (from {src})" if src else ""))
    if STAGE == 2:
        workshop(pg, cid, "horn"); choose(pg, "dry_twig", "snow_crystal"); mix(pg, "antlers: dry twig + snow crystal")
        pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving"); choose(pg, "cat_grass"); mix(pg, "back: cat grass")
    if STAGE == 3:
        workshop(pg, cid, "back"); pg.click("[data-testid=tool-brush]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("window.scrollTo(0, 0)")
        grass = sorted((o for o in lab(pg, "objectPoints()") if o["op"] == 0), key=lambda o: o["x"])       # the meadow as it shows on screen
        x0, x1 = grass[0]["x"], grass[-1]["x"]; left = [o for o in grass if o["x"] <= x0 + 0.55 * (x1 - x0)]
        ys = sorted(o["y"] for o in left); ya, yb = ys[0], ys[-1]
        for y in (ya - 10, (ya + yb) / 2, yb + 4):      # rubbed over the left of the meadow, three passes from its far side to its near side
            pg.mouse.move(x0 - 6, y); pg.mouse.down(); pg.mouse.move(x0 + 0.55 * (x1 - x0), y, steps=12); pg.mouse.up()
        print("  brushed texels:", lab(pg, "selected"))
        choose(pg, None, "white_bellflower"); pg.click("[data-testid=kind-look]"); pg.screenshot(path=str(OUT / "s3_before_apply.png"))
        mix(pg, "left of the back: white bellflower")
        L = lab(pg, "layout") or {}
        print("  layout:", json.dumps({k: v for k, v in L.items() if k in ("pieces", "api_seconds", "unassigned")}), "| marks", len(L.get("marks", [])), "|", json.dumps([[n.get("depth"), n.get("dropped"), n.get("scale"), n.get("visible"), n.get("fixes")] for n in L.get("notes", [])], ensure_ascii=False)[:900])
    if STAGE == 4:
        workshop(pg, cid, "back"); choose(pg, None, "star_ornament"); pg.click("[data-testid=kind-swap]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("window.scrollTo(0, 0)")
        pts = [o for o in lab(pg, "objectPoints()") if o["material"] == "white_bellflower"]
        topmost = min(pts, key=lambda o: o["root_y"] - o["height"])
        print(f"  {len(pts)} bellflowers; the highest reaches texel y {topmost['root_y'] - topmost['height']:.0f}")
        pg.mouse.click(topmost["x"], topmost["y"]); pg.wait_for_function("__lab.picked === 1 && __lab.swap && __lab.swap.piece", timeout=15_000)
        if SIZE != "mid":
            pg.click(f"[data-testid=swap-{SIZE}]")
        for _ in range(SHAPE):
            pg.click("[data-testid=swap-shape]")
        pg.wait_for_timeout(300); s = lab(pg, "swap"); print("  plan:", json.dumps({k: s[k] for k in ("posture", "scale", "seen", "notes", "warn")}, ensure_ascii=False), "| note:", pg.inner_text("[data-testid=bench-note]"))
        pg.screenshot(path=str(OUT / f"s4_preview_{SIZE}{SHAPE}.png"))
        mix(pg, "the highest bellflower -> star")
        print("  check:", json.dumps({k: v for k, v in lab(pg, "check").items() if "outside" in k or k in ("method",)}))
    name = f"s{STAGE}" + (f"_{SIZE}{SHAPE}" if STAGE == 4 else "")
    shots(pg, cid, name)
    print(f"  wallet: {call('api/wallet')['fruits'] if False else ''}recipe {json.dumps(lab(pg, 'recipe'), ensure_ascii=False)[:300]}")
    print(f"  errors: {errs[:3]}")
    print(f"LINK {URL}?creature={cid}")
    b.close()
