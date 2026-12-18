"""Save and open again, in a real browser with real pointer input. Exits 1 when anything differs.

  python tools/e2e_restore.py [--inpaint] [--tamper stroke|all] [--url http://127.0.0.1:8765/]

Flow: alchemize from stored ingredient pictures -> paint the left of the back -> change to wildflower ->
wait for the save -> refresh -> open the link in a fresh browser -> walk -> a save that fails -> retry.
The appearance is compared as hashes of the back layers and of whole frames in fixed poses.
--inpaint makes the edit with the detail model (one paid call) instead of ready-made pieces.
--stored-inpaint <creature> <call> <walk_t> opens an existing creature and applies the stored return of an
earlier detail-model call again (no paid call), so a model-painted patch goes through save and restore.
--tamper damages the saved files before reopening: `stroke` must be recovered from the saved finished
layers; `all` cannot be recovered, so the run must fail (this shows the comparison has teeth).
Results and screenshots go to out/e2e/restore[_inpaint][_tamper_<what>]/."""
import json
import os
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
URL = args[args.index("--url") + 1] if "--url" in args else os.environ.get("ALCHEMY_URL", "http://127.0.0.1:8765/")
INPAINT = "--inpaint" in args
STORED = args[args.index("--stored-inpaint") + 1:args.index("--stored-inpaint") + 4] if "--stored-inpaint" in args else None
TAMPER = args[args.index("--tamper") + 1] if "--tamper" in args else None
OUT = ROOT / "out" / "e2e" / ("restore" + ("_inpaint" if INPAINT else "") + ("_stored_inpaint" if STORED else "") + (f"_tamper_{TAMPER}" if TAMPER else ""))
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
res = {"url": URL, "inpaint": INPAINT, "tamper": TAMPER, "steps": [], "failures": []}
POSES = [("walk", 0.0), ("walk", 0.3), ("walk", 0.7), ("idle", 0.5)]


def step(name, **data):
    res["steps"].append({"step": name, **data})
    print(name, json.dumps(data, ensure_ascii=False))


def expect(ok, what):
    if not ok:
        res["failures"].append(what)
        print("FAIL:", what)


def api_calls():
    return json.loads(urllib.request.urlopen(URL + "api/stats").read())["image_api_calls"]


def look(page):
    """What the creature looks like: back layers, whole frames in fixed poses, and its recipe."""
    return page.evaluate("""poses => ({ back: __lab.backHash(), frames: poses.map(p => __lab.frameHash(p[0], p[1])),
        recipe: Object.fromEntries(Object.entries(__lab.recipe).map(([k, v]) => [k, v.material])), edits: __lab.edits,
        card: [...document.querySelectorAll('#recipe li')].map(li => li.querySelector('b').textContent + '|' + (li.dataset.material || '')) })""", POSES)


def watch(page, log):
    page.on("request", lambda r: log.append((r.method, r.url.replace(URL, "/"))))


def opened(page, log, name, want):
    page.wait_for_function("window.__lab.ready", timeout=30_000)
    got, save = look(page), page.evaluate("__lab.save")
    posts = [u for m, u in log if m != "GET"]
    outside = [u for m, u in log if not u.startswith("/") and not u.startswith("data:")]
    t_a = page.evaluate("__lab.t"); page.wait_for_timeout(300); t_b = page.evaluate("__lab.t")
    lifts = page.evaluate("__lab.hoofLifts(48)")
    step(name, same_back_layers=got["back"] == want["back"], same_frames=[a == b for a, b in zip(got["frames"], want["frames"])],
         recipe=got["recipe"], edits=got["edits"], save_state=save["state"], save_text=save["text"], restored_from="finished layers" if save["baked"] else "edit history",
         requests=len(log), non_get_requests=posts, requests_outside_workshop=outside, walking=t_a != t_b,
         max_hoof_lift_px=round(max(max(v) for v in lifts.values()), 1), status=page.inner_text("#status"))
    expect(got["back"] == want["back"], f"{name}: back layers differ from what was saved")
    expect(got["frames"] == want["frames"], f"{name}: the drawn creature differs from what was saved")
    expect(got["recipe"] == want["recipe"] and got["card"] == want["card"], f"{name}: recipe differs")
    expect(got["edits"] == want["edits"] or save["baked"], f"{name}: edit history differs")
    expect(not posts and not outside, f"{name}: opening sent requests that could draw or change something")
    expect(t_a != t_b and page.evaluate("__lab.clip") == "walk", f"{name}: not walking")
    return got, save


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 1000})
    page.goto(URL + "lab")
    page.request.post(URL + "api/wallet", data={"reset": True})        # demo fruits back to the starting stock
    page.reload()
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    calls_start = api_calls()

    if STORED:
        page.goto(URL + "lab?creature=" + STORED[0])
        page.wait_for_function("window.__lab.ready", timeout=60_000)
        cid, first = lab("id"), look(page)
        n = first["edits"]
        page.evaluate(f"__lab.setPose('walk', {float(STORED[2])}); __lab.inpaintOptions = {{replay_of: {int(STORED[1])}, use_stored_return: true}}; __lab.replay()")
        page.wait_for_function(f"window.__lab.edits === {n + 1} && !window.__lab.save.saving && ['saved', 'error'].includes(window.__lab.save.state)", timeout=120_000)
        expect(lab("save")["state"] == "saved", "the edit was not saved: " + lab("save")["text"])
    else:
        # 1. make a creature (stored ingredient pictures: no image API)
        page.select_option("[data-testid=species]", "stella")
        page.click("[data-testid=material-horn-dry_twig]")
        page.click("[data-testid=material-back-grass_seed]")
        page.check("[data-testid=reuse]")
        page.click("[data-testid=alchemize]")
        page.wait_for_function("window.__lab.ready", timeout=60_000)
        cid, first = lab("id"), look(page)
        step("alchemize", creature=cid, url_has_creature=f"creature={cid}" in page.url, save_text=lab("save")["text"])
        expect(f"creature={cid}" in page.url, "the address does not point at the new creature")

        # 2. left of the back -> wildflower
        page.click("[data-testid=tool-brush]")
        top = lab("backBox()")
        span = top[-1][2] - top[0][2]
        left = [p for p in top if top[0][2] + span * 0.30 < p[2] < top[0][2] + span * 0.55]
        page.mouse.move(left[0][0], left[0][1] + 10); page.mouse.down()
        for x, y, _ in left:
            page.mouse.move(x, y + 10, steps=3)
        page.mouse.up()
        page.click("[data-testid=margin-90]")
        page.click("[data-testid=inpaint-wildflower_seed]" if INPAINT else "[data-testid=apply-wildflower_seed]")
        page.wait_for_function("window.__lab.edits === 1 && !window.__lab.save.saving && ['saved', 'error'].includes(window.__lab.save.state)", timeout=600_000)
        if lab("save")["state"] != "saved":
            expect(False, "the edit was not saved: " + lab("save")["text"])
            (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            sys.exit(1)
    page.click("[data-testid=clip-walk]")
    want = look(page)
    check = lab("check")
    step("edit_saved", method=check["method"], changed_outside_selection_px=check["changed_outside_selection_px"],
         save=lab("save"), link=page.get_attribute("[data-testid=creature-link]", "href"), image_api_calls=api_calls() - calls_start)
    expect(want["back"] != first["back"], "the edit changed nothing")
    expect(check["changed_outside_selection_px"] == 0, "the edit changed pixels outside the selection")
    page.screenshot(path=str(OUT / "1_edited_and_saved.png"))
    link, calls_saved = page.get_attribute("[data-testid=creature-link]", "href"), api_calls()

    if TAMPER:
        from PIL import Image
        saved = json.loads((ROOT / "data" / "creatures" / cid / "creature.json").read_text(encoding="utf-8"))["saved"]
        d = ROOT / "data" / "creatures" / cid / saved["dir"]
        for name in ["op1_stroke.png"] + (["material.png"] if TAMPER == "all" else []):
            im = Image.open(d / name).convert("RGBA")
            im.paste((0, 0, 0, 0), (0, 0, im.width // 2, im.height))
            im.save(d / name)
        step("tamper", files=TAMPER)

    # 3. refresh
    log = []; watch(page, log)
    page.reload()
    got, save = opened(page, log, "after_refresh", want)
    page.screenshot(path=str(OUT / "2_after_refresh.png"))
    if TAMPER == "stroke":
        expect(save["baked"] and save["state"] == "error", "damaged history was not reported")

    # 4. the link, in a browser that has never seen this creature
    ctx = browser.new_context(viewport={"width": 1400, "height": 1000})
    p2 = ctx.new_page(); log2 = []; watch(p2, log2)
    p2.goto(link)
    opened(p2, log2, "link_in_fresh_browser", want)
    listed = p2.locator(f"[data-testid=mine-{cid}]")
    step("listed", in_open_again_list=listed.count() == 1, text=listed.inner_text() if listed.count() else None)
    expect(listed.count() == 1, "the creature is not in the open-again list")
    p2.screenshot(path=str(OUT / "3_link_in_fresh_browser.png"))
    for i in range(3):
        p2.wait_for_timeout(140)
        p2.locator("[data-testid=stage]").screenshot(path=str(OUT / f"3_walk_{i}.png"))
    ctx.close()
    step("no_image_api_on_restore", calls_during_restore=api_calls() - calls_saved)
    expect(api_calls() == calls_saved, "opening again called the image API")

    if not TAMPER and not STORED:
        # 5. a save that fails: the user is told why, the last good save stays
        page.route("**/save", lambda r: r.fulfill(status=507, content_type="application/json",
                   body=json.dumps({"error": "서버가 파일을 쓰지 못했습니다 (No space left on device). 디스크 공간과 data 폴더의 쓰기 권한을 확인해 주세요."})))
        page.click("[data-testid=undo]")
        page.wait_for_function("window.__lab.save.state === 'error'")
        failed = lab("save")
        step("save_fails", state=failed["state"], shown_to_user=page.inner_text("[data-testid=save-state]"),
             retry_button=page.is_visible("[data-testid=save-retry]"), back_is_undone=lab("backHash()") == first["back"])
        expect("No space left" in page.inner_text("[data-testid=save-state]") and page.is_visible("[data-testid=save-retry]"), "the reason of the failed save is not shown")
        page.screenshot(path=str(OUT / "4_save_failed.png"))
        ctx = browser.new_context(); p3 = ctx.new_page(); log3 = []; watch(p3, log3)
        p3.goto(link)
        opened(p3, log3, "reopen_after_failed_save_shows_last_good_save", want)
        ctx.close()
        page.unroute("**/save")
        page.route("**/save", lambda r: r.abort())          # server gone
        page.click("[data-testid=save-retry]")
        page.wait_for_function("window.__lab.save.state === 'error' && !window.__lab.save.saving")
        step("server_unreachable", shown_to_user=page.inner_text("[data-testid=save-state]"))
        expect("연결하지 못했습니다" in page.inner_text("[data-testid=save-state]"), "an unreachable server is not explained")
        page.unroute("**/save")
        page.click("[data-testid=save-retry]")
        page.wait_for_function("window.__lab.save.state === 'saved' && !window.__lab.save.saving")
        log4 = []; watch(page, log4)
        page.reload()
        opened(page, log4, "after_retry_and_refresh_undo_is_kept", first)

        # 6. two windows: the older one must not overwrite the newer save
        ctx = browser.new_context(); p4 = ctx.new_page(); p4.goto(link); p4.wait_for_function("window.__lab.ready")
        for pg in (page, p4):
            pg.click("[data-testid=tool-brush]")
            pg.mouse.move(left[0][0], left[0][1] + 10); pg.mouse.down()
            for x, y, _ in left:
                pg.mouse.move(x, y + 10, steps=3)
            pg.mouse.up()
            pg.click("[data-testid=apply-none]")
            pg.wait_for_function("window.__lab.edits === 1 && !window.__lab.save.saving && window.__lab.save.state !== 'saving'")
        step("two_windows", first_window=lab("save")["state"], second_window=p4.evaluate("__lab.save.state"),
             second_window_told=p4.inner_text("[data-testid=save-state]"))
        expect(lab("save")["state"] == "saved" and p4.evaluate("__lab.save.state") == "error" and "다른 창" in p4.inner_text("[data-testid=save-state]"),
               "a stale window overwrote a newer save or was not told")
        ctx.close()
    browser.close()

res["passed"] = not res["failures"]
(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("PASSED" if res["passed"] else f"FAILED ({len(res['failures'])}): " + "; ".join(res["failures"]))
sys.exit(0 if res["passed"] else 1)
