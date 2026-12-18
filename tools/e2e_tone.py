"""Selecting by object, recolouring in the page (no image API), and a look mix tucked behind the front pieces.
Real browser, real pointer input. Exits 1 when a check fails.

  python tools/e2e_tone.py                               fresh stella: 1 first alchemy + 1 detail call (paid)
  python tools/e2e_tone.py --creature ID --stored-look N  an existing creature and its stored detail answer N (no paid call)

From one and the same green grass, four results side by side (each is undone before the next):
  1 tips only, fading white      (objects swept, 끝에서부터 옅어지게)
  2 a few left clumps, root to tip (objects swept, one wrong pick removed with the eraser)
  3 every other clump            (objects swept, 하나 걸러 고르기)
  4 white flowers among the grass (look mix, detail model, tucked behind the front clumps)
Out: out/e2e/tone/ (result.json, four_up.png, four_up_closeup.png, preview_*.png)."""
import json
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
URL = args[args.index("--url") + 1] if "--url" in args else os.environ.get("ALCHEMY_URL", "http://127.0.0.1:8765/")
CID = args[args.index("--creature") + 1] if "--creature" in args else None
STORED = int(args[args.index("--stored-look") + 1]) if "--stored-look" in args else None
OUT = ROOT / "out" / "e2e" / "tone"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
res = {"url": URL, "steps": [], "failures": []}
POSE = ("walk", 0.2)
MIX = {"secondary": "white_bellflower", "mode": "look", "attr": None}


def step(name, **data):
    res["steps"].append({"step": name, **data})
    print(name, json.dumps(data, ensure_ascii=False)[:1400])


def expect(ok, what):
    if not ok:
        res["failures"].append(what)
        print("FAIL:", what)


def get(path):
    return json.loads(urllib.request.urlopen(URL + path).read())


def finish():
    res["passed"] = not res["failures"]
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PASSED" if res["passed"] else f"FAILED ({len(res['failures'])}): " + "; ".join(res["failures"]))
    sys.exit(0 if res["passed"] else 1)


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 1100})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    calls0 = get("api/stats")["image_api_calls"]

    if CID:
        page.goto(URL + "lab?creature=" + CID)
        page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
    else:
        page.goto(URL + "lab")
        page.request.post(URL + "api/wallet", data={"reset": True})
        page.reload()
        page.wait_for_selector("[data-testid=material-back-cat_grass]")
        page.select_option("[data-testid=species]", "stella")
        page.click("[data-testid=material-back-cat_grass]")
        page.click("[data-testid=alchemize]")
        page.wait_for_function("window.__lab.ready && !document.body.classList.contains('busy')", timeout=600_000)
    cid = lab("id")
    while lab("edits") > 0 and "--clean" in args:            # leftovers of an interrupted run
        page.click("[data-testid=undo]"); page.wait_for_timeout(1500)
    expect(lab("edits") == 0, "the creature must start without edits")
    fruits0 = get("api/wallet")["fruits"]
    paid_before = lab("recipe")["back"].get("secondary") == "white_bellflower"

    def pose():
        page.evaluate(f"window.scrollTo(0, 0); __lab.setPose('{POSE[0]}', {POSE[1]})")
        page.wait_for_timeout(120)

    def shot(name):
        pose()
        page.locator("[data-testid=stage]").screenshot(path=str(OUT / name))
        return Image.open(OUT / name).convert("RGB")

    def size(v):
        page.evaluate(f"(() => {{ const e = document.getElementById('size'); e.value = {v}; e.dispatchEvent(new Event('input')); }})()")

    def sweep(points, tool="brush"):
        if page.get_attribute(f"[data-testid=tool-{tool}]", "aria-pressed") != "true":
            page.click(f"[data-testid=tool-{tool}]")
        page.evaluate("window.scrollTo(0, 0)")
        if callable(points):
            points = points()
        page.mouse.move(points[0]["x"], points[0]["y"]); page.mouse.down()
        for p in points[1:]:
            page.mouse.move(p["x"], p["y"], steps=5)
        page.mouse.up()

    def wait_applied(edits):
        page.wait_for_function("!document.body.classList.contains('busy')", timeout=600_000)
        if lab("edits") != edits:
            expect(False, f"edit not applied: {page.inner_text('#status')}")
            finish()
        page.wait_for_function("!window.__lab.save.saving && ['saved', 'error'].includes(window.__lab.save.state)", timeout=60_000)
        expect(lab("save.state") == "saved", "not saved: " + lab("save.text"))

    def undo():
        page.click("[data-testid=undo]")
        wait_applied(0)
        same = lab("backHash()") == first
        expect(same, "undo did not bring back the first grass")
        return same

    def zero_outside(c, name):
        expect(c["changed_outside_selection_px"] == 0 and c["layer_texels_changed_outside_selection"] == 0, f"{name}: pixels changed outside the selection")
        expect(c["unselected_material_texels_before"] == c["unselected_material_texels_after"], f"{name}: unselected growth changed")

    def tone(blend, fade, reach=50):
        page.select_option("[data-testid=secondary]", "white_bellflower")
        page.select_option("[data-testid=tone-blend]", blend)
        page.select_option("[data-testid=tone-fade]", fade)
        page.evaluate(f"document.getElementById('tonereach').value = {reach}")
        n = get("api/stats")["image_api_calls"]
        page.click("[data-testid=mix-color]")
        wait_applied(1)
        c = lab("check")
        expect(get("api/stats")["image_api_calls"] == n and c["image_api_calls"] == 0, "recolouring called the image API")
        return c

    pose()
    first = lab("backHash()")
    imgs = [shot("0_first_grass.png")]

    ONLY_LOOK = "--only-look" in args
    def band(a, b, dy):
        top = lab("backBox()"); span = top[-1][2] - top[0][2]
        return [{"x": p[0], "y": p[1] + dy} for p in top if top[0][2] + span * a < p[2] < top[0][2] + span * b]
    if not ONLY_LOOK:
        # ---------------- 1. tips only, fading
        page.click("[data-testid=mode-object]")
        pts = sorted(lab("objectPoints()"), key=lambda p: p["x"])
        all_n = len(pts)
        sweep([p for p in pts if p["row"] == "ridge"]); sweep([p for p in pts if p["row"] != "ridge"])
        picked_all = lab("picked")
        page.locator("[data-testid=stage]").screenshot(path=str(OUT / "preview_1_all_objects.png"))
        c = tone("tone", "tip", 55)
        zero_outside(c, "tips")
        step("1_tips_fading", objects_on_back=all_n, objects_picked=picked_all, pick_info=None, preview_texels=c["preview_texels"],
             recoloured=c["preview_texels_recoloured"], root_quarter=[c["root_quarter_texels_recoloured"], c["root_quarter_texels"]],
             changed_outside_selection_px=c["changed_outside_selection_px"], card=page.locator("[data-testid=recipe-edit-1]").inner_text())
        expect(picked_all == all_n, f"a sweep over every object should pick all of them ({picked_all}/{all_n})")
        expect(c["root_quarter_texels_recoloured"] < 0.05 * c["root_quarter_texels"], "tips only: the roots should keep their colour")
        expect(0.2 * c["preview_texels"] < c["preview_texels_recoloured"] < 0.9 * c["preview_texels"], "tips only: part of each object should change, not all")
        imgs.append(shot("1_tips.png"))
        step("1_undo", back_identical_to_first_grass=undo())

        # ---------------- 2. a few left clumps, root to tip; one wrong pick taken out
        pose()
        sweep(lambda: sorted(sorted(lab("objectPoints()"), key=lambda p: p["root_x"])[:6], key=lambda p: p["x"]))
        after_sweep = [p for p in lab("objectPoints()") if p["picked"]]
        if not after_sweep:
            print("DEBUG", lab("mode"), lab("picked"), page.get_attribute("[data-testid=tool-brush]", "aria-pressed"), page.inner_text("#status"), page.inner_text("[data-testid=pick-info]"), [(round(p["x"]), round(p["y"])) for p in pts[:6]])
            page.screenshot(path=str(OUT / "debug.png")); finish()
        wrong = max(after_sweep, key=lambda p: p["root_x"])
        size(8)
        def tap():
            w = next(p for p in lab("objectPoints()") if p["root_x"] == wrong["root_x"] and p["root_y"] == wrong["root_y"])
            return [w, {"x": w["x"] + 1, "y": w["y"] + 1}]
        sweep(tap, "eraser")
        size(30)
        after_erase = [p for p in lab("objectPoints()") if p["picked"]]
        page.click("[data-testid=margin-90]")            # room chosen after the objects: must not pull in more objects
        after_margin = [p for p in lab("objectPoints()") if p["picked"]]
        page.click("[data-testid=margin-0]")
        info = page.inner_text("[data-testid=pick-info]")
        page.locator("[data-testid=stage]").screenshot(path=str(OUT / "preview_2_left_clumps.png"))
        expect(len(after_erase) == len(after_sweep) - 1 and wrong["root_x"] not in [p["root_x"] for p in after_erase], "the eraser did not take out exactly the one object")
        expect(len(after_margin) == len(after_erase), "choosing room pulled in other objects")
        expect(3 <= len(after_erase) < all_n, "a few left objects should be picked, not all")
        c = tone("tone", "whole")
        zero_outside(c, "left clumps")
        step("2_left_clumps_root_to_tip", picked_after_sweep=len(after_sweep), picked_after_eraser=len(after_erase), picked_after_choosing_room=len(after_margin),
             pick_info=info, preview_texels=c["preview_texels"], recoloured=c["preview_texels_recoloured"],
             root_quarter=[c["root_quarter_texels_recoloured"], c["root_quarter_texels"]], changed_outside_selection_px=c["changed_outside_selection_px"],
             layer_texels_changed_outside_selection=c["layer_texels_changed_outside_selection"], fruits=get("api/wallet")["fruits"],
             card=page.locator("[data-testid=recipe-edit-1]").inner_text())
        expect(c["preview_texels_recoloured"] == c["preview_texels"], "not every texel the outline showed took the colour")
        expect(c["root_quarter_texels"] > 300 and c["root_quarter_texels_recoloured"] == c["root_quarter_texels"], "the roots of the picked objects did not all take the colour")
        row = page.locator("[data-testid=recipe-edit-1]")
        expect(row.get_attribute("data-mode") == "trait" and row.get_attribute("data-attr") == "color", "the recipe card does not show the colour mix")
        want_fruit = fruits0["white_bellflower"] - (0 if paid_before else 1)
        expect(get("api/wallet")["fruits"]["white_bellflower"] == want_fruit, "the secondary fruit count is wrong after recolouring")
        imgs.append(shot("2_left_clumps.png"))
        # while it walks
        page.click("[data-testid=clip-walk]"); page.wait_for_timeout(300)
        t_a = lab("t"); page.wait_for_timeout(300)
        drift = lab("materialDrift(16)")
        step("2_walk", time_advanced=lab("t") != t_a, back_material_drawn_vs_rig_px=round(drift, 3))
        expect(lab("t") != t_a and drift < 0.5, "walking: the recoloured back does not stay on the rig")
        # the saved link
        want = lab("backHash()")
        ctx = browser.new_context(viewport={"width": 1400, "height": 1100}); p2 = ctx.new_page(); log = []
        p2.on("request", lambda q: log.append(q.method))
        p2.goto(URL + "lab?creature=" + cid); p2.wait_for_function("window.__lab && window.__lab.ready && window.__lab.save.state !== 'none'", timeout=30_000)
        step("2_saved_link", same_back=p2.evaluate("__lab.backHash()") == want, save_text=p2.evaluate("__lab.save.text"),
             card=p2.locator("[data-testid=recipe-edit-1]").inner_text(), non_get=[m for m in log if m != "GET"])
        expect(p2.evaluate("__lab.backHash()") == want and not [m for m in log if m != "GET"], "the saved link does not open with the same recoloured back")
        ctx.close()
        pose()
        step("2_undo", back_identical_to_first_grass=undo())

        # ---------------- 3. every other clump
        pose()
        sweep(lambda: [p for p in sorted(lab("objectPoints()"), key=lambda p: p["x"]) if p["row"] == "ridge"])
        sweep(lambda: [p for p in sorted(lab("objectPoints()"), key=lambda p: p["x"]) if p["row"] != "ridge"])
        page.click("[data-testid=alternate]")
        alt = lab("picked")
        page.locator("[data-testid=stage]").screenshot(path=str(OUT / "preview_3_every_other.png"))
        c = tone("tone", "whole")
        zero_outside(c, "every other")
        step("3_every_other", objects_on_back=all_n, picked=alt, preview_texels=c["preview_texels"], recoloured=c["preview_texels_recoloured"],
             root_quarter=[c["root_quarter_texels_recoloured"], c["root_quarter_texels"]], changed_outside_selection_px=c["changed_outside_selection_px"])
        expect(alt == (all_n + 1) // 2, "every other object should stay picked")
        expect(c["preview_texels_recoloured"] == c["preview_texels"] and c["root_quarter_texels_recoloured"] == c["root_quarter_texels"], "every other: not all picked texels took the colour")
        imgs.append(shot("3_every_other.png"))
        step("3_undo", back_identical_to_first_grass=undo())

        # ---------------- 3b. paint only where the brush went, soft edge (no panel)
        pose()
        page.click("[data-testid=mode-paint]")
        def band(a, b, dy):
            top = lab("backBox()"); span = top[-1][2] - top[0][2]
            return [{"x": p[0], "y": p[1] + dy} for p in top if top[0][2] + span * a < p[2] < top[0][2] + span * b]
        sweep(lambda: band(0.45, 0.75, -22))
        page.click("[data-testid=margin-0]")
        c = tone("mix", "edge", 40)
        zero_outside(c, "paint only")
        step("3b_paint_only_soft_edge", preview_texels=c["preview_texels"], recoloured=c["preview_texels_recoloured"],
             changed_outside_selection_px=c["changed_outside_selection_px"], card=page.locator("[data-testid=recipe-edit-1]").inner_text())
        expect(c["preview_texels_recoloured"] > 500, "paint only: nothing was recoloured")
        shot("3b_paint_only_soft_edge.png")
        step("3b_undo", back_identical_to_first_grass=undo())

    # ---------------- 4. flowers among the grass
    pose()
    n = get("api/stats")["image_api_calls"]
    if STORED:
        page.evaluate(f"__lab.inpaintOptions = {{ replay_of: {STORED}, use_stored_return: true }}")
        page.evaluate(f"__lab.replayMix({json.dumps(MIX)})")
    else:
        sweep(lambda: band(0.30, 0.58, 8))
        page.click("[data-testid=margin-90]")
        page.click("[data-testid=mix-look]")
    wait_applied(1)
    page.evaluate("__lab.inpaintOptions = null")
    c = lab("check")
    zero_outside(c, "look mix")
    kept = c["inside_old_texels_unchanged"] / max(1, c["inside_old_texels"])
    step("4_look_mix", stored_answer=STORED, image_api_calls=get("api/stats")["image_api_calls"] - n, model=c["model"], tuck=c["tuck"],
         changed_outside_selection_px=c["changed_outside_selection_px"], share_of_grass_untouched=round(kept, 3), shapes=c["shapes"],
         card=page.locator("[data-testid=recipe-edit-1]").inner_text())
    expect(c["tuck"] and c["tuck"]["added_texels_hidden_by_front_pieces"] > 0, "nothing added is hidden by a front object")
    expect(kept > 0.5, "most of the first grass in the selection should stay untouched")
    imgs.append(shot("4_look.png"))
    if "--only-look" in args:
        undo(); browser.close(); finish()
    page.click("[data-testid=clip-walk]"); page.wait_for_timeout(300)
    drift = lab("materialDrift(16)")
    expect(drift < 0.5, "walking: the mixed back does not stay on the rig")
    pose()
    step("4_undo", back_identical_to_first_grass=undo(), walk_drift_px=round(drift, 3))

    # ---------------- side by side
    pose()
    top = lab("backBox()")
    r = page.locator("[data-testid=stage]").bounding_box()
    xs, ys = [p[0] - r["x"] for p in top], [p[1] - r["y"] for p in top]
    span = max(xs) - min(xs)
    box = tuple(int(v) for v in (min(xs) + span * 0.22, min(ys) - 120, min(xs) + span * 0.95, max(ys) + 40))
    try:
        font = ImageFont.truetype("malgun.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    labels = ["0. 처음 초록 잔디", "1. 잎 끝만 옅어지게", "2. 왼쪽 몇 포기, 밑동까지", "3. 하나 걸러", "4. 모습 섞기: 풀 사이 흰 꽃"]
    for name, ims in (("four_up.png", imgs), ("four_up_closeup.png", [i.crop(box).resize(((box[2] - box[0]) * 2, (box[3] - box[1]) * 2), Image.LANCZOS) for i in imgs])):
        w, h = ims[0].size
        if name == "four_up.png":
            ims = [i.resize((w // 2, h // 2), Image.LANCZOS) for i in ims]; w, h = ims[0].size
        sheet = Image.new("RGB", (w * len(ims) + 10 * (len(ims) + 1), h + 50), (251, 246, 234)); d = ImageDraw.Draw(sheet)
        for i, im in enumerate(ims):
            sheet.paste(im, (10 + i * (w + 10), 40)); d.text((14 + i * (w + 10), 8), labels[i], fill=(60, 50, 40), font=font)
        sheet.save(OUT / name)
    step("fruits", start=fruits0, end=get("api/wallet")["fruits"], image_api_calls_total=get("api/stats")["image_api_calls"] - calls0)
    res["page_errors"] = errors
    expect(not errors, "page errors: " + "; ".join(errors))
    browser.close()

finish()
