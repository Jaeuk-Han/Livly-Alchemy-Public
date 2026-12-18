"""Main fruit + secondary fruit, in a real browser with real pointer input. Exits 1 when a check fails.

  python tools/e2e_mix.py [--reuse] [--only-other-part] [--url http://127.0.0.1:8765/]

Part 1 (three paid calls unless --reuse covers the first): stella, back = 고양이풀 (first alchemy, fast model)
  -> paint the left of the back -> same original, same selection, same 흰 도라지꽃, two ways (detail model):
     성질 섞기/색 (blades turn white) -> undo -> select the same area again -> 모습 섞기 (white flowers among the grass)
  -> walk -> open the saved link in a fresh browser -> undo back to the first grass.
Part 2 (no paid call; needs stored pictures): a stella with twig antlers only -> change another part (the back) on
  the same creature.
Fruits are checked at every step. Results, screenshots and the three-up picture go to out/e2e/mix/."""
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
URL = args[args.index("--url") + 1] if "--url" in args else "http://127.0.0.1:8765/"
REUSE = "--reuse" in args
ONLY2 = "--only-other-part" in args
OUT = ROOT / "out" / "e2e" / "mix"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
res = {"url": URL, "reuse": REUSE, "steps": [], "failures": []}
POSE = ("walk", 0.2)
POSES = [("walk", 0.0), ("walk", 0.3), ("walk", 0.7), ("idle", 0.5)]


def step(name, **data):
    res["steps"].append({"step": name, **data})
    print(name, json.dumps(data, ensure_ascii=False)[:1500])


def expect(ok, what):
    if not ok:
        res["failures"].append(what)
        print("FAIL:", what)


def get(path):
    return json.loads(urllib.request.urlopen(URL + path).read())


def fruits():
    return get("api/wallet")["fruits"]


def finish():
    res["passed"] = not res["failures"]
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PASSED" if res["passed"] else f"FAILED ({len(res['failures'])}): " + "; ".join(res["failures"]))
    sys.exit(0 if res["passed"] else 1)


def look(page):
    return page.evaluate("""poses => ({ back: __lab.backHash(), frames: poses.map(p => __lab.frameHash(p[0], p[1])),
        recipe: Object.fromEntries(Object.entries(__lab.recipe).map(([k, v]) => [k, [v.material, v.secondary || null]])), edits: __lab.edits,
        card: [...document.querySelectorAll('#recipe li')].map(li => [li.querySelector('b').textContent, li.dataset.material || '',
               li.dataset.secondary || '', li.dataset.mode || '', li.dataset.attr || ''].join('|')) })""", POSES)


def shot(page, name):
    """The stage in one fixed pose, so pictures of different steps can be laid side by side."""
    page.evaluate(f"__lab.setPose('{POSE[0]}', {POSE[1]})")
    page.wait_for_timeout(150)
    page.locator("[data-testid=stage]").screenshot(path=str(OUT / name))
    return Image.open(OUT / name).convert("RGB")


def paint_left(page):
    page.evaluate(f"__lab.setPose('{POSE[0]}', {POSE[1]})")
    page.click("[data-testid=tool-brush]")
    top = page.evaluate("__lab.backBox()")
    span = top[-1][2] - top[0][2]
    left = [p for p in top if top[0][2] + span * 0.30 < p[2] < top[0][2] + span * 0.58]
    page.mouse.move(left[0][0], left[0][1] + 8); page.mouse.down()
    for x, y, _ in left:
        page.mouse.move(x, y + 8, steps=3)
    page.mouse.up()
    page.click("[data-testid=margin-90]")
    return left


def wait_saved(page, edits):
    page.wait_for_function("!document.body.classList.contains('busy')", timeout=600_000)
    if page.evaluate("__lab.edits") != edits:                       # the page refused the result and said why
        expect(False, f"edit not applied: {page.inner_text('#status')}")
        finish()
    page.wait_for_function(f"window.__lab.edits === {edits} && !window.__lab.save.saving && ['saved', 'error'].includes(window.__lab.save.state)"
                           " && !document.body.classList.contains('busy')", timeout=60_000)
    expect(page.evaluate("__lab.save.state") == "saved", "not saved: " + page.evaluate("__lab.save.text"))


def white_share(im, box):
    """Among the pixels that are grass-green or near white in the box: the share that is near white."""
    px = im.crop(box).load(); w, h = box[2] - box[0], box[3] - box[1]
    green = white = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if g > r + 25 and g > b + 25:
                green += 1
            elif min(r, g, b) > 195 and b >= r - 6 and not (abs(r - 251) < 6 and abs(g - 246) < 6 and abs(b - 234) < 8):
                white += 1
    return {"green_px": green, "white_px": white}


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 1100})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL + "lab")
    page.request.post(URL + "api/wallet", data={"reset": True})
    page.reload()
    page.wait_for_selector("[data-testid=material-back-cat_grass]")
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    start, calls0 = fruits(), get("api/stats")["image_api_calls"]

    if not ONLY2:
        # ---------------- 1. back = cat grass
        page.select_option("[data-testid=species]", "stella")
        page.click("[data-testid=material-back-cat_grass]")
        if REUSE:
            page.check("[data-testid=reuse]")
        cost_text = page.inner_text("[data-testid=cost]")
        page.click("[data-testid=alchemize]")
        page.wait_for_function("window.__lab.ready && !document.body.classList.contains('busy')", timeout=600_000)
        cid, recipe = lab("id"), lab("recipe")
        step("alchemize", creature=cid, cost_shown=cost_text, fruits=fruits(), model=recipe["back"]["model"], generated=recipe["back"]["generated"],
             spent=recipe["back"].get("spent"), timing=lab("timing"), status=page.inner_text("#status"),
             prompt_has_fruit=("comb" in (recipe["back"].get("prompt") or "")), image_api_calls=get("api/stats")["image_api_calls"] - calls0)
        expect(cost_text == f"고양이풀 보유 {start['cat_grass']} · 사용 2 · 남음 {start['cat_grass'] - 2}", "the count line before alchemy is wrong: " + cost_text)
        expect(fruits()["cat_grass"] == start["cat_grass"] - 2 and fruits()["white_bellflower"] == start["white_bellflower"], "first alchemy did not take exactly 2 of the main fruit")
        expect(REUSE or (recipe["back"]["generated"] and "flare" in recipe["back"]["model"]), "the first alchemy did not use the fast model")
        first = look(page)
        img1 = shot(page, "1_cat_grass.png")

        # ---------------- 2. same selection, colour borrowed
        left = paint_left(page)
        page.select_option("[data-testid=secondary]", "white_bellflower")
        mix_cost = page.inner_text("[data-testid=mix-cost]")
        selected = lab("selected")
        page.screenshot(path=str(OUT / "2_selected.png"))
        expect(mix_cost.startswith(f"흰 도라지꽃 보유 {start['white_bellflower']} · 사용 1 · 남음 {start['white_bellflower'] - 1}"), "the count line for the secondary fruit is wrong: " + mix_cost)
        n = get("api/stats")["image_api_calls"]
        page.click("[data-testid=mix-color]")
        wait_saved(page, 1)
        c = lab("check")
        step("trait_colour", selected_texels=selected, mix_cost_shown=mix_cost, method=c["method"], tone=c["tone"], changed_outside_selection_px=c["changed_outside_selection_px"],
             layer_texels_changed_outside_selection=c["layer_texels_changed_outside_selection"],
             unselected_grass=[c["unselected_material_texels_before"], c["unselected_material_texels_after"]], recoloured=c["preview_texels_recoloured"],
             fruits=fruits(), image_api_calls=get("api/stats")["image_api_calls"] - n,
             card=page.locator("[data-testid=recipe-edit-1]").inner_text())
        expect(c["mix"] == {"secondary": "white_bellflower", "mode": "trait", "attr": "color"}, "the applied edit does not carry the chosen mix")
        expect(c["method"] == "recolor" and get("api/stats")["image_api_calls"] == n, "the colour mix should be done in the page, without the image API")
        expect(c["changed_outside_selection_px"] == 0 and c["layer_texels_changed_outside_selection"] == 0, "colour mix changed pixels outside the selection")
        expect(c["unselected_material_texels_before"] == c["unselected_material_texels_after"], "unselected grass changed")
        expect(fruits()["white_bellflower"] == start["white_bellflower"] - 1 and fruits()["cat_grass"] == start["cat_grass"] - 2, "the secondary fruit was not taken exactly once")
        row = page.locator("[data-testid=recipe-edit-1]")
        expect(row.get_attribute("data-mode") == "trait" and row.get_attribute("data-attr") == "color" and row.get_attribute("data-secondary") == "white_bellflower",
               "the recipe card does not show the mix")
        img2 = shot(page, "3_trait_colour.png")

        # ---------------- 3. undo -> the first grass
        page.click("[data-testid=undo]")
        wait_saved(page, 0)
        expect(lab("backHash()") == first["back"], "undo after the colour mix did not bring back the first grass")
        step("undo_colour", back_identical_to_first_grass=lab("backHash()") == first["back"], fruits=fruits())
        expect(fruits()["white_bellflower"] == start["white_bellflower"] - 1, "undo changed the fruit count")

        # ---------------- 4. the same selection, look mixed in
        page.evaluate(f"__lab.setPose('{POSE[0]}', {POSE[1]})")      # same pose as before: the same original goes to the model
        page.click("[data-testid=reselect]")
        again, mix_cost2 = lab("selected"), page.inner_text("[data-testid=mix-cost]")
        expect(again == selected, "the selection chosen again is not the same")
        expect("사용 0" in mix_cost2, "drawing again with the same two fruits is not shown as free: " + mix_cost2)
        n = get("api/stats")["image_api_calls"]
        page.click("[data-testid=mix-look]")
        wait_saved(page, 1)
        c = lab("check")
        kept = c["inside_old_texels_unchanged"] / max(1, c["inside_old_texels"])
        step("look", selected_texels=again, mix_cost_shown=mix_cost2, model=c["model"], prompt_first_lines=c["prompt"].split("KEEP")[0],
             changed_outside_selection_px=c["changed_outside_selection_px"], layer_texels_changed_outside_selection=c["layer_texels_changed_outside_selection"],
             unselected_grass=[c["unselected_material_texels_before"], c["unselected_material_texels_after"]],
             grass_inside_selection=c["inside_old_texels"], grass_inside_untouched=c["inside_old_texels_unchanged"], share_untouched=round(kept, 3),
             new_pixels=c["new_pixels_from_model"], shapes=c["shapes"], api_seconds=c["api_seconds"], fruits=fruits(),
             image_api_calls=get("api/stats")["image_api_calls"] - n, card=page.locator("[data-testid=recipe-edit-1]").inner_text())
        expect(c["mix"] == {"secondary": "white_bellflower", "mode": "look", "attr": None} and c["overlay"], "the applied edit is not a look mix")
        expect("exactly as it is" in c["prompt"] and "Add among it" in c["prompt"] and "balloon flower" in c["prompt"], "the request does not say: keep the grass, add the flowers")
        expect(c["changed_outside_selection_px"] == 0 and c["layer_texels_changed_outside_selection"] == 0, "look mix changed pixels outside the selection")
        expect(0.25 < kept < 0.995, f"the first grass inside the selection should mostly stay, with flowers covering part of it (untouched share {kept:.3f})")
        expect(c["new_pixels_from_model"] > 1500, "hardly any flower was added")
        expect(fruits()["white_bellflower"] == start["white_bellflower"] - 1, "drawing again with the same two fruits took a fruit")
        row = page.locator("[data-testid=recipe-edit-1]")
        expect(row.get_attribute("data-mode") == "look" and row.get_attribute("data-secondary") == "white_bellflower", "the recipe card does not show the look mix")
        img3 = shot(page, "4_look.png")
        page.locator("[data-testid=compare]").screenshot(path=str(OUT / "4b_look_four_panels.png"))

        # ---------------- three side by side: whole stage and a close-up of the back
        k = img1.width / 1536
        r = page.locator("[data-testid=stage]").bounding_box()
        xs, ys = [p[0] - r["x"] for p in left], [p[1] - r["y"] for p in left]
        box = tuple(int(v) for v in (max(0, min(xs) - 70), max(0, min(ys) - 150), min(img1.width, max(xs) + 120), min(img1.height, max(ys) + 70)))
        try:
            font = ImageFont.truetype("malgun.ttf", 22)
        except OSError:
            font = ImageFont.load_default()
        labels = ["1. 처음 만든 초록 잔디", "2. 성질 섞기 · 색", "3. 모습 섞기"]
        for name, ims in (("three_up.png", [img1, img2, img3]), ("three_up_closeup.png", [i.crop(box).resize(((box[2] - box[0]) * 2, (box[3] - box[1]) * 2), Image.LANCZOS) for i in (img1, img2, img3)])):
            w, h = ims[0].size
            sheet = Image.new("RGB", (w * 3 + 40, h + 50), (251, 246, 234)); d = ImageDraw.Draw(sheet)
            for i, im in enumerate(ims):
                sheet.paste(im, (10 + i * (w + 10), 40)); d.text((14 + i * (w + 10), 8), labels[i], fill=(60, 50, 40), font=font)
            sheet.save(OUT / name)
        stats = [white_share(i, box) for i in (img1, img2, img3)]
        step("three_up", files=["three_up.png", "three_up_closeup.png"], closeup_box=box, green_and_white_px=stats)
        # paint mode recolours only where the brush went (not the room above it), so only the brushed band turns white
        expect(stats[1]["white_px"] > stats[0]["white_px"] + 150 and stats[1]["green_px"] < stats[0]["green_px"], "colour mix: the brushed band did not turn white")
        expect(stats[2]["white_px"] > stats[0]["white_px"] + 400 and stats[2]["green_px"] > stats[0]["green_px"] * 0.6, "look mix: flowers should appear while most of the green stays")

        # ---------------- 5. walk
        page.click("[data-testid=clip-walk]")
        page.wait_for_timeout(250)
        t_a = lab("t")
        for i in range(4):
            page.wait_for_timeout(130)
            page.locator("[data-testid=stage]").screenshot(path=str(OUT / f"5_walk_{i}.png"))
        drift, lifts = lab("materialDrift(16)"), lab("hoofLifts(48)")
        step("walk", playing=lab("playing"), time_advanced=lab("t") != t_a, back_material_drawn_vs_rig_px=round(drift, 3),
             max_hoof_lift_px=round(max(max(v) for v in lifts.values()), 1))
        expect(lab("t") != t_a and drift < 0.5, "walking: the mixed back does not stay on the rig")

        # ---------------- 6. the saved link in a fresh browser
        want, link, before_calls, before_fruits = look(page), page.get_attribute("[data-testid=creature-link]", "href"), get("api/stats")["image_api_calls"], fruits()
        ctx = browser.new_context(viewport={"width": 1400, "height": 1100}); p2 = ctx.new_page(); log = []
        p2.on("request", lambda q: log.append((q.method, q.url)))
        p2.goto(link); p2.wait_for_function("window.__lab.ready", timeout=30_000)
        got = look(p2)
        t_a = p2.evaluate("__lab.t"); p2.wait_for_timeout(300)
        step("saved_link", same_back_layers=got["back"] == want["back"], same_frames=[a == b for a, b in zip(got["frames"], want["frames"])],
             recipe=got["recipe"], card=got["card"], save_text=p2.evaluate("__lab.save.text"), non_get_requests=[u for m, u in log if m != "GET"],
             image_api_calls=get("api/stats")["image_api_calls"] - before_calls, fruits_unchanged=fruits() == before_fruits, walking=p2.evaluate("__lab.t") != t_a)
        expect(got["back"] == want["back"] and got["frames"] == want["frames"], "the saved link does not open with the same look")
        expect(got["recipe"] == want["recipe"] == {"back": ["cat_grass", "white_bellflower"]} and got["card"] == want["card"], "the saved link does not open with the same combination")
        expect(not [u for m, u in log if m != "GET"] and get("api/stats")["image_api_calls"] == before_calls and fruits() == before_fruits, "opening the link drew or charged something")
        p2.screenshot(path=str(OUT / "6_saved_link.png"))
        ctx.close()

        # ---------------- 7. undo -> the first grass again
        page.click("[data-testid=undo]")
        wait_saved(page, 0)
        step("undo_look", back_identical_to_first_grass=lab("backHash()") == first["back"], fruits=fruits())
        expect(lab("backHash()") == first["back"], "undo after the look mix did not bring back the first grass")
        shot(page, "7_undone.png")
        step("fruits_total", start=start, end=fruits(), image_api_calls=get("api/stats")["image_api_calls"] - calls0)
        expect(fruits()["cat_grass"] == start["cat_grass"] - 2 and fruits()["white_bellflower"] == start["white_bellflower"] - 1, "the totals are not: main 2, secondary 1")

    # ---------------- Part 2: twig antlers only -> change another part on the same creature
    if "--skip-other-part" in args:
        res["page_errors"] = errors
        expect(not errors, "page errors: " + "; ".join(errors))
        browser.close()
        finish()
    p3 = browser.new_page(viewport={"width": 1400, "height": 1100})
    p3.on("pageerror", lambda e: errors.append(str(e)))
    p3.goto(URL + "lab"); p3.wait_for_selector("[data-testid=material-horn-dry_twig]")
    f0, n0 = fruits(), get("api/stats")["image_api_calls"]
    p3.select_option("[data-testid=species]", "stella")
    p3.click("[data-testid=material-horn-dry_twig]")
    p3.check("[data-testid=reuse]")
    p3.click("[data-testid=alchemize]")
    p3.wait_for_function("window.__lab.ready && !document.body.classList.contains('busy')", timeout=60_000)
    cid2, horn_only = p3.evaluate("__lab.id"), p3.evaluate("__lab.recipe")
    p3.evaluate(f"__lab.setPose('{POSE[0]}', {POSE[1]})"); p3.wait_for_timeout(150)
    p3.locator("[data-testid=stage]").screenshot(path=str(OUT / "8_twig_antlers_only.png"))
    expect(set(horn_only) == {"horn"} and fruits()["dry_twig"] == f0["dry_twig"] - 2, "twig antlers only: wrong recipe or fruits")
    stored_cat = "cat_grass" in next(s for s in get("api/catalog")["species"] if s["id"] == "stella")["slots"]["back"]["stored"]
    if not stored_cat:
        p3.uncheck("[data-testid=reuse]")            # no stored picture yet: this step draws (one paid call)
    p3.click("[data-testid=material-back-cat_grass]")
    label, cost2 = p3.inner_text("[data-testid=alchemize]"), p3.inner_text("[data-testid=cost]")
    p3.click("[data-testid=alchemize]")
    p3.wait_for_function("window.__lab.recipe && window.__lab.recipe.back && !document.body.classList.contains('busy')", timeout=600_000)
    after = p3.evaluate("__lab.recipe")
    t_a = p3.evaluate("__lab.t"); p3.wait_for_timeout(300)
    p3.evaluate(f"__lab.setPose('{POSE[0]}', {POSE[1]})"); p3.wait_for_timeout(150)
    p3.locator("[data-testid=stage]").screenshot(path=str(OUT / "9_same_creature_back_added.png"))
    step("other_part_on_same_creature", creature=cid2, same_creature=p3.evaluate("__lab.id") == cid2, button=label, cost_shown=cost2,
         recipe={k: v["material"] for k, v in after.items()}, horn_untouched=after["horn"]["made_at"] == horn_only["horn"]["made_at"],
         fruits_used={k: f0[k] - v for k, v in fruits().items() if f0[k] != v}, image_api_calls=get("api/stats")["image_api_calls"] - n0,
         used_stored_picture=stored_cat, walking=p3.evaluate("__lab.t") != t_a, status=p3.inner_text("#status"))
    expect(p3.evaluate("__lab.id") == cid2 and label == "이 개체에 연금하기", "the back was not changed on the same creature")
    expect({k: v["material"] for k, v in after.items()} == {"horn": "dry_twig", "back": "cat_grass"} and after["horn"]["made_at"] == horn_only["horn"]["made_at"],
           "the antlers were touched or the back was not filled")
    expect({k: f0[k] - v for k, v in fruits().items() if f0[k] != v} == {"dry_twig": 2, "cat_grass": 2}, "changing one more part should take that part's main fruit only")
    expect(cost2 == f"고양이풀 보유 {f0['cat_grass']} · 사용 2 · 남음 {f0['cat_grass'] - 2}", "the count line for the added part is wrong: " + cost2)
    p3.reload(); p3.wait_for_function("window.__lab.ready", timeout=30_000)
    expect({k: v["material"] for k, v in p3.evaluate("__lab.recipe").items()} == {"horn": "dry_twig", "back": "cat_grass"}, "after a refresh the creature lost a part")
    expect(fruits()["cat_grass"] == f0["cat_grass"] - 2, "a refresh changed the fruit count")
    res["page_errors"] = errors
    expect(not errors, "page errors: " + "; ".join(errors))
    browser.close()

finish()
