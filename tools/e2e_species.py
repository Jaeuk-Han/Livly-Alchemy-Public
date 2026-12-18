"""Another body shape in the same workshop: a new Livly is brought to the island, two fruits go into its back's slots from
the tray, and what was placed must ride the body while it idles and crawls. Game view, real pointer. Exits 1 on failure.

  python tools/e2e_species.py [--species pigmy_mound] [--main wildflower_seed] [--second seashell]
Paid: main fruit pieces, secondary fruit pieces, one layout call. Out: out/e2e/species/."""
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
URL, OUT = os.environ.get("ALCHEMY_URL", "http://127.0.0.1:8765/"), ROOT / "out" / "e2e" / "species"
SPECIES, MAIN, SECOND = opt("--species", "pigmy_mound"), opt("--main", "wildflower_seed"), opt("--second", "seashell")
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
res = {"species": SPECIES, "main": MAIN, "second": SECOND, "failures": []}


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        res["failures"].append(what)


call("api/wallet", {"reset": True, "island": True})
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 430, "height": 932})
    page.add_init_script("localStorage.setItem('livlyDev', '1')")      # the log drawer (the lab) is hidden from players
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    idle = lambda: page.wait_for_function("!document.body.classList.contains('busy') && !window.__lab.save.saving", timeout=600_000)
    n = [0]

    def shot(name, full=False):
        n[0] += 1; page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / f"{n[0]:02d}_{name}.png"), full_page=full)

    page.goto(URL); page.wait_for_selector("[data-testid=open-log]")
    page.wait_for_timeout(800)
    page.click("[data-testid=open-log]"); page.click(f"[data-testid=bring2-{SPECIES}]")
    page.wait_for_function(f"window.__lab.ready && window.__lab.id && window.__lab.id.startsWith('{SPECIES}')", timeout=30_000); idle()
    res["creature"] = lab("id"); shot("island_new_livly")
    page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]")
    res["parts_offered"] = page.inner_text("[data-testid=parts]").split()
    page.click("[data-testid=part-back]")
    page.click("[data-testid=slot-main]"); page.click(f"[data-testid=tray-{MAIN}]"); page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{SECOND}]")
    res["bench"] = [page.inner_text("[data-testid=slot-main]"), page.inner_text("[data-testid=slot-second]")]
    expect(MAIN in page.inner_html("[data-testid=slot-main]") and SECOND in page.inner_html("[data-testid=slot-second]"), "two taps on the tray fill the main and the secondary slot")
    shot("bench", full=True)
    f0, c0, t0 = call("api/wallet")["fruits"], call("api/stats")["image_api_calls"], time.time()
    page.click("[data-testid=mix-go]"); page.click("[data-testid=cut-skip]"); page.wait_for_selector("[data-testid=brew]", state="visible", timeout=20_000); page.wait_for_timeout(1500); shot("brewing")
    idle(); page.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=30_000); page.click("[data-testid=cut-done]")      # skipping the wait still shows the new look
    f1 = call("api/wallet")["fruits"]
    res.update(seconds=round(time.time() - t0, 1), status=page.inner_text("#status"), timing=lab("timing"), image_api_calls=call("api/stats")["image_api_calls"] - c0,
               fruits_spent={k: f0[k] - v for k, v in f1.items() if f0[k] != v}, recipe={k: [v["material"], v.get("secondary")] for k, v in lab("recipe").items()})
    L = lab("layout") or {}
    res["layout"] = {"marks": len(L.get("marks", [])), "pieces": L.get("pieces"), "notes": L.get("notes")}
    expect(res["recipe"].get("back") == [MAIN, SECOND], f"the back carries both fruits ({res['recipe']})")
    expect((L.get("pieces") or 0) > 0, f"the secondary fruit was placed as pieces ({L.get('pieces')} of {len(L.get('marks', []))} marks)")
    expect(res["fruits_spent"] == {MAIN: 2, SECOND: 1}, f"the bag lost 2 main and 1 secondary ({res['fruits_spent']})")
    page.evaluate("__lab.setPose('walk', 0.2)"); shot("result")
    # does what was placed ride the body? each placed piece's pixels on the part, over the idle loop and the crawl
    for clip in ("idle", "walk"):
        frames = []
        for i in range(8):
            page.evaluate(f"__lab.setPose('{clip}', {i / 8})"); frames.append(lab("contact()"))
        rows = [{"px": frames[0][j]["px"], "on_part_min": min(f[j]["on_part_px"] for f in frames), "on_part_max": max(f[j]["on_part_px"] for f in frames),
                 "moved_px": round(max(abs(f[j]["root"][0] - frames[0][j]["root"][0]) + abs(f[j]["root"][1] - frames[0][j]["root"][1]) for f in frames), 1)}
                for j in range(len(frames[0]))]
        res[f"contact_{clip}"] = rows
        worst = max((r["on_part_max"] - r["on_part_min"]) / max(1, r["on_part_max"]) for r in rows) if rows else 1
        expect(rows and worst <= 0.06, f"{clip}: every piece keeps the same footing on the body while it moves (worst change {worst:.1%}, moved up to {max(r['moved_px'] for r in rows)} px)")
    res["material_drift_walk_px"] = lab("materialDrift()")
    for i in (0, 3):
        page.evaluate(f"__lab.setPose('idle', {i / 8})"); shot(f"idle_{i}")
    for i in (1, 3):
        page.evaluate(f"__lab.setPose('walk', {i / 8})"); shot(f"crawl_{i}")
    # each placed piece can be taken alone
    page.click("[data-testid=tool-brush]"); page.wait_for_function("!__lab.bench.moving"); page.click("[data-testid=mode-object]"); page.evaluate("window.scrollTo(0, 0); __lab.setPose('walk', 0.2)"); page.wait_for_timeout(120)
    added = [o for o in lab("objectPoints()") if o["op"] and o["op"] > 0]; exact = 0
    for o in added:
        same = lambda q, o=o: q["op"] == o["op"] and q["root_x"] == o["root_x"] and q["root_y"] == o["root_y"]
        if page.is_enabled("[data-testid=clear-selection]"):
            page.click("[data-testid=clear-selection]")
        page.evaluate("window.scrollTo(0, 0)")
        p = next(q for q in lab("objectPoints()") if same(q))
        page.mouse.move(p["x"], p["y"]); page.mouse.down(); page.mouse.move(p["x"] + 2, p["y"] + 1, steps=2); page.mouse.up()
        got = [q for q in lab("objectPoints()") if q["picked"]]
        exact += len(got) == 1 and same(got[0])
    res["taps_exact"] = f"{exact}/{len(added)}"
    expect(added and exact == len(added), f"each placed piece can be tapped alone ({res['taps_exact']})")
    shot("one_tapped")
    idle(); h = lab("backHash()"); c1 = call("api/stats")["image_api_calls"]
    page.goto(URL + "?creature=" + res["creature"]); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
    expect(lab("backHash()") == h and call("api/stats")["image_api_calls"] == c1, "opened again: the same layers, no image API call")
    res["page_errors"] = errors; expect(not errors, f"no page errors ({errors})")
    browser.close()
(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("FAILED" if res["failures"] else "PASSED", res.get("creature"), res.get("seconds"))
sys.exit(1 if res["failures"] else 0)
