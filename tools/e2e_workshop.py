"""Drive the workshop in a real browser with real pointer input and write what was observed.

  python tools/e2e_workshop.py [--reuse] [--species stella] [--url http://127.0.0.1:8765/]

Flow: pick ingredients -> alchemize -> paint part of the back -> trim with the eraser ->
change to wildflower -> walk -> undo. Results and screenshots go to out/e2e/<species>/."""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
URL = args[args.index("--url") + 1] if "--url" in args else "http://127.0.0.1:8765/"
SPECIES = args[args.index("--species") + 1] if "--species" in args else "stella"
INPAINT = "--inpaint" in args
EXPAND = "--expand" in args
INSET = int(args[args.index("--inset") + 1]) if "--inset" in args else None
OUT = ROOT / "out" / "e2e" / (SPECIES + ("_reuse" if "--reuse" in args else "") + ("_inpaint" if INPAINT else "") + ("_expand" if EXPAND else "") + (f"_inset{INSET}" if INSET is not None else ""))
OUT.mkdir(parents=True, exist_ok=True)
res = {"url": URL, "species": SPECIES, "reuse": "--reuse" in args, "steps": []}


def step(name, **data):
    res["steps"].append({"step": name, **data})
    print(name, json.dumps(data, ensure_ascii=False))


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(URL + "lab")
    page.request.post(URL + "api/wallet", data={"reset": True})        # demo fruits back to the starting stock
    page.reload()
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")

    # 1. ingredients
    page.select_option("[data-testid=species]", SPECIES)
    page.click("[data-testid=material-horn-dry_twig]")
    page.click("[data-testid=material-back-grass_seed]")
    if res["reuse"]:
        page.check("[data-testid=reuse]")
    step("pick", horn="dry_twig", back="grass_seed")

    # 2. alchemize
    t0 = time.time()
    page.click("[data-testid=alchemize]")
    page.wait_for_function("window.__lab.ready", timeout=600_000)
    recipe = lab("recipe")
    step("alchemize", seconds=round(time.time() - t0, 1), creature=lab("id"),
         recipe={k: {x: v[x] for x in ("material", "generated", "model", "seconds")} for k, v in recipe.items()},
         prompt_mentions={k: {"ingredient_palette": "#" in v["prompt"], "slot_words": ("antler" if k == "horn" else "back") in v["prompt"]}
                          for k, v in recipe.items() if v.get("prompt")},
         timing=lab("timing"), status=page.inner_text("#status"))
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / "1_alchemized.png"))
    lifts = lab("hoofLifts(96)")
    step("walk_hooves", feet={b: {"max_lift_px": round(max(v), 1), "lowest_px": round(min(v), 2),
                                  "frames_off_ground": sum(1 for x in v if x > 3), "frames": len(v)} for b, v in lifts.items()})
    t_a = lab("t"); page.wait_for_timeout(300); t_b = lab("t")
    step("playing", clip=lab("clip"), time_advanced=t_a != t_b)

    # 3. select part of the back with the brush (real pointer), then trim with the eraser
    hash_before = lab("backHash()")
    page.click("[data-testid=tool-brush]")
    top = lab("backBox()")                      # torso top edge in page coordinates, head side first
    left = [p for p in top if p[2] < top[0][2] + (top[-1][2] - top[0][2]) * 0.55 and p[2] > top[0][2] + (top[-1][2] - top[0][2]) * 0.30]
    page.mouse.move(left[0][0], left[0][1] + 10)
    page.mouse.down()
    for x, y, _ in left:
        page.mouse.move(x, y + 10, steps=3)
    page.mouse.up()
    page.screenshot(path=str(OUT / "2_brushed.png"))
    page.click("[data-testid=tool-eraser]")
    cut = left[: max(2, len(left) // 4)]
    page.mouse.move(cut[0][0], cut[0][1] - 30)
    page.mouse.down()
    for x, y, _ in cut:
        page.mouse.move(x, y + 12, steps=3)
    page.mouse.up()
    page.click("[data-testid=margin-90]")
    page.screenshot(path=str(OUT / "3_trimmed_with_room.png"))
    step("select", brushed_points=len(left), erased_points=len(cut), margin_px=90)
    if INSET is not None:
        page.evaluate(f"window.__lab.inset = {INSET}")
    if EXPAND:
        before_cut = lab("cutClumps()")
        page.click("[data-testid=expand]")
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "3b_expanded_to_clumps.png"))
        step("expand", clumps_cut_before=[c["share"] for c in before_cut], clumps_cut_after=[c["share"] for c in lab("cutClumps()")])

    # 4. change the selection to wildflower
    t0 = time.time()
    page.click("[data-testid=inpaint-wildflower_seed]" if INPAINT else "[data-testid=apply-wildflower_seed]")
    page.wait_for_function("window.__lab.edits === 1", timeout=600_000)
    page.wait_for_timeout(300)
    check = lab("check")
    if INPAINT:
        import base64
        page.locator("[data-testid=compare]").screenshot(path=str(OUT / "4c_four_panels.png"))
        urls = page.evaluate("[...document.querySelectorAll('#compare canvas')].map(c => c.toDataURL('image/png'))")
        for name, u in zip(("original", "selection", "model_returned", "final"), urls):
            (OUT / f"panel_{name}.png").write_bytes(base64.b64decode(u.split(",", 1)[1]))
    step("wildflower", seconds=round(time.time() - t0, 1), check=check, message=page.inner_text("[data-testid=check]"))
    page.screenshot(path=str(OUT / "4_wildflower_same_pose.png"))
    box = page.locator("[data-testid=before]").bounding_box()
    page.mouse.move(box["x"] + 5, box["y"] + 5); page.mouse.down()
    page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / "4b_before_same_pose.png"))
    page.mouse.up()

    # 5. walk
    page.click("[data-testid=clip-walk]")
    page.wait_for_timeout(250)
    t_a = lab("t")
    for i in range(4):
        page.wait_for_timeout(130)
        page.locator("[data-testid=stage]").screenshot(path=str(OUT / f"5_walk_{i}.png"))
    step("walk_after_edit", clip=lab("clip"), playing=lab("playing"), time_advanced=lab("t") != t_a,
         planted_root_vs_torso_drift_px=lab("anchorDrift(48)"),
         back_material_drawn_vs_rig_px=lab("materialDrift(16)"), edits_in_recipe=page.locator("[data-testid=recipe-edit-1]").count())

    # 6. undo
    page.click("[data-testid=undo]")
    page.wait_for_function("window.__lab.edits === 0")
    step("undo", edits=lab("edits"), back_layers_identical_to_before_edit=lab("backHash()") == hash_before,
         edits_in_recipe=page.locator("[data-testid=recipe-edit-1]").count())
    page.screenshot(path=str(OUT / "6_undone.png"))
    res["page_errors"] = errors
    browser.close()

(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("errors", errors)
