"""The game view end to end, real pointer, phone-sized: island -> harvest -> workshop bench -> mix on a painted part
-> walk -> saved and opened again -> undo everything and mix the same two fruits again -> one object re-coloured.
Then the lab's own "AI 제안으로 조각 놓기" button is pressed once. Exits 1 when a check fails.

  python tools/e2e_game.py                    a fresh stella with cat grass on its back (paid: 1 first alchemy), then the flow
  python tools/e2e_game.py --creature ID      an existing creature whose back already has a main fruit
  python tools/e2e_game.py --species ID       the same flow on another species (ALCHEMY_URL picks the server: use the test server)
Paid in the flow: the secondary fruit's pieces once, one layout call per mix by the model.
Out: out/e2e/game/ (result.json, NN_*.png at 430x932)."""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL, OUT = os.environ.get("ALCHEMY_URL", "http://127.0.0.1:8765/"), ROOT / "out" / "e2e" / ("game" + ("_" + opt("--species") if opt("--species") else ""))
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
MAIN, FRUIT, TINT = "cat_grass", "white_bellflower", "wildflower_seed"
# where the brush goes, as shares of the back's width. The check stays the same on every body: what lies right of 0.62 must
# not change. On a short back the brush's own width reaches further in shares, so the stroke is given further left there.
PAINT = tuple(float(x) for x in opt("--paint", "0.30,0.56").split(","))
KEEP = tuple(float(x) for x in opt("--keep", "0.62,1").split(","))      # the stretch of the back that must come out bit for bit the same (a body whose head covers the front of its back is painted at the rear and kept at the front)
res = {"steps": {}, "failures": []}


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        res["failures"].append(what)


fruits = lambda: call("api/wallet")["fruits"]
calls = lambda: call("api/stats")["image_api_calls"]
call("api/wallet", {"reset": True, "island": True})
CID = opt("--creature")
if not CID:                 # "the stella I dressed in cat grass before": made ahead, like a creature from an earlier visit
    CID = call("api/creatures", {"species": opt("--species", "stella")})["id"]
    call(f"api/creatures/{CID}/slots/back", {"material": MAIN, "reuse": False})
    call("api/wallet", {"reset": True, "island": True})
res["creature"] = CID

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 430, "height": 932})
    page.add_init_script("localStorage.setItem('livlyDev', '1')")      # the log drawer (the lab) is hidden from players
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    ready = lambda: page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
    idle = lambda: page.wait_for_function("!document.body.classList.contains('busy') && !window.__lab.save.saving", timeout=600_000)
    n = [0]

    def shot(name, full=False):
        n[0] += 1; page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / f"{n[0]:02d}_{name}.png"), full_page=full)

    def tool(name, on=True):
        if (page.get_attribute(f"[data-testid=tool-{name}]", "aria-pressed") == "true") != on:
            page.click(f"[data-testid=tool-{name}]")
        page.wait_for_function("!__lab.bench.moving")          # the stage has finished zooming onto the part

    def paint(a, b):
        """Brush over the back between two shares of the torso's width (0 = head end on screen-left)."""
        tool("brush"); page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(120)
        top = lab("backBox()"); span = top[-1][2] - top[0][2]
        pts = [p for p in top if top[0][2] + span * a <= p[2] <= top[0][2] + span * b]
        for dy in (6, 20, 34):
            page.mouse.move(pts[0][0], pts[0][1] + dy); page.mouse.down()
            for x, y, _ in pts:
                page.mouse.move(x, y + dy, steps=2)
            page.mouse.up()

    # ---- 1. island: the tree is ripe, the fruit is not in the bag yet
    page.goto(URL + "?creature=" + CID); ready(); page.wait_for_timeout(500)
    expect(lab("screen") == "island" and page.is_visible("[data-testid=harvest]"), "the island opens with my Livly and a ripe tree")
    expect(fruits()[FRUIT] == 0, "before the harvest the bag has no white bellflower")
    shot("island_ripe")
    # ---- 1b. the avatar stands on the island; drag the Livly up and it hangs from the hand, let go and it drops where it is
    expect(page.is_visible("[data-testid=avatar] .av-head"), "the player's avatar stands on the island")
    x, y = lab("torsoAt()"); h0 = lab("frameHash('idle', 0)")
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x - 10, y - 60, steps=6); page.mouse.move(x - 50, y - 140, steps=10); page.wait_for_timeout(400)
    up = lab("lift"); shot("livly_lifted")
    expect(up and up["held"] and up["y"] < -20 and up["x"] < -20 and lab("isle")["y"] < -60, f"dragging picks the Livly up and carries it where the pointer goes: {up} {lab('isle')}")
    expect("is-lifting" in page.get_attribute("[data-testid=avatar]", "class"), "the avatar looks up and raises its arms while the Livly is in the air")
    page.mouse.up(); page.wait_for_timeout(1600)
    expect(lab("lift") is None and lab("isleX") < -20, f"let go: it drops and stays where it was put down ({lab('isleX')})")
    res["lift"] = {"lifted": up, "put_down_at": lab("isleX")}
    shot("livly_put_down")
    page.click("[data-testid=harvest]"); page.wait_for_selector("[data-testid=harvest-fx]:not([hidden])", state="attached"); page.wait_for_timeout(450); shot("harvest_ripple")
    card = page.inner_text("#islandhint")
    expect(fruits()[FRUIT] == 5 and page.locator(".sheet:visible").count() == 0, f"one tap on the bubble: ripple and drops, no window, 5 go straight into the inventory ({fruits()[FRUIT]})")
    page.wait_for_timeout(1700)
    expect(not page.is_visible("[data-testid=harvest]"), "the tree cannot be harvested twice")
    page.click("[data-testid=open-inventory]"); shot("item_menu"); page.click("[data-testid=menu-inventory]"); page.wait_for_selector("[data-testid=inventory]")
    expect("x5" in page.inner_text(f"[data-testid=inv-{FRUIT}]"), "the inventory's tree fruit tab shows the harvested fruit with x5 in its cell")
    shot("inventory"); page.click("[data-testid=inventory-ok]")
    res["steps"]["harvest"] = {"card": card, "fruits": fruits()}

    # ---- 2. workshop: my Livly first, then a part, then fruits from the tray into the two slots
    page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]")
    expect(lab("screen") == "workshop" and lab("bench")["mode"] == "show" and page.get_attribute("[data-testid=part-whole]", "aria-pressed") == "true", "the workshop opens on my whole Livly")
    z0 = lab("bench")["zoom"]; page.click("[data-testid=part-back]"); page.wait_for_timeout(200); mid = lab("bench"); page.wait_for_function("!__lab.bench.moving")
    expect(mid["moving"] and z0 < mid["zoom"] < lab("bench")["zoom"] and lab("bench")["dim"] == 1 and page.get_attribute("[data-testid=part-back]", "aria-pressed") == "true",
           f"picking 등 zooms the stage onto it, in motion ({z0} -> {mid} -> {lab('bench')})")
    expect(MAIN in page.inner_html("[data-testid=slot-main]"), "the main slot shows the fruit it already wears")
    page.click("[data-testid=slot-second]"); page.wait_for_selector("[data-testid=fruit-sheet]", state="visible"); shot("fruit_sheet")      # a slot opens the fruit sheet
    page.click(f"[data-testid=tray-{FRUIT}]"); expect(not page.is_visible("[data-testid=fruit-sheet]"), "picking a fruit closes the sheet")
    second = page.inner_text("[data-testid=slot-second]")
    expect("보유 5" in second and "1개 사용" in second and "×1" in page.inner_text("[data-testid=mix-go]") and "1개" in page.inner_text("[data-testid=bench-cost]"), f"the tapped fruit lands in the secondary slot with 5 owned and 1 to be used; the button and the cost line say it costs 1 ({second!r})")
    shot("bench_two_fruits", full=True)

    # ---- 3. paint the left of the back only, mix there, the right keeps its grass
    keep0 = lab(f"sideHash({KEEP[0]}, {KEEP[1]})"); e0, c0, f0 = lab("edits"), calls(), fruits()
    paint(*PAINT)
    expect(page.inner_text("[data-testid=mix-go]").startswith("칠한 곳에 장식 추가"), "with an area painted the button says it mixes there only")
    shot("painted_left")
    t0 = time.time(); page.click("[data-testid=mix-go]")
    # the potion film plays over the wait: stir, fruits, the stir loop until the picture is here, then bottle, hand over, new look
    page.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    page.wait_for_function("__lab.cut.phase === 'brew' && __lab.cut.beat === 'first'", timeout=30_000); page.wait_for_timeout(900); shot("film_fruits")
    page.wait_for_function("__lab.cut.beat === 'stir'", timeout=30_000); page.wait_for_timeout(1400); shot("film_stir_loop")
    idle(); secs = round(time.time() - t0, 1)
    page.wait_for_function("__lab.cut.phase === 'qte'", timeout=20_000); page.wait_for_timeout(500); shot("film_hand_it_over")
    tq = lab("cut.time"); page.mouse.click(215, 420); page.wait_for_function("__lab.cut.phase === 'give'", timeout=1_500)          # one tap moves on at once; untouched it waits 2.6 s
    cut = lab("cut"); expect(cut["time"] - tq < 1.5, f"a tap hands the potion over at once: {tq} -> {cut}")
    page.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=15_000); shot("film_new_look")
    film = {"seconds_to_result": secs, "seconds_to_card": round(time.time() - t0, 1)}
    page.click("[data-testid=cut-done]"); expect(not page.is_visible("[data-testid=cutscene]"), "the film closes back onto the workshop")
    c = lab("check") or {}
    keep1 = lab(f"sideHash({KEEP[0]}, {KEEP[1]})")
    res["film"] = film
    step = {"seconds": secs, "status": page.inner_text("#status"), "edits": lab("edits") - e0, "image_api_calls": calls() - c0,
            "pieces": c.get("pieces_added"), "changed_outside_selection_px": c.get("changed_outside_selection_px"),
            "layer_texels_changed_outside": c.get("layer_texels_changed_outside_selection"),
            "right_side_texels": keep1["texels"], "right_side_same": keep0 == keep1, "fruits_spent": {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}}
    L = lab("layout")
    if L:
        step["layout"] = {"marks": len(L["marks"]), "pieces": L["pieces"], "api_seconds": L["api_seconds"],
                          "as_proposed": sum(1 for x in L["notes"] if not x["fixes"] and not x.get("dropped")),
                          "corrected": sum(1 for x in L["notes"] if x["fixes"] and not x.get("dropped")), "dropped": sum(1 for x in L["notes"] if x.get("dropped"))}
    res["steps"]["mix_left"] = step
    expect(step["edits"] == 1 and (step["pieces"] or 0) > 0, f"the mix is applied as recorded pieces ({step['pieces']})")
    expect(step["changed_outside_selection_px"] == 0 and step["layer_texels_changed_outside"] == 0, "nothing outside the painted area changed")
    expect(step["right_side_same"] and keep1["texels"] > 0, f"the grass away from the stroke is untouched ({keep1['texels']} texels identical, shares {KEEP})")
    expect(step["fruits_spent"] == {FRUIT: 1}, f"the bag lost exactly one secondary fruit ({step['fruits_spent']})")
    tool("brush", False); shot("mixed_left")
    page.click("[data-testid=part-whole]"); page.wait_for_function("!__lab.bench.moving")      # a small change stays in the close-up: the whole Livly and its motion are one tap away
    for i, name in ((1, "walk_a"), (5, "walk_b")):
        page.evaluate(f"__lab.setPose('walk', {i / 8})"); shot(name)
    page.click("[data-testid=clip-idle]"); page.wait_for_timeout(700); shot("idle")
    page.click("[data-testid=open-log]"); page.wait_for_timeout(200); shot("log", full=True); page.click("[data-testid=close-log]")

    # ---- 4. saved, opened again: same picture, nothing drawn anew
    idle(); h, c1 = lab("backHash()"), calls()
    page.goto(URL + "?creature=" + CID); ready()
    res["steps"]["reopen"] = {"same_layers": lab("backHash()") == h, "edits": lab("edits"), "image_api_calls": calls() - c1}
    expect(lab("backHash()") == h and calls() == c1, "opened again from the link: the same layers, no image API call")

    # ---- 5. undo everything, then the same two fruits again: no second charge
    page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]")
    while lab("edits") > 0:
        page.click("[data-testid=undo]"); page.click("[data-testid=ask-yes]"); idle()
    f1 = fruits()
    expect(FRUIT not in page.inner_html("[data-testid=slot-second]"), "after undoing, the bench no longer shows the fruit that was taken back as what the part carries")
    page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{FRUIT}]")
    expect(FRUIT in page.inner_html("[data-testid=slot-second]") and "추가 사용 없음" in page.inner_text("[data-testid=slot-second]"),
           "picked again, the bench knows this secondary fruit is already paid for")
    paint(*PAINT); page.click("[data-testid=mix-go]"); page.click("[data-testid=cut-skip]"); page.wait_for_selector("[data-testid=brew]", state="visible", timeout=20_000)      # skipped: the flask in the card shows the wait
    idle(); page.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=30_000); page.click("[data-testid=cut-done]")      # skipping the wait still shows the new look
    again = {"edits": lab("edits"), "fruits_spent": {k: f1[k] - v for k, v in fruits().items() if f1[k] != v}, "status": page.inner_text("#status")}
    res["steps"]["undo_then_same_mix"] = again
    expect(again["edits"] == 1 and again["fruits_spent"] == {}, f"the same mix after undo takes no fruit ({again['fruits_spent']})")
    tool("brush", False)

    # ---- 6. only where I want: one grass tuft on the right, coloured with another fruit
    tool("brush"); page.click("[data-testid=mode-object]"); page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(120)
    grass = [o for o in lab("objectPoints()") if o["material"] == MAIN]
    o = sorted(grass, key=lambda q: -q["x"])[1]
    page.mouse.move(o["x"], o["y"]); page.mouse.down(); page.mouse.move(o["x"] + 2, o["y"] + 1, steps=2); page.mouse.up()
    picked = lab("picked")
    page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{TINT}]"); page.click("[data-testid=kind-tone]")
    shot("one_object_picked", full=True)
    f2, c2 = fruits(), calls(); page.click("[data-testid=mix-go]"); idle()
    c = lab("check") or {}
    tint = {"picked": picked, "changed_inside_px": c.get("changed_inside_selection_px"), "changed_outside_px": c.get("changed_outside_selection_px"),
            "image_api_calls": calls() - c2, "fruits_spent": {k: f2[k] - v for k, v in fruits().items() if f2[k] != v}}
    res["steps"]["tint_one"] = tint
    expect(picked == 1 and tint["changed_outside_px"] == 0 and (tint["changed_inside_px"] or 0) > 0, f"one tapped tuft is recoloured and nothing else ({tint})")
    shot("one_object_recoloured"); tool("brush"); page.click("[data-testid=mode-paint]"); tool("brush", False)      # the pick modes show once a brush is in hand

    # ---- 7. the lab's own button "AI 제안으로 조각 놓기", pressed for real
    idle(); page.set_viewport_size({"width": 1400, "height": 1100})
    page.goto(URL + "lab?creature=" + CID); ready()
    page.click("[data-testid=mode-paint]"); tool("brush")
    page.evaluate("window.scrollTo(0, 0); __lab.setPose('walk', 0.2)"); page.wait_for_timeout(120)
    top = lab("backBox()"); span = top[-1][2] - top[0][2]
    pts = [p for p in top if top[0][2] + span * 0.6 <= p[2] <= top[0][2] + span * 0.84]
    for dy in (14, 40):
        page.mouse.move(pts[0][0], pts[0][1] + dy); page.mouse.down()
        for x, y, _ in pts:
            page.mouse.move(x, y + dy, steps=2)
        page.mouse.up()
    page.select_option("[data-testid=secondary]", FRUIT)
    f3, e3 = fruits(), lab("edits")
    expect(page.is_enabled("[data-testid=mix-look-ai]"), "the lab button is enabled once an area is painted")
    page.click("[data-testid=mix-look-ai]"); idle()
    c = lab("check") or {}
    btn = {"applied": lab("edits") == e3 + 1, "pieces": c.get("pieces_added"), "changed_outside_px": c.get("changed_outside_selection_px"),
           "status": page.inner_text("#status"), "fruits_spent": {k: f3[k] - v for k, v in fruits().items() if f3[k] != v}}
    res["steps"]["lab_button"] = btn
    expect(btn["applied"] and btn["changed_outside_px"] == 0, f"the button places pieces inside the painted area only ({btn['pieces']})")
    tool("brush", False); page.locator("[data-testid=stage]").screenshot(path=str(OUT / "lab_button.png"))
    idle()
    res["page_errors"] = errors
    expect(not errors, f"no page errors ({errors})")
    browser.close()
res["fruits_end"] = fruits()
(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("FAILED" if res["failures"] else "PASSED", res["creature"])
sys.exit(1 if res["failures"] else 0)
