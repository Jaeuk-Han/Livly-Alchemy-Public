"""A part that an ingredient replaces whole (tail, ears, horns): the full round in the game view with a real pointer.
Main + secondary fruit on the part, the pieces ride the part in idle and walk, one piece alone is recoloured with nothing
else changing, undo brings the picture back, the saved Livly opens again from its link. Exits 1 on failure.

  python tools/e2e_parts.py --species stella --part tail [--main cat_grass] [--second white_bellflower] [--tint seashell] [--url http://127.0.0.1:8766/]
Runs against the test server (its own creatures and wallet: ALCHEMY_DATA). Paid: the part's kit, the pieces' kit, one layout call (with --kits-from only the layout call).
Out: out/e2e/parts/<species>_<part>/."""
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url", "http://127.0.0.1:8766/")
SPECIES, PART = opt("--species", "stella"), opt("--part", "tail")
MAIN, SECOND, TINT = opt("--main", "cat_grass"), opt("--second", "white_bellflower"), opt("--tint", "seashell")
KITS_FROM = opt("--kits-from")      # a creature folder whose ingredient pictures are copied in first: the same pictures, not paid again
DATA = Path(opt("--data", str(ROOT / "out" / "testdata")))
ON = opt("--on")                      # an existing Livly: the mix is made on it (another part of it may already be decorated)
RESUME = opt("--creature")          # a Livly already mixed by an earlier run: the paid step is not repeated
OUT = ROOT / "out" / "e2e" / "parts" / f"{SPECIES}_{PART}"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
res = {"species": SPECIES, "part": PART, "main": MAIN, "second": SECOND, "tint": TINT, "failures": []}

# a page point on a piece that really shows: on a texel the piece owns, with nothing drawn in front of it (a tail runs behind
# the body). None when the whole piece is hidden in this pose.
VISIBLE = """([op, rx, ry]) => { const O = objects(), idx = O.list.findIndex(o => o.op === op && o.piece.root[0] === rx && o.piece.root[1] === ry); if (idx < 0) return null;
  const m = layerMatrix(matL, world), r = cv.getBoundingClientRect(), k = r.width / W, front = mk(W, H), fx = front.getContext('2d'); let after = false;
  for (const l of layers) { if (l === matL) { after = true; continue; } if (!after || l.hidden || SURF_OF.get(l) === cur) continue; setM(fx, layerMatrix(l, world)); fx.drawImage(source(l), 0, 0); }
  fx.setTransform(1, 0, 0, 1, 0, 0); const fd = fx.getImageData(0, 0, W, H).data;
  const open = (x, y) => { const q = pt(m, x + .5, y + .5), sx = Math.round(q[0]), sy = Math.round(q[1]); return sx >= 0 && sy >= 0 && sx < W && sy < H && fd[(sy * W + sx) * 4 + 3] === 0 ? q : null; };
  let best = null, bd = -1;
  for (let i = 0; i < O.owner.length; i++) if (O.owner[i] === idx) { const x = i % LW, y = (i - x) / LW, q = open(x, y); if (!q) continue; let c = 0;
    for (let dy = -6; dy <= 6; dy += 2) for (let dx = -6; dx <= 6; dx += 2) { const xx = x + dx, yy = y + dy; if (xx >= 0 && xx < LW && yy >= 0 && yy < LH && O.owner[yy * LW + xx] === idx && open(xx, yy)) c++; }
    if (c > bd) { bd = c; best = q; } }
  return best ? { x: r.left + best[0] * k, y: r.top + best[1] * k } : null; }"""

# what every other part carries (decoration layers, texel by texel), with the number of edits on it
OTHERS = """part => surfs().filter(sf => sf.slot !== part && sf.ops.length > 1).map(sf => { let h = 0;
  for (const c of [sf.matC, sf.effC]) { const d = texels(c); for (let i = 0; i < d.length; i++) h = (h * 31 + d[i]) | 0; } return [sf.id, sf.ops.length - 1, h]; })"""

# does the decoration layer stay registered to the part it sits on? where the corners of the decoration canvas fall in the
# part sprite's own coordinates, in every frame of a clip, from the matrices the page draws with: the largest shift between
# frames and the largest distance from where they belong (the canvas is the sprite plus an even margin), in screen px.
# It reads the page's matrices, so it cannot see a fault in the drawing itself: the contact check above looks at drawn pixels.
REGISTER = """([part, clip]) => surfs().filter(sf => sf.slot === part).map(sf => { let worst = 0, off = 0, first = null;
  const px = (sf.LW - sf.base.size[0]) / 2, py = (sf.LH - sf.base.size[1]) / 2;      // the decoration canvas is the part's sprite with an even margin
  for (let i = 0; i < 16; i++) { const w = pose(clip, i / 16), mp = layerMatrix(sf.base, w), md = layerMatrix(sf.matL, w), ip = inv(mp);
    const sc = Math.sqrt(Math.abs(mp[0] * mp[4] - mp[1] * mp[3])) / SS;
    const now = [[0, 0], [sf.LW, 0], [0, sf.LH], [sf.LW, sf.LH]].map(([x, y]) => { const q = pt(md, x, y); return pt(ip, q[0], q[1]); });
    if (sf.id !== 'back') [[0, 0], [sf.LW, 0], [0, sf.LH], [sf.LW, sf.LH]].forEach(([x, y], k) => { off = Math.max(off, Math.hypot(now[k][0] - (x - px), now[k][1] - (y - py)) * sc); });
    if (!first) first = now; else now.forEach((q, k) => { worst = Math.max(worst, Math.hypot(q[0] - first[k][0], q[1] - first[k][1]) * sc); }); }
  return [sf.id, worst, off]; })"""


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        res["failures"].append(what)


call("api/wallet", {"reset": True})
calls = lambda: call("api/stats")["image_api_calls"]
fruits = lambda: call("api/wallet")["fruits"]
C0 = calls()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 430, "height": 932})
    page.add_init_script("localStorage.setItem('livlyDev', '1')")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    idle = lambda: page.wait_for_function("!document.body.classList.contains('busy') && !window.__lab.save.saving", timeout=600_000)
    n = [0]

    def shot(name, full=False):
        n[0] += 1; page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / f"{n[0]:02d}_{name}.png"), full_page=full)

    def frame(clip, t):
        page.evaluate(f"__lab.setPose('{clip}', {t})"); return lab(f"frameHash('{clip}', {t})")

    if RESUME:
        page.goto(URL + "?creature=" + RESUME); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
        CID = res["creature"] = RESUME; page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]"); page.wait_for_timeout(600)
    else:
        # ---- 1. a new Livly, the workshop offers the part
        if ON:
            page.goto(URL + "?creature=" + ON); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
        else:
            page.goto(URL); page.wait_for_selector("[data-testid=open-log]"); page.wait_for_timeout(800)
            page.click("[data-testid=open-log]"); page.click(f"[data-testid=bring2-{SPECIES}]")
            page.wait_for_function(f"window.__lab.ready && window.__lab.id && window.__lab.id.startsWith('{SPECIES}')", timeout=30_000); idle()
        CID = res["creature"] = lab("id")
        others0 = page.evaluate(OTHERS, PART)
        if ON and PART == "back":       # the case this mode exists for: without a decorated part there is nothing to keep
            expect(len(others0) > 0, f"the Livly given with --on has decorations on other parts before its back is made anew ({[o[0] for o in others0]})")
        if KITS_FROM:
            for kit in (Path(KITS_FROM) / "kits").iterdir():      # only what this Livly has no pictures for: its own are never replaced
                if not (DATA / "creatures" / CID / "kits" / kit.name).exists():
                    shutil.copytree(kit, DATA / "creatures" / CID / "kits" / kit.name)
        page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]")
        expect(page.locator(f"[data-testid=part-{PART}]").count() == 1, f"the workshop offers the part ({page.inner_text('[data-testid=parts]').split()})")
        plain = frame("walk", 0.2)
        page.click(f"[data-testid=part-{PART}]"); page.wait_for_function("!__lab.bench.moving"); shot("part_before")

        # ---- 2. main + secondary fruit on the part
        page.click("[data-testid=slot-main]"); page.click(f"[data-testid=tray-{MAIN}]"); page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{SECOND}]")
        expect(MAIN in page.inner_html("[data-testid=slot-main]") and SECOND in page.inner_html("[data-testid=slot-second]"), "the two fruits sit in the part's slots")
        shot("bench", full=True)
        f0, c0, t0 = fruits(), calls(), time.time()
        page.click("[data-testid=mix-go]"); page.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000); page.click("[data-testid=cut-skip]")
        idle(); page.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=30_000); page.click("[data-testid=cut-done]")
        res.update(seconds=round(time.time() - t0, 1), status=page.inner_text("#status"), image_api_calls_mix=calls() - c0,
                   fruits_spent={k: f0[k] - v for k, v in fruits().items() if f0[k] != v}, recipe={k: [v["material"], v.get("secondary")] for k, v in lab("recipe").items()})
        L = lab("layout") or {}
        res["layout"] = {"marks": len(L.get("marks", [])), "pieces": L.get("pieces"), "notes": L.get("notes")}
        expect(res["recipe"].get(PART) == [MAIN, SECOND], f"the part carries both fruits ({res['recipe']})")
        expect((L.get("pieces") or 0) > 0, f"the secondary fruit was placed as pieces ({L.get('pieces')} of {len(L.get('marks', []))} marks)")
        expect(res["fruits_spent"] == {MAIN: 2, SECOND: 1}, f"the bag lost 2 main and 1 secondary ({res['fruits_spent']})")
        others1 = page.evaluate(OTHERS, PART)
        res["other_parts"] = {"before": others0, "after": others1}
        expect(others1 == others0, f"what the other parts carried is untouched by this mix ({len(others0)} decorated surfaces: {[o[0] for o in others0]})")
        mixed = frame("walk", 0.2)
        expect(mixed != plain, "the Livly looks different after the mix")
        shot("mixed_whole"); page.click(f"[data-testid=part-{PART}]"); page.wait_for_function("!__lab.bench.moving"); shot("mixed_part")

    # ---- 3. the pieces ride the part while it moves; the part itself moves with its bone
    if lab("gpart") != PART or lab("bench")["mode"] != "focus":        # measured where the part is edited: in its close-up
        page.click(f"[data-testid=part-{PART}]")
    page.wait_for_function("!__lab.bench.moving")
    own = {p["id"] for p in lab("parts()") if p["slot"] == PART}          # the surfaces of this part only
    for clip in ("idle", "walk"):
        frames, hashes = [], set()
        for i in range(8):
            hashes.add(json.dumps(frame(clip, i / 8))); frames.append([c for c in lab("contact()")])
        mine = [j for j, c in enumerate(frames[0]) if c["part"] in own]
        rows = [{"part": frames[0][j]["part"], "px": frames[0][j]["px"], "on_part_min": min(f[j]["on_part_px"] for f in frames), "on_part_max": max(f[j]["on_part_px"] for f in frames),
                 "moved_px": round(max(abs(f[j]["root"][0] - frames[0][j]["root"][0]) + abs(f[j]["root"][1] - frames[0][j]["root"][1]) for f in frames), 1)} for j in mine]
        res[f"contact_{clip}"] = rows
        worst = max((r["on_part_max"] - r["on_part_min"]) / max(1, r["on_part_max"]) for r in rows) if rows else 1
        loose = [r for r in rows if r["on_part_min"] <= 0]
        expect(rows and not loose, f"{clip}: every piece on the {PART} touches it in every frame ({len(rows)} pieces, {len(loose)} without contact)")
        # One rule for every piece: its footing may change by 6% of itself, or by 4 px where 6% is less than that (one pixel of
        # edge smoothing along a thin stem is tens of percent of a footing of a few pixels). A piece that goes from 99 px to 1 fails.
        off = [r for r in rows if r["on_part_max"] - r["on_part_min"] > max(0.06 * r["on_part_max"], 4)]
        # ...and it has to hold on with more than an edge: at least 8 px of it, or 3% of the piece where that is more.
        weak = [r for r in rows if r["on_part_min"] < max(8, 0.03 * r["px"])]
        res[f"weak_footing_{clip}"] = [[r["on_part_min"], r["px"]] for r in weak]
        expect(rows and not weak, f"{clip}: every piece stands on the part with a real footing, at least max(8 px, 3% of the piece) ({len(weak)} of {len(rows)} below it: footing px, piece px {[(r['on_part_min'], r['px']) for r in weak]})")
        res[f"footing_{clip}"] = [[r["on_part_min"], r["on_part_max"]] for r in rows]
        expect(rows and not off, f"{clip}: every piece keeps the same footing on the part while it moves (footing px min..max per piece {[(r['on_part_min'], r['on_part_max']) for r in rows]}; "
               f"allowed change max(6%, 4 px); {len(off)} outside it; worst share {worst:.1%}; moved up to {max((r['moved_px'] for r in rows), default=0)} px)")
        reg = page.evaluate(REGISTER, [PART, clip]); res[f"registration_{clip}"] = reg
        expect(reg and max(max(v, o) for _, v, o in reg) <= 0.5, f"{clip}: the decoration layer sits where the part is and stays there in all 16 frames (largest shift between frames {max((v for _, v, _o in reg), default=9):.3f} px, largest offset from the part {max((o for _, _v, o in reg), default=9):.3f} px, on {[i for i, _, _o in reg]})")
        expect(len(hashes) > 1 and (clip == "idle" or max((r["moved_px"] for r in rows), default=0) > 1), f"{clip}: the picture and the pieces move through the loop ({len(hashes)} different frames of 8)")
    for clip, i in (("idle", 0), ("idle", 3), ("walk", 1), ("walk", 5)):
        page.evaluate(f"__lab.setPose('{clip}', {i / 8})"); shot(f"{clip}_{i}")

    # ---- 4. one piece alone: tapped with the pointer, recoloured, nothing else changes in the same pose
    page.click(f"[data-testid=part-{PART}]"); page.wait_for_function("!__lab.bench.moving")
    page.click("[data-testid=tool-brush]"); page.wait_for_function("!__lab.bench.moving"); page.click("[data-testid=mode-object]")
    page.evaluate("window.scrollTo(0, 0); __lab.setPose('walk', 0.2)"); page.wait_for_timeout(150)
    surfaces = [p for p in lab("parts()") if p["slot"] == PART]
    res["surfaces"] = surfaces
    targets = []                         # every surface of the part that carries placed pieces: both ears, both antlers
    for sfc in surfaces:
        lab(f"usePart('{sfc['id']}')")
        added = [o for o in lab("objectPoints()") if o["op"] and o["op"] > 0]
        if added:
            targets.append((sfc, added))
    target = targets[-1] if targets else None      # the recolour below is made on the last one, which stays in use
    expect(target is not None, f"the part has placed pieces to pick ({surfaces})")
    exact = hidden = total = 0
    res["tap_surfaces"] = [t[0]["id"] for t in targets]
    for sfc, added in targets:
        lab(f"usePart('{sfc['id']}')"); total += len(added)
        for o in added:
            same = lambda q, o=o: q["op"] == o["op"] and q["root_x"] == o["root_x"] and q["root_y"] == o["root_y"]
            if page.is_enabled("[data-testid=clear-selection]"):
                page.click("[data-testid=clear-selection]")
            page.evaluate("window.scrollTo(0, 0)")
            p = page.evaluate(VISIBLE, [o["op"], o["root_x"], o["root_y"]])
            if p is None:               # nothing of it shows in this pose (behind the body): nobody can tap it
                hidden += 1; continue
            page.mouse.click(p["x"], p["y"])      # a plain tap, no drag
            got = [q for q in lab("objectPoints()") if q["picked"]]
            exact += len(got) == 1 and same(got[0])
    if target:
        res["taps_exact"], res["pieces_hidden"] = f"{exact}/{total - hidden}", hidden
        expect(exact > 0 and exact == total - hidden, f"each placed piece that shows can be tapped alone, at a point where it shows, on every surface of the part ({res['taps_exact']} on {res['tap_surfaces']}; {hidden} wholly hidden behind the body)")
        sfc, added = target; o = next((q for q in added if page.evaluate(VISIBLE, [q["op"], q["root_x"], q["root_y"]])), added[-1])
        if page.is_enabled("[data-testid=clear-selection]"):
            page.click("[data-testid=clear-selection]")
        p = page.evaluate(VISIBLE, [o["op"], o["root_x"], o["root_y"]]); page.mouse.click(p["x"], p["y"])
        picked = lab("picked"); shot("one_picked", full=True)
        before_edit, e0 = lab("backHash()"), lab("edits")      # every layer that carries something, texel by texel: does not depend on the view
        page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{TINT}]"); page.click("[data-testid=kind-tone]")
        f2, c2 = fruits(), calls(); page.click("[data-testid=mix-go]"); idle()
        c = lab("check") or {}
        tint = {"picked": picked, "changed_inside_px": c.get("changed_inside_selection_px"), "changed_outside_px": c.get("changed_outside_selection_px"),
                "image_api_calls": calls() - c2, "fruits_spent": {k: f2[k] - v for k, v in fruits().items() if f2[k] != v}, "edits": lab("edits") - e0, "status": page.inner_text("#status")}
        res["tint_one"] = tint
        expect(picked == 1 and tint["changed_outside_px"] == 0 and (tint["changed_inside_px"] or 0) > 0 and tint["edits"] == 1, f"one tapped piece is recoloured and nothing outside it changes ({tint})")
        after_edit = lab("backHash()"); shot("one_recoloured")
        expect(after_edit != before_edit, "the recolour shows in the picture")

        # ---- 5. saved: the link opens the same picture, no image call
        idle(); c1 = calls()
        page.goto(URL + "?creature=" + CID); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
        again = lab("backHash()")
        if not RESUME:
            expect(page.evaluate(OTHERS, PART) == others0, "opened again: the other parts' decorations are still there")
        res["reopen"] = {"same": again == after_edit, "image_api_calls": calls() - c1, "edits": lab("edits"), "save": lab("save")}
        expect(again == after_edit and calls() == c1, f"opened again from its link: the same picture, no image API call ({again} vs {after_edit})")

        # ---- 6. undo on the new part: the recolour goes, the picture before it is back; saved again and reopened
        page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]"); page.wait_for_timeout(600)
        e1 = lab("edits"); page.click("[data-testid=undo]"); page.click("[data-testid=ask-yes]"); idle()
        undone = lab("backHash()")
        res["undo"] = {"edits_before": e1, "edits_after": lab("edits"), "same_as_before_edit": undone == before_edit}
        expect(lab("edits") == e1 - 1 and undone == before_edit, f"undo takes the last edit off and the picture before it is back ({res['undo']})")
        page.goto(URL + "?creature=" + CID); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
        expect(lab("backHash()") == before_edit, "the undone state is what was saved")
    res["image_api_calls_total"] = calls() - C0
    res["page_errors"] = errors; expect(not errors, f"no page errors ({errors})")
    browser.close()
(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("FAILED" if res["failures"] else "PASSED", res.get("creature"), res.get("seconds"), "image API calls:", res.get("image_api_calls_total"))
sys.exit(1 if res["failures"] else 0)
