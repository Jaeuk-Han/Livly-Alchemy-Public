"""장식 바꾸기 (one decoration changed for another), in the game's workshop at phone size, with real pointer events.

  python tools/e2e_swap.py --url http://127.0.0.1:8767/ --data <ALCHEMY_DATA of that server> [--only stella,chain,species,fail]

What is asked of every swap, fixed before it is applied (from the two piece records, never from the result):
  the area it may change = the whole outline of the piece that goes and of the piece that comes, and where their shadows fall,
  one texel around (the layer is resampled on screen). Outside it, 0 pixels differ, in the still pose and in walk and idle frames.
  Every other piece's record is the same before and after; the piece that went is still in its own edit.
Free: kept pictures only. The decorations to swap are first laid by the workshop's own rule placement (no model call), which
is set-up; choosing the piece, the fruit, the kind and pressing the button are pointer events. Test server and wallet only."""
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url")
if not URL:
    sys.exit("--url is required (a test server, never the demo's)")
DATA = Path(opt("--data")) / "creatures"
ONLY = set((opt("--only") or "stella,chain,species,fail").split(","))
OUT = Path("out/e2e/swap"); OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
fails, table = [], []
POSES = [("walk", 0), ("walk", 0.27), ("walk", 0.6), ("idle", 0.2), ("idle", 0.7)]


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


def expect(ok, text):
    print(("ok   " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)
    return ok


fruits = lambda: call("api/wallet")["fruits"]
calls = lambda: call("api/stats")["image_api_calls"]
lab = lambda pg, e: pg.evaluate("__lab." + e)
spent = lambda f0: {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
copies = []


def kept(sp, slot, fruit):
    """A copy of a creature the test data already has, whose `slot` was made of `fruit` (no picture is drawn)."""
    for f in sorted(DATA.glob(sp + "_*/creature.json")):
        c = json.loads(f.read_text(encoding="utf-8")); r = c.get("recipe") or {}
        if (r.get(slot) or {}).get("material") == fruit and not (c.get("saved") or {}).get("ops") and not (c.get("saved") or {}).get("parts") and not f.parent.name.endswith("swp"):
            cid = f.parent.name[:len(sp) + 5] + "swp"; shutil.rmtree(DATA / cid, ignore_errors=True); shutil.copytree(f.parent, DATA / cid)
            c["name"] = cid; c.pop("saved", None); (DATA / cid / "creature.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8"); copies.append(DATA / cid)
            return cid
    return None


def open_part(pg, cid, part):
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.evaluate("document.getElementById('reuse').checked = true")
    pg.click("[data-testid=open-livly]"); pg.click("[data-testid=to-workshop]")
    pg.click(f"[data-testid=part-{part}]"); pg.wait_for_function("!__lab.bench.moving")


LAY = """async ([slot, fruit, want]) => { const sf = SURFS.filter(s => s.slot === slot)[0]; use(sf); __lab.setPose('walk', 0);
  const can = Object.keys(CAT.materials[fruit].attach || {}).filter(k => (sf.site.holds || ['stand', 'lie']).includes(k) && (sf.site.shape === 'branch' || k !== 'hang'));
  for (const posture of [want, ...can].filter((k, i, a) => k && can.includes(k) && a.indexOf(k) === i)) {
    painted = new Uint8Array(LW * LH).fill(1); margin = 90; updateSelection(); renderMix(); $('secondary').value = fruit; renderMix();
    if (![...$('posture').options].some(o => o.value === posture)) continue; $('posture').value = posture; $('arrange').value = 'scatter';
    const n0 = ops.length; await applyPlace(); if (ops.length > n0) return { posture, pieces: ops[ops.length - 1].pieces.length, status: $('status').textContent };
    clearSelection(); }
  return { posture: null, status: $('status').textContent }; }"""


def lay(pg, slot, fruit, posture=None):
    """Set-up: this fruit's pieces on the part by the workshop's rule placement (free)."""
    r = pg.evaluate(LAY, [slot, fruit, posture]); pg.wait_for_function("!__lab.save.saving && !document.body.classList.contains('busy')", timeout=60_000)
    return r


def end_film(pg):
    """The film is its own test (e2e_duet): here it is skipped to its end."""
    pg.wait_for_function("__lab.cut.active || !document.body.classList.contains('busy')", timeout=20_000)
    t0 = time.time()
    while lab(pg, "cut")["active"] and time.time() - t0 < 60:
        if pg.is_visible("[data-testid=cut-done]"):
            pg.click("[data-testid=cut-done]")
        elif pg.is_visible("[data-testid=cut-skip]"):
            pg.click("[data-testid=cut-skip]")
        pg.wait_for_timeout(350)
    pg.wait_for_function("!__lab.save.saving && !document.body.classList.contains('busy')", timeout=60_000)


def pick(pg, slot, fruit, which, kind="swap"):
    """Second fruit, the kind, and one tap on a decoration. which(list of live pieces) -> the one to tap."""
    pg.click("[data-testid=slot-second]"); pg.click(f"[data-testid=tray-{fruit}]")
    if pg.is_visible("[data-testid=fruit-sheet]"):          # the sheet stays open when the fruit cannot be a second fruit here
        return None
    pg.click(f"[data-testid=kind-{kind}]"); pg.wait_for_function("!__lab.bench.moving")
    if kind != "swap":                         # the other kinds do not take up the picking tool by themselves
        if pg.evaluate("document.querySelector('[data-testid=tool-brush]').getAttribute('aria-pressed') !== 'true'"):
            pg.click("[data-testid=tool-brush]")
        if lab(pg, "mode") != "object":
            pg.click("[data-testid=mode-object]")
    pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(250)
    pts = [o for o in lab(pg, "objectPoints()") if not o["painted"] and o["op"] > 0]
    if "--debug" in args:
        print("   objects:", [(o["material"], o["op"], o["texels"]) for o in lab(pg, "objectPoints()")], "| part", lab(pg, "part"), "| pieces", [(p["material"], p["op"], p["gone"]) for p in lab(pg, "pieces()")])
    if not pts:
        return None
    o = None
    for _ in range(8):                         # a decoration that another part of the body covers cannot be tapped: the next one is taken
        o = which(pts); pg.mouse.click(o["x"], o["y"]); pg.wait_for_timeout(250)
        if lab(pg, "picked") == 1:
            break
        pts = [q for q in pts if q is not o]; o = None
        if not pts:
            break
    if o is None:
        pg.screenshot(path=str(OUT / "pick_missed.png")); return None
    if kind == "swap":
        pg.wait_for_function("__lab.swap && (__lab.swap.piece || __lab.swap.block)", timeout=15_000)
    return o


def swap(pg, name, slot, fruit, which, size=None, frames=True):
    """One swap through the bench. Returns a row for the table; the invariants are checked here."""
    lab(pg, "setPose('walk', 0)"); before = lab(pg, "pieces()"); f0, c0 = fruits(), calls()
    o = pick(pg, slot, fruit, which)
    if o is None:
        return {"name": name, "result": "not offered", "why": pg.inner_text("#trayname") if pg.query_selector("#trayname") else ""}
    if size:
        pg.click(f"[data-testid=swap-{size}]"); pg.wait_for_timeout(200)
    plan = lab(pg, "swap"); note = pg.inner_text("[data-testid=bench-note]"); go = pg.inner_text("[data-testid=mix-go]").split("\n")[0]
    pid = lab(pg, "pickedIds()")[0]; P = next(p for p in before if p["id"] == pid)
    row = {"name": name, "from": P.get("material"), "to": fruit, "was": P.get("posture") or "stand", "posture": plan.get("posture"), "notes": plan.get("notes"), "warn": plan.get("warn"), "seen": plan.get("seen")}
    if plan.get("block") or plan.get("need"):
        expect(pg.is_disabled("[data-testid=mix-go]") or plan.get("need"), f"{name}: a swap that cannot be made is said before anything is applied ({go!r}: {note!r})")
        if plan.get("block"):
            pg.click("[data-testid=clear-selection]") if pg.is_visible("[data-testid=clear-selection]") else None
            return {**row, "result": "blocked", "why": plan["block"]}
    pg.screenshot(path=str(OUT / f"{name}_preview.png"))
    rec = lambda p: {k: v for k, v in p.items() if k not in ("op", "n", "gone")}
    N = plan.get("piece"); pose_list = POSES if frames else POSES[:1]
    for i, (c, t) in enumerate(pose_list):                      # the pictures before, in each pose
        lab(pg, f"setPose('{c}', {t})"); lab(pg, f"keepFrame('a{i}')")
    lab(pg, "setPose('walk', 0)")
    pg.click("[data-testid=mix-go]"); end_film(pg)
    st = pg.inner_text("#status"); chk = lab(pg, "check") or {}; after = lab(pg, "pieces()")
    if chk.get("method") != "swap" or len(after) != len(before) + 1:
        expect(bool(plan.get("need")), f"{name}: not applied only when the pieces could not be had ({st!r})")
        same = [rec(p) for p in after] == [rec(p) for p in before] and not [p for p in after if p["gone"] != next(q for q in before if q["id"] == p["id"])["gone"]]
        expect(same and spent(f0) == {}, f"{name}: a swap that fails leaves every decoration and every fruit as it was (spent {spent(f0)})")
        return {**row, "result": "failed", "why": st}
    new = after[-1]
    if N:
        expect(all(abs(new[k] - N[k]) < 1e-6 if isinstance(N[k], float) else new[k] == N[k] for k in ("sprite", "height", "rot", "posture", "material", "z")) and new["root"] == N["root"],
               f"{name}: what is applied is the piece the preview showed ({new['material']} {new['posture']} at {[round(v) for v in new['root']]}, height {new['height']:.0f})")
    else:
        N = rec(new)
    worst = 0; inside = 0
    for i, (c, t) in enumerate(pose_list):                      # the area is drawn from the two records, in that pose
        lab(pg, f"setPose('{c}', {t})"); pg.evaluate("([a, b]) => __lab.regionOf([a, b])", [rec(P), {k: v for k, v in N.items()}]); lab(pg, f"keepFrame('b{i}')")
        d = lab(pg, f"diffFrames('a{i}', 'b{i}')"); worst = max(worst, d["outside"]); inside = d["inside"] if i == 0 else inside
    pg.evaluate("window.__frames = {}")
    lab(pg, "setPose('walk', 0)")
    expect(worst == 0 and inside > 0, f"{name}: outside the two outlines and their shadows 0 pixels differ, in {len(pose_list)} pose(s) (inside {inside}, outside at worst {worst}; the workshop's own count: {chk.get('changed_outside_selection_px')} px, {chk.get('layer_texels_changed_outside_selection')} texels)")
    others = [(rec(p), p["gone"]) for p in after[:-1]]
    expect([r for r, _ in others] == [rec(p) for p in before] and [p["id"] for p in after if p["gone"] and not next(q for q in before if q["id"] == p["id"])["gone"]] == [pid],
           f"{name}: every other piece's record is as it was, and the piece that went is still kept in its own edit ({len(before)} records)")
    expect(all(k in new for k in ("id", "material", "sprite", "root", "height", "posture", "z")) and new["id"] != pid, f"{name}: the piece that came has its own id, fruit, sprite, contact point, size, way of attaching and depth")
    expect(calls() == c0, f"{name}: no image API call ({calls() - c0})")
    return {**row, "result": "made", "spent": spent(f0), "size": round(new["height"] / max(1, P["height"]), 2), "status": st[:80]}


def undo(pg):
    pg.click("[data-testid=undo]"); pg.wait_for_selector("#askyes", state="visible"); pg.click("#askyes")
    pg.wait_for_function("!__lab.save.saving && !document.body.classList.contains('busy')", timeout=30_000)


def reopen(pw, cid, slot):
    """A new browser: nothing of the page that made the change is left."""
    b = pw.chromium.launch(channel="msedge", headless=True); pg = b.new_context(viewport={"width": 430, "height": 932}, has_touch=True).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    open_part(pg, cid, slot); return b, pg, errs


def page(pw):
    b = pw.chromium.launch(channel="msedge", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": 430, "height": 932}, has_touch=True).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    return b, pg, errs


def surface_hash(pg, slot):
    return pg.evaluate("slot => { const out = []; for (const sf of SURFS.filter(s => s.slot === slot)) { use(sf); out.push(__lab.layerHash()); } use(SURFS.filter(s => s.slot === slot)[0]); return out.join(','); }", slot)


def stella(pw):
    """The flower and the star on Stella's back: pick, change, walk, save, open again, take back."""
    print("\n== stella: bellflower -> star on the back")
    cid = call("api/creatures", {"species": "stella"})["id"]; call(f"api/creatures/{cid}/slots/back", {"material": "cat_grass", "reuse": True})
    b, pg, errs = page(pw); open_part(pg, cid, "back")
    r = lay(pg, "back", "white_bellflower", "stand"); expect((r.get("pieces") or 0) >= 3, f"set-up: {r.get('pieces')} bellflowers on the cat grass ({r['status'][:50]})")
    pg.goto(URL + "?creature=" + cid); open_part(pg, cid, "back")
    lab(pg, "setPose('walk', 0)"); lab(pg, "keepFrame('start')"); h0 = surface_hash(pg, "back"); f0 = fruits(); n0 = len([p for p in lab(pg, "pieces()") if p["material"] == "white_bellflower"])
    start = pg.evaluate("__lab.keepFrame('zero') && 1")
    row = swap(pg, "stella_back", "back", "star_ornament", lambda pts: min((o for o in pts if o["material"] == "white_bellflower"), key=lambda o: o["root_y"] - o["height"])); table.append(row)
    pcs = lab(pg, "pieces()"); live = [p for p in pcs if not p["gone"]]
    expect(row.get("result") == "made" and len([p for p in live if p["material"] == "white_bellflower"]) == n0 - 1 and len([p for p in live if p["material"] == "star_ornament"]) == 1,
           f"one bellflower of {n0} is a star now, the other {n0 - 1} and the grass are there ({row.get('status')})")
    expect(row.get("spent") == {"star_ornament": 1}, f"the star is taken once, as a second fruit ({row.get('spent')})")
    pg.screenshot(path=str(OUT / "stella_after.png")); h1 = surface_hash(pg, "back")
    b2, pg2, errs2 = reopen(pw, cid, "back")
    expect(surface_hash(pg2, "back") == h1 and [p["id"] for p in lab(pg2, "pieces()")] == [p["id"] for p in pcs] and "복원" in pg2.inner_text("#savestate"),
           f"opened in a new browser: the same layers and the same records, restored from the history ({pg2.inner_text('#savestate')[:40]})")
    # picked again there: the star is an object like any other
    o = pick(pg2, "back", "seashell", lambda pts: next(q for q in pts if q["material"] == "star_ornament"))
    expect(o is not None and lab(pg2, "swap") and lab(pg2, "swap").get("piece"), "the star can be picked and changed again after the restore")
    pg2.click("[data-testid=clear-selection]"); pg2.click("[data-testid=tool-brush]") if pg2.evaluate("document.querySelector('[data-testid=tool-brush]').getAttribute('aria-pressed') === 'true'") else None
    f1 = fruits(); undo(pg2); lab(pg2, "setPose('walk', 0)")
    expect(surface_hash(pg2, "back") == h0 and not [p for p in lab(pg2, "pieces()") if p["gone"]] and fruits() == f1,
           "taken back in that browser: the flower is there again, the layers are what they were before the swap, and no fruit moves")
    b2.close()
    # again with the same two fruits: nothing more is taken
    pg.goto(URL + "?creature=" + cid); open_part(pg, cid, "back"); f2 = fruits()
    row2 = swap(pg, "stella_back_again", "back", "star_ornament", lambda pts: min((o for o in pts if o["material"] == "white_bellflower"), key=lambda o: o["root_y"] - o["height"]), frames=False)
    expect(row2.get("result") == "made" and spent(f2) == {}, f"the same swap after taking it back costs nothing more ({spent(f2)})")
    expect(not errs and not errs2, f"no page errors ({(errs + errs2)[:3]})"); b.close()


def chain(pw):
    """Not a deer, not the back: swap, colour, swap again, walk, save, a new browser, then back one step at a time."""
    print("\n== chain: Tori's ribbon ear")
    cid = kept("tori", "ear", "wreath_ribbon")
    if not expect(bool(cid), "the test data has a Tori whose ears are made of ribbon"):
        return
    b, pg, errs = page(pw); open_part(pg, cid, "ear")
    r = lay(pg, "ear", "pearl"); expect((r.get("pieces") or 0) >= 1, f"set-up: {r.get('pieces')} pearls on an ear ({r.get('posture')})")
    pg.goto(URL + "?creature=" + cid); open_part(pg, cid, "ear"); f0 = fruits(); hs = [surface_hash(pg, "ear")]
    any1 = lambda m: (lambda pts: max((o for o in pts if o["material"] == m), key=lambda o: o["texels"]))
    r1 = swap(pg, "chain_1_pearl_to_star", "ear", "star_ornament", any1("pearl")); table.append(r1); hs.append(surface_hash(pg, "ear"))
    # colour on the star that came in
    o = pick(pg, "ear", "red_mushroom", any1("star_ornament"), kind="tone")
    pg.click("[data-testid=mix-go]"); pg.wait_for_function("!__lab.save.saving && !document.body.classList.contains('busy')", timeout=30_000); hs.append(surface_hash(pg, "ear"))
    expect(hs[2] != hs[1] and (lab(pg, "check") or {}).get("method") == "recolor", f"the star that came in takes a colour like any decoration ({pg.inner_text('#status')[:50]})")
    r2 = swap(pg, "chain_2_tinted_star_to_shell", "ear", "seashell", any1("star_ornament")); table.append(r2); hs.append(surface_hash(pg, "ear"))
    pcs = lab(pg, "pieces()")
    expect(r1.get("result") == "made" and r2.get("result") == "made" and len([p for p in pcs if p["gone"]]) == 2, f"swapped, coloured, swapped again: two pieces are kept as gone, one shell stands ({[p['material'] for p in pcs if not p['gone']][-3:]})")
    pg.screenshot(path=str(OUT / "chain_after.png"))
    b2, pg2, errs2 = reopen(pw, cid, "ear")
    expect(surface_hash(pg2, "ear") == hs[3] and "복원" in pg2.inner_text("#savestate"), f"a new browser restores it from the history ({pg2.inner_text('#savestate')[:40]})")
    back = []
    for want in (hs[2], hs[1], hs[0]):
        undo(pg2); back.append(surface_hash(pg2, "ear") == want)
    expect(all(back), f"taken back one step at a time there: the tinted star, the plain star, the pearl, each exactly as it was ({back})")
    expect(not errs and not errs2, f"no page errors ({(errs + errs2)[:3]})"); b2.close(); b.close()


# Combinations that were not used while the feature was written (that was bellflower -> star on Stella's back).
COMBOS = [("stella", "horn", "dry_twig", True, "snow_crystal", "castle_bell"), ("rozerula", "horn", "snow_crystal", True, "pearl", "wreath_ribbon"),
          ("lepus", "tail", "wreath_ribbon", False, "pearl", "red_mushroom"), ("tori", "back", "grass_seed", True, "wreath_ribbon", "snow_crystal"),
          ("pygmy", "tail", "wreath_ribbon", False, "seashell", "snow_crystal"), ("momori", "ear", "star_ornament", False, "red_mushroom", "white_bellflower"),
          ("pongu", "tail", "castle_bell", False, "star_ornament", "seashell"), ("momoth", "back", "wildflower_seed", True, "star_ornament", "seashell"),
          ("pigmy_mound", "ear", "wreath_ribbon", False, "castle_bell", "pearl"), ("momoth", "back", "grass_seed", True, "seashell", "wreath_ribbon"),
          ("lepus", "back", "grass_seed", True, "snow_crystal", "white_bellflower")]


def species(pw):
    print("\n== nine species, fruits and parts not used while it was written")
    for sp, slot, main, shared, a, c in COMBOS:
        name = f"{sp}_{slot}_{a}_to_{c}"
        try:
            if shared:
                cid = call("api/creatures", {"species": sp})["id"]; call(f"api/creatures/{cid}/slots/{slot}", {"material": main, "reuse": True})
            else:
                cid = kept(sp, slot, main)
            if not cid:
                table.append({"name": name, "result": "no creature", "why": f"the test data has no {sp} with {slot} of {main}"}); continue
            b, pg, errs = page(pw); open_part(pg, cid, slot); r = lay(pg, slot, a)
            if not r.get("posture"):
                table.append({"name": name, "result": "set-up failed", "why": r["status"]}); b.close(); continue
            pg.goto(URL + "?creature=" + cid); open_part(pg, cid, slot); h0 = surface_hash(pg, slot)
            row = swap(pg, name, slot, c, lambda pts: max((o for o in pts if o["material"] == a), key=lambda o: o["texels"])); row["laid"] = f"{r['pieces']} {r['posture']}"; table.append(row)
            if row.get("result") == "made":
                pg.screenshot(path=str(OUT / f"{name}.png")); h1 = surface_hash(pg, slot)
                b2, pg2, e2 = reopen(pw, cid, slot); ok = surface_hash(pg2, slot) == h1; undo(pg2)
                expect(ok and surface_hash(pg2, slot) == h0 and not e2, f"{name}: restored in a new browser and taken back to what it was"); b2.close()
            expect(not errs, f"{name}: no page errors ({errs[:2]})"); b.close()
        except Exception as e:
            expect(False, f"{name}: {type(e).__name__}: {str(e)[:200]}")


def fail(pw):
    """The answer about the fruit does not come, and the save does not go through: the old decoration and the fruits stay."""
    print("\n== fail: the request fails, the save fails")
    cid = call("api/creatures", {"species": "stella"})["id"]; call(f"api/creatures/{cid}/slots/back", {"material": "grass_seed", "reuse": True})
    b, pg, errs = page(pw); open_part(pg, cid, "back"); lay(pg, "back", "wildflower_seed"); pg.goto(URL + "?creature=" + cid); open_part(pg, cid, "back")
    h0 = surface_hash(pg, "back"); f0 = fruits(); before = lab(pg, "pieces()")
    pg.route("**/api/creatures/*/quote", lambda r: r.fulfill(status=502, headers={"Content-Type": "application/json"}, body=json.dumps({"error": "서버가 답하지 못했습니다."})))
    pick(pg, "back", "pearl", lambda pts: pts[0]); pg.click("[data-testid=mix-go]"); end_film(pg)
    expect(surface_hash(pg, "back") == h0 and lab(pg, "pieces()") == before and fruits() == f0, f"the request fails: nothing was taken out, nothing put in, no fruit taken ({pg.inner_text('#status')[:60]!r})")
    pg.unroute("**/api/creatures/*/quote")
    pg.goto(URL + "?creature=" + cid); open_part(pg, cid, "back")
    pg.route("**/api/creatures/*/save", lambda r: r.fulfill(status=500, headers={"Content-Type": "application/json"}, body=json.dumps({"error": "저장소에 쓸 수 없습니다."})))
    pick(pg, "back", "pearl", lambda pts: pts[0]); pg.click("[data-testid=mix-go]")
    pg.wait_for_function("__lab.save.error || (__lab.cut.outcome && __lab.cut.phase !== 'brew')", timeout=60_000); end = lab(pg, "cut")
    t0 = time.time()
    while lab(pg, "cut")["active"] and time.time() - t0 < 60:
        for sel in ("[data-testid=cut-done]", "[data-testid=cut-skip]"):
            if pg.is_visible(sel):
                pg.click(sel); break
        pg.wait_for_timeout(350)
    expect(bool(lab(pg, "save")["error"]) and fruits() == f0, f"the save fails: it is said, and no fruit is taken ({pg.inner_text('#savestate')[:60]!r})")
    pg.unroute("**/api/creatures/*/save")
    b2, pg2, e2 = reopen(pw, cid, "back")
    expect(surface_hash(pg2, "back") == h0 and [p["id"] for p in lab(pg2, "pieces()")] == [p["id"] for p in before], "opened again: the decoration that was to go is there, as last saved"); b2.close()
    expect(not errs, f"no page errors ({errs[:3]})"); b.close()


with sync_playwright() as pw:
    for name, fn in (("stella", stella), ("chain", chain), ("species", species), ("fail", fail)):
        if name in ONLY:
            try:
                fn(pw)
            except Exception as e:
                expect(False, f"{name}: {type(e).__name__}: {str(e)[:300]}")
for d in copies:
    shutil.rmtree(d, ignore_errors=True)
print("\n-- swaps tried")
for r in table:
    print(json.dumps(r, ensure_ascii=False))
(OUT / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n" + ("PASSED" if not fails else f"FAILED ({len(fails)})"))
sys.exit(1 if fails else 0)
