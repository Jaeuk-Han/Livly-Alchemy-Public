"""One board of the mixing film for every species, as it plays in the workshop at phone size (430x932).

  python tools/duet_sheet.py --url http://127.0.0.1:8767/ --data <test data folder> [--only stella,pongu] [--out out/e2e/duet_sheet.png]

Each row is a species; six moments from the plain Livly, then the same six from one whose horn, ear or tail was already changed
with Mixterin. Free: the mix is the workshop's own film around a kept picture (__lab.cutDemo, shared kits), no image API call.
The decorated Livlies are copies of ones in the test data folder (the copies are removed afterwards); nothing is read from or
written to the demo data. Exits 1 if a film does not run to its end."""
import json
import shutil
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url", "http://127.0.0.1:8767/")
DATA = Path(opt("--data") or "") / "creatures"
OUT = Path(opt("--out") or ROOT / "out" / "e2e" / "duet_sheet.png")
SHOTS = OUT.parent / (OUT.stem + "_frames")
SHOTS.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
SPECIES = ["stella", "rozerula", "lepus", "tori", "pygmy", "momori", "pongu", "momoth", "pigmy_mound"]
ONLY = (opt("--only") or ",".join(SPECIES)).split(",")
# second of the scene (the bottle opens by itself at 12.8): what it shows
MOMENTS = [(0.95, "함께 등장"), (4.72, "리블리가 재료를 넣음"), (7.9, "솥을 젓기"), (12.0, "믹스테린 완성"), (14.85, "변경 부위 클로즈업"), (18.05, "함께 기뻐함")]
# a Livly whose part was changed before: made here from a shared kit (slot, fruit), or found in the test data (slot, fruit, None)
WORN = {"stella": ("horn", "dry_twig", True), "rozerula": ("horn", "snow_crystal", True), "lepus": ("tail", "wreath_ribbon", None), "tori": ("ear", "wreath_ribbon", None),
        "pygmy": ("tail", "wreath_ribbon", None), "momori": ("ear", "star_ornament", None), "pongu": ("tail", "castle_bell", None), "momoth": ("ear", "pearl", None),
        "pigmy_mound": ("ear", "wreath_ribbon", None)}


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


copies = []


def worn(sp):
    slot, fruit, shared = WORN[sp]
    if shared:
        cid = call("api/creatures", {"species": sp})["id"]
        call(f"api/creatures/{cid}/slots/{slot}", {"material": fruit, "reuse": True})
        return cid, slot, fruit
    for f in sorted(DATA.glob(sp + "_*/creature.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        r = c.get("recipe") or {}
        if (r.get(slot) or {}).get("material") == fruit and "back" not in r and not f.parent.name.endswith("sheet"):
            cid = f.parent.name[:len(sp) + 5] + "sheet"
            shutil.rmtree(DATA / cid, ignore_errors=True)
            shutil.copytree(f.parent, DATA / cid)
            c["name"] = cid
            (DATA / cid / "creature.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
            copies.append(DATA / cid)
            return cid, slot, fruit
    return None, slot, fruit


def film(pg, cid, fruit, tag):
    pg.goto(URL + "?creature=" + cid)
    pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.click("[data-testid=open-livly]"); pg.click("[data-testid=to-workshop]"); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving")
    pg.evaluate("o => { window.__p = __lab.cutDemo(o).then(() => 0, e => window.__err = String(e)) }", {"part": "back", "main": fruit, "wait": 1500})
    files, todo = [], list(MOMENTS)
    for _ in range(1200):
        c = pg.evaluate("__lab.cut")
        if not c["active"] and files:
            break
        while todo and c["active"] and c["shown"] and (c["time"] or 0) >= todo[0][0]:
            f = SHOTS / f"{tag}_{len(files) + 1}.png"; pg.screenshot(path=str(f)); files.append(f); todo.pop(0)
        if c["phase"] == "done" and not todo:
            break
        if c["phase"] in ("fail", "partial", "unknown", "unsaved"):
            break
        pg.wait_for_timeout(30)
    return files


rows, bad = [], []
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": 430, "height": 932}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for sp in ONLY:
            plain = film(pg, call("api/creatures", {"species": sp})["id"], "grass_seed", sp + "_plain")
            cid, slot, fruit = worn(sp)
            deco = film(pg, cid, "wildflower_seed", sp + "_worn") if cid else []
            rows.append((sp, plain, deco, f"{slot}: {fruit}"))
            if len(plain) < len(MOMENTS) or len(deco) < len(MOMENTS):
                bad.append(f"{sp}: {len(plain)} and {len(deco)} of {len(MOMENTS)} moments")
            print(sp, len(plain), len(deco), flush=True)
        if errs:
            bad.append("page errors: " + "; ".join(errs[:3]))
        b.close()
finally:
    for d in copies:
        shutil.rmtree(d, ignore_errors=True)

TW, TH, PAD, HEAD, SIDE = 215, 466, 4, 56, 0
n = len(MOMENTS)
sheet = Image.new("RGB", (SIDE + 2 * n * (TW + PAD) + 24, HEAD + len(rows) * (TH + PAD + 26)), "#f4efe6")
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("malgun.ttf", 17); small = ImageFont.truetype("malgun.ttf", 14)
except OSError:
    font = small = ImageFont.load_default()
for half, title in enumerate(["기본 모습 + 풀씨(등)", "이미 꾸민 개체 + 들꽃씨(등)"]):
    x0 = half * (n * (TW + PAD) + 24)
    d.text((x0 + 6, 4), title, fill="#3a2a20", font=font)
    for i, (_, name) in enumerate(MOMENTS):
        d.text((x0 + i * (TW + PAD) + 6, 30), f"{i + 1}. {name}", fill="#6a5040", font=small)
for r, (sp, plain, deco, what) in enumerate(rows):
    y = HEAD + r * (TH + PAD + 26)
    d.text((6, y + 2), sp, fill="#3a2a20", font=font)
    d.text((n * (TW + PAD) + 30, y + 2), f"{sp} · {what}", fill="#3a2a20", font=font)
    for half, files in enumerate([plain, deco]):
        for i, f in enumerate(files):
            sheet.paste(Image.open(f).convert("RGB").resize((TW, TH), Image.LANCZOS), (half * (n * (TW + PAD) + 24) + i * (TW + PAD), y + 26))
sheet.save(OUT)
print(OUT, sheet.size, "FAILED: " + "; ".join(bad) if bad else "ok")
sys.exit(1 if bad else 0)
