"""The mixing film in the real workshop, with a real pointer: fruit choice, mix, film, new look, a change to one place, save and reopen.
Exits 1 on failure.

  python tools/e2e_duet.py --url http://127.0.0.1:8767/ [--only first,decorated,slow,skip,fail,partial,filmfail,lost,unknown] [--paid]
Runs against the test server (ALCHEMY_URL / --url; its own creatures and wallet). Without --paid every picture comes from the shared
kits ("저장해 둔 재료 그림 쓰기"): no image API call. --paid adds one change to a place on a decorated Livly (one layout call).
A slow answer is made in the page (the request is held back before it is sent), so the server and the wallet see one request.
Out: out/e2e/duet/."""
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url", "http://127.0.0.1:8767/")
ALL = "first,decorated,slow,skip,fail,partial,filmfail,lost,unknown"
ONLY = set((opt("--only") or ALL).split(","))
OUT = ROOT / "out" / "e2e" / "duet"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
fails = []


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


def expect(ok, text):
    print(("ok   " if ok else "FAIL ") + text)
    if not ok:
        fails.append(text)


fruits = lambda: call("api/wallet")["fruits"]
calls = lambda: call("api/stats")["image_api_calls"]
HOLD = """([ms, drop]) => { if (!window.__f) { window.__f = window.fetch; window.__posts = 0; }
  let held = false; window.fetch = (u, o) => { const post = o && o.method === 'POST', slot = post && /\\/slots\\//.test(String(u)), make = post && /\\/(slots|kits)(\\/|$)/.test(String(u)); if (slot) window.__posts++;
    const wait = make && ms && !held; if (wait) held = true;          // the first request of a mix is the one held back
    return wait ? new Promise(r => setTimeout(r, ms)).then(() => drop ? Promise.reject(new TypeError('Failed to fetch')) : window.__f(u, o)) : window.__f(u, o); }; }"""
# every frame the film draws: its clock, the second of the scene, and how much the picture differs from the frame before (a 43x93 copy, mean per channel)
TRACE = """() => { const c = document.createElement('canvas'); c.width = 43; c.height = 93; const x = c.getContext('2d', { willReadFrequently: true }); let prev = null; window.__tr = [];
  window.__duetProbe = (clock, t, cv) => { x.drawImage(cv, 0, 0, 43, 93); const d = x.getImageData(0, 0, 43, 93).data; let s = 0;
    if (prev) for (let i = 0; i < d.length; i += 4) s += Math.abs(d[i] - prev[i]) + Math.abs(d[i+1] - prev[i+1]) + Math.abs(d[i+2] - prev[i+2]);
    const u = __lab.cut; window.__tr.push([clock, t, prev ? s / (43 * 93 * 3) : 0, u.waiting ? 1 : 0, u.hold]); prev = d; }; }"""
# where the two looks differ, in the Livly's own rest frame (the film's units), with the part boxes to say where that is
DIFF = """([a, b]) => { const box = d => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const p of d.parts) for (const i of [0, p.image.width]) for (const j of [0, p.image.height]) {
      const m = p.world, x = m[0] * i + m[1] * j + m[2], y = m[3] * i + m[4] * j + m[5]; x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); } return [x0, y0, x1, y1]; };
  const A = box(a), Bx = box(b), L = Math.floor(Math.min(A[0], Bx[0])), T = Math.floor(Math.min(A[1], Bx[1])), w = Math.ceil(Math.max(A[2], Bx[2]) - L), h = Math.ceil(Math.max(A[3], Bx[3]) - T), s = .5;
  const draw = d => { const c = document.createElement('canvas'); c.width = Math.ceil(w * s); c.height = Math.ceil(h * s); const x = c.getContext('2d');
    for (const p of d.parts) { const m = p.world; x.setTransform(m[0] * s, m[3] * s, m[1] * s, m[4] * s, (m[2] - L) * s, (m[5] - T) * s); x.drawImage(p.image, 0, 0); } return x.getImageData(0, 0, c.width, c.height); };
  const P = draw(a), Q = draw(b); let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1, n = 0;
  for (let y = 0; y < P.height; y++) for (let x = 0; x < P.width; x++) { const k = (y * P.width + x) * 4, e = Math.abs(P.data[k] - Q.data[k]) + Math.abs(P.data[k+1] - Q.data[k+1]) + Math.abs(P.data[k+2] - Q.data[k+2]) + Math.abs(P.data[k+3] - Q.data[k+3]);
    if (e > 36) { n++; x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); } }
  const part = (d, re) => { let q = [1e9, 1e9, -1e9, -1e9]; for (const p of d.parts) if (re.test(p.id)) for (const i of [0, p.image.width]) for (const j of [0, p.image.height]) {
      const m = p.world, x = m[0] * i + m[1] * j + m[2], y = m[3] * i + m[4] * j + m[5]; q = [Math.min(q[0], x), Math.min(q[1], y), Math.max(q[2], x), Math.max(q[3], y)]; } return q; };
  return { n, box: n ? [x0 / s + L, y0 / s + T, x1 / s + L, y1 / s + T] : null, horn: part(b, /^antler/), torso: part(b, /^torso$/), tail: part(b, /^tail/) }; }"""


def run(pw, name, fn, size=(430, 932)):
    if name not in ONLY:
        return
    print(f"\n== {name}")
    b = pw.chromium.launch(channel="msedge", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=True).new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        fn(pg)
    except Exception as e:                                   # a step that could not be done is a failure of the round, not of the runner
        expect(False, f"{name}: {type(e).__name__}: {str(e)[:300]}")
    expect(not errs, f"{name}: no page errors ({errs[:3]})")
    b.close()


def open_part(pg, cid, part, held=0, drop=False):
    pg.goto(URL + "?creature=" + cid)
    pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.evaluate("document.getElementById('reuse').checked = true")        # shared pictures: no image API call
    pg.evaluate(HOLD, [held, drop])
    pg.click("[data-testid=open-livly]"); pg.click("[data-testid=to-workshop]")
    pg.click(f"[data-testid=part-{part}]"); pg.wait_for_function("!__lab.bench.moving")


def choose(pg, main=None, second=None):
    if main:
        pg.click("[data-testid=slot-main]"); pg.click(f"[data-testid=tray-{main}]")
    if second:
        pg.click("[data-testid=slot-second]"); pg.click(f"[data-testid=tray-{second}]")


lab = lambda pg, e: pg.evaluate("__lab." + e)
shot = lambda pg, n: pg.screenshot(path=str(OUT / f"{n}.png"))


def watch(pg, name, until=("done", "fail"), limit=120, at=(), tap_pot=None, tap_bottle=False, skip_at=None):
    """Follow the film to its end. Returns the beats seen, in order."""
    seen, at, t0, popped, opened, skipped = [], list(at), time.time(), False, False, False
    while time.time() - t0 < limit:
        pg.wait_for_timeout(50)
        c = lab(pg, "cut")
        if not c["active"]:
            seen.append("closed"); break
        key = c["phase"] + "/" + c["beat"]
        if not seen or seen[-1] != key:
            seen.append(key)
        t = c["time"] or 0
        while at and t + (12.8 - c["hold"] if t >= c["hold"] else 0) >= at[0] and not pg.is_hidden("[data-testid=cutscene]"):
            shot(pg, f"{name}_{at[0]:04.1f}"); at.pop(0)
        if tap_pot and not popped and t >= tap_pot and c["phase"] == "brew":
            r = pg.locator("#cutcv").bounding_box(); pg.mouse.click(r["x"] + r["width"] * .5, r["y"] + r["height"] * .55); popped = True
        if tap_bottle and not opened and c["phase"] == "qte":
            r = pg.locator("#cutcv").bounding_box(); pg.mouse.click(r["x"] + r["width"] * .5, r["y"] + r["height"] * .45); opened = True
        if skip_at is not None and not skipped and time.time() - t0 >= skip_at:
            pg.click("[data-testid=cut-skip]"); skipped = True; seen.append(f"SKIP@{t:.1f}")
        if c["phase"] in until:
            pg.wait_for_timeout(250); shot(pg, f"{name}_end"); break
    return seen


def smooth(pg, name, laps):
    """Nothing in the film goes back. Its clock (what the sound is laid on) only runs forward. The scene's own second steps back
    only at the end of a lap of the stir, by exactly one lap, to the frame that is the same picture; the picture across that step
    changes no more than between any two other frames of the stir. The sound is never started again or sought back."""
    tr = pg.evaluate("window.__tr || []"); bad, wraps, steps = [], [], []
    for (c0, t0, _, _, h0), (c1, t1, d1, w1, h1) in zip(tr, tr[1:]):
        if c1 < c0 or c1 - c0 > 0.45:
            bad.append(f"clock {c0:.2f}->{c1:.2f}")
        dt = t1 - t0
        if dt < -0.001:
            if abs(dt - (c1 - c0) + 2.18) < 0.002 and t0 > 9.24 - 0.5 and t1 < 7.06 + 0.5 and h1 == h0:
                wraps.append((d1, c1 - c0))
            else:
                bad.append(f"scene {t0:.2f}->{t1:.2f}")
        elif h1 == h0 and 7.3 < t1 < 9.0 and w1:
            steps.append((d1, c1 - c0))
    expect(len(tr) > 100 and not bad, f"{name}: the clock and the scene run forward ({len(tr)} frames; laps added {len(wraps)}; out of rule {bad[:4]})")
    expect(len(wraps) == laps, f"{name}: one step of exactly one lap for each lap added ({len(wraps)} of {laps})")
    if wraps:
        # A frame that took longer shows more movement, lap or no lap. Each new lap is held against the other frames of the stir
        # that took about as long (0.7 to 1.5 times); with fewer than five such frames, against all of them scaled by the time.
        p95 = lambda v: sorted(v)[int(len(v) * .95)] if v else 0
        mid = sorted(g for _, g in steps)[len(steps) // 2] if steps else 1 / 60; over = []
        for d, g in wraps:
            like = [x for x, h in steps if 0.7 * g <= h <= 1.5 * g]
            limit = 1.5 * p95(like) + 0.2 if len(like) >= 5 else 1.5 * p95([x for x, _ in steps]) * max(1, g / mid) + 0.2
            if d > limit:
                over.append(f"{d:.2f} in {g * 1000:.0f} ms (limit {limit:.2f}, {len(like)} frames alike)")
        big = max(wraps)
        expect(not over, f"{name}: the picture across a new lap changes no more than between other frames of the stir that took as long (largest {big[0]:.2f} in {big[1] * 1000:.0f} ms; 95% of all others under {p95([x for x, _ in steps]):.2f}; over: {over})")
    log = lab(pg, "cut")["audio"]; played = pg.evaluate("MixDuetSound.log")
    names = [e["name"] for e in played]; want = ["intro", "loop"] + ["stir"] * (laps + 1) + ["finale"]
    at = {e["name"]: e["clock"] for e in played}
    expect(log["context"] == "running" and log["loaded"] and sorted(names) == sorted(want) and all(e["offset"] == 0 for e in played) and abs(at.get("finale", -1) - (9.24 + 2.18 * laps)) < 0.01,
           f"{name}: the sound is laid once and forward: intro, the waiting waltz, a stir on each lap, the finale when the ladle comes out ({names}; finale at {at.get('finale')} s of the film, wanted {9.24 + 2.18 * laps:.2f})")
    return tr


def first(pg):
    """A plain Stella, the first mix on its back with one fruit: the whole film, a bubble, the bottle opened by a tap."""
    cid = call("api/creatures", {"species": "stella"})["id"]
    open_part(pg, cid, "back"); choose(pg, "grass_seed")
    f0, c0 = fruits(), calls(); before = lab(pg, "backHash()")
    pg.evaluate(TRACE); t0 = time.time(); pg.click("[data-testid=mix-go]")
    # the workshop stays on screen until the film has its first picture: at no moment is an empty film shown
    blank = pg.evaluate("""() => new Promise(done => { const el = document.getElementById('cutscene'), cv = document.getElementById('cutcv'); const t0 = performance.now();
      (function look() { if (!el.hidden) { const d = cv.getContext('2d').getImageData(cv.width / 2, cv.height / 2, 1, 1).data; return done({ drawn: d[3] > 0, frames: (window.__tr || []).length, phase: __lab.cut.phase }); }
        if (performance.now() - t0 > 8000) return done(null); requestAnimationFrame(look); })(); })""")
    expect(blank and blank["drawn"], f"when the film comes on screen its first picture is already drawn ({blank})")
    seen = watch(pg, "first", at=(1.0, 2.3, 4.7, 5.7, 7.6, 9.0, 10.9, 12.0, 13.3, 14.6, 16.6), tap_pot=7.3)
    c = lab(pg, "cut"); wall = time.time() - t0
    expect(seen[-1] == "done/done" and [k for k in seen if k.startswith("give")], f"the film runs from the first fruit to the new look ({seen})")
    expect(c["loops"] == 0 and wall < 21, f"an answer that is quick is not waited for: no lap added, {wall:.1f}s on the clock ({c['loops']} laps)")
    expect(c["pops"] >= 1, f"a tap on the pot bursts a bubble ({c['pops']})")
    smooth(pg, "first", 0)
    spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(spent == {"grass_seed": 2} and pg.evaluate("window.__posts") == 1 and calls() == c0, f"one request, the main fruit taken once, no picture drawn anew (spent {spent}, requests {pg.evaluate('window.__posts')}, image API {calls() - c0})")
    pg.click("[data-testid=cut-done]"); pg.wait_for_selector("[data-testid=cutscene]", state="hidden")
    expect(lab(pg, "backHash()") != before and lab(pg, "recipe").get("back", {}).get("material") == "grass_seed", "back in the workshop the Livly wears what the film showed")
    pg.wait_for_function("!__lab.save.saving", timeout=30_000); h = lab(pg, "backHash()")
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    expect(lab(pg, "backHash()") == h and not lab(pg, "cut")["active"], "opened again from its link: the same Livly, and no film plays by itself")
    return cid


def decorated(pg):
    """A Stella that already wears twig antlers and grass: it plays as it is, and what changes is only what was changed."""
    cid = call("api/creatures", {"species": "stella"})["id"]
    for slot, m in (("horn", "dry_twig"), ("back", "grass_seed")):
        call(f"api/creatures/{cid}/slots/{slot}", {"material": m, "reuse": True})
    open_part(pg, cid, "tail"); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving")
    pg.evaluate("window.__a = __lab.duetCapture(), 1")
    choose(pg, "wildflower_seed"); pg.click("[data-testid=mix-go]")
    pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "decorated", at=(1.0, 4.7, 7.6, 10.9, 13.3, 14.6, 16.6), tap_bottle=True)
    c = lab(pg, "cut")
    d = pg.evaluate("(" + DIFF + ")([window.__a, __lab.duetCapture()])")
    expect(seen[-1] == "done/done", f"the film runs to its end on a Livly that is already decorated ({seen[-3:]})")
    expect(c["hold"] < 12.8, f"a tap on the bottle opens it before it opens by itself (at {c['hold']:.2f}s of 12.8)")
    opened = [e for e in pg.evaluate("MixDuetSound.log") if e["name"] == "finale"]
    expect(len(opened) == 2 and abs(opened[1]["offset"] - 3.56) < 0.01, f"opened early, the sound goes forward to the drop and never back ({opened})")
    horn = lab(pg, "recipe").get("horn", {}).get("material")
    expect(horn == "dry_twig" and d["n"] > 0 and d["box"][1] > d["horn"][1] + 0.5 * (d["horn"][3] - d["horn"][1]),
           f"the twig antlers are still worn and nothing on them changed: the change lies below them (changed box {[round(v) for v in d['box']]}, antlers {[round(v) for v in d['horn']]})")
    pg.click("[data-testid=cut-done]")
    if "--paid" not in args:
        return cid
    # one place on the back: brushed, a second fruit added there. The film shows the same Livly and only that place differs.
    pg.evaluate("document.getElementById('reuse').checked = false"); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving")      # this one is drawn anew: the paid calls
    pg.click("[data-testid=tool-brush]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("window.scrollTo(0, 0)")
    top = lab(pg, "backBox()"); left = [p for p in top if p[2] < sorted(q[2] for q in top)[len(top) // 3]]
    pg.mouse.move(left[0][0], left[0][1] - 4); pg.mouse.down()
    for p in left[1:]:
        pg.mouse.move(p[0], p[1] - 4, steps=3)
    pg.mouse.up(); pg.evaluate("window.__a = __lab.duetCapture(), 1")
    choose(pg, None, "white_bellflower"); c0, f1 = calls(), fruits(); pg.evaluate("window.__posts = 0"); pg.evaluate(TRACE); pg.click("[data-testid=mix-go]")
    pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "place", at=(1.0, 4.7, 7.6, 10.9, 13.3, 14.6, 16.6), limit=240)
    c = lab(pg, "cut"); smooth(pg, "place", c["loops"])
    d = pg.evaluate("(" + DIFF + ")([window.__a, __lab.duetCapture()])"); spent = {k: f1[k] - v for k, v in fruits().items() if f1[k] != v}
    mid = (d["torso"][0] + d["torso"][2]) / 2
    expect(seen[-1] == "done/done" and d["n"] > 0 and c["outcome"]["state"] == "ok", f"a change to one place plays the film to its end ({seen[-3:]}; laps {c['loops']}; image API {calls() - c0}; spent {spent}; status {pg.inner_text('#status')!r})")
    expect(spent == {"white_bellflower": 1}, f"the second fruit is taken once, and is taken by the time the bottle is shown ({spent})")
    expect(d["n"] > 0 and d["box"][2] < mid + 0.2 * (d["torso"][2] - d["torso"][0]), f"only the brushed side of the back differs between the two looks the film shows (changed box {[round(v) for v in d['box']]}, torso {[round(v) for v in d['torso']]})")
    pg.click("[data-testid=cut-done]"); pg.wait_for_function("!__lab.save.saving && __lab.save.state === 'saved'", timeout=30_000)
    h = lab(pg, "backHash()"); pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    expect(lab(pg, "backHash()") == h, "saved and opened again from its link: the same picture")
    return cid


def slow(pg):
    """The answer takes 45 seconds: the ladle keeps turning, bubbles can be burst, and the film goes on from where it is when the answer comes."""
    cid = call("api/creatures", {"species": "lepus"})["id"]
    open_part(pg, cid, "back", held=45_000); choose(pg, "star_ornament")
    f0 = fruits(); pg.evaluate(TRACE); t0 = time.time(); pg.click("[data-testid=mix-go]")
    pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "slow", at=(7.6, 8.4, 10.9, 14.6, 16.6), tap_pot=8.0, limit=140)
    c = lab(pg, "cut"); wall = time.time() - t0; tr = smooth(pg, "slow", c["loops"])
    early = [q for q in tr if q[3] == 1 and q[1] > 9.3]
    expect(seen[-1] == "done/done" and c["loops"] >= 12 and not early, f"while the picture is drawn the ladle keeps turning and no bottle appears ({c['loops']} laps in {wall:.0f}s; frames past the stir while waiting: {len(early)})")
    expect(wall < 45 + 2.3 + 12 + 3, f"once the picture is here the film goes on within one lap ({wall:.1f}s for a 45 s answer)")
    expect(c["pops"] >= 1, f"a bubble is burst while it waits ({c['pops']})")
    spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(spent == {"star_ornament": 2} and pg.evaluate("window.__posts") == 1, f"a long wait is still one request and one charge (spent {spent}, requests {pg.evaluate('window.__posts')})")


def skip(pg):
    """Skipped while the picture is drawn, and skipped after: never a second request, never a second charge."""
    cid = call("api/creatures", {"species": "tori"})["id"]
    open_part(pg, cid, "back", held=12_000); choose(pg, "red_mushroom")
    f0 = fruits(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    pg.wait_for_timeout(3000); pg.click("[data-testid=cut-skip]"); pg.wait_for_timeout(400)
    expect(pg.is_hidden("[data-testid=cutscene]") and pg.is_visible("[data-testid=brew]") and not lab(pg, "cut")["audio"]["playing"], "skipped while it is drawn: the film and its sound step aside and the flask in the card shows the wait")
    pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=30_000); c = lab(pg, "cut")
    expect(c["ready"] and c["time"] >= c["hold"] - 0.05, f"when the picture is here the film comes back at the new look, not at the stir (at {c['time']:.1f}s, opens at {c['hold']:.1f}s)")
    seen = watch(pg, "skip_wait", at=(13.3, 16.6))
    spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(seen[-1] == "done/done" and spent == {"red_mushroom": 2} and pg.evaluate("window.__posts") == 1, f"one request, one charge (spent {spent}, requests {pg.evaluate('window.__posts')}; {seen[-2:]})")
    pg.click("[data-testid=cut-done]")
    # again on the same Livly, answered at once: skip during the film goes to the new look, skip there closes it
    pg.evaluate(HOLD, [0, False]); pg.evaluate("window.__posts = 0"); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving")
    choose(pg, "pearl"); f1 = fruits(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    pg.wait_for_function("__lab.cut.ready", timeout=20_000); pg.wait_for_timeout(1500); t = lab(pg, "cut")["time"]; pg.click("[data-testid=cut-skip]"); pg.wait_for_timeout(700); c = lab(pg, "cut")
    expect(c["active"] and c["phase"] == "give" and c["hold"] < 12.8, f"skipped after the picture is here: straight to the new look (skipped at {t:.1f}s, phase {c['phase']})")
    shot(pg, "skip_ready"); pg.click("[data-testid=cut-skip]"); pg.wait_for_timeout(300)
    spent = {k: f1[k] - v for k, v in fruits().items() if f1[k] != v}
    expect(pg.is_hidden("[data-testid=cutscene]") and spent == {"pearl": 2} and pg.evaluate("window.__posts") == 1 and lab(pg, "recipe")["back"]["material"] == "pearl",
           f"skipped again: the film closes on the made Livly; one request, one charge (spent {spent}, requests {pg.evaluate('window.__posts')})")


JSON = {"Content-Type": "application/json; charset=utf-8"}
no_bottle = lambda seen: not [k for k in seen if "bottle" in k or "tap" in k or k.startswith("give") or k.startswith("qte") or k.startswith("done")]


def fail(pg):
    """The server refuses the mix five seconds in: no bottle, no new look, the fruit stays, and the next try works.
    What the server does with a mix that fails on its side is tools/check_charges.py."""
    cid = call("api/creatures", {"species": "momori"})["id"]
    open_part(pg, cid, "back", held=5_000); choose(pg, "castle_bell")
    pg.route("**/api/creatures/*/slots/*", lambda r: r.fulfill(status=502, headers=JSON, body=json.dumps({"error": "이미지 API가 요청을 처리하지 못했습니다 (HTTP 500)."})))
    f0 = fruits(); pg.evaluate(TRACE); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "fail", limit=40, at=(4.0,)); c = lab(pg, "cut")
    expect(seen[-1] == "fail/fail" and no_bottle(seen) and c["outcome"]["state"] == "failed", f"a mix the server refuses shows no bottle and no new look ({seen}; outcome {c['outcome']['state']})")
    expect("만들지 못했어요" in c["note"] and "열매는 쓰지 않았어요" in c["note"] and fruits() == f0 and not lab(pg, "recipe").get("back") and not c["audio"]["playing"],
           f"it says so, no fruit is taken, the Livly is as it was and the music stops ({c['note']!r}; wallet unchanged: {fruits() == f0})")
    pg.click("[data-testid=cut-done]"); pg.wait_for_selector("[data-testid=cutscene]", state="hidden")
    # the next try: the same choice is still on the bench
    pg.unroute("**/api/creatures/*/slots/*"); pg.evaluate(HOLD, [0, False]); pg.evaluate("window.__posts = 0"); pg.wait_for_function("!document.querySelector('[data-testid=mix-go]').disabled")
    pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "retry", at=(4.7, 16.6)); spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(seen[-1] == "done/done" and spent == {"castle_bell": 2} and pg.evaluate("window.__posts") == 1, f"the next try makes it, charged once ({spent}, requests {pg.evaluate('window.__posts')})")


def partial(pg):
    """The main fruit is on and paid, then the second fruit cannot be placed: that is not a finished mix. No bottle; it says what
    is on and what was taken; going on asks only for the placing."""
    cid = call("api/creatures", {"species": "stella"})["id"]
    open_part(pg, cid, "back"); choose(pg, "grass_seed", "wildflower_seed")
    asked = []
    pg.on("request", lambda r: asked.append(r.url.split("/api/creatures/")[1].split("/", 1)[1]) if r.method == "POST" and "/api/creatures/" in r.url and "/" in r.url.split("/api/creatures/")[1] else None)
    pg.route("**/api/creatures/*/layout", lambda r: r.fulfill(status=502, headers=JSON, body=json.dumps({"error": "이미지 API가 요청을 처리하지 못했습니다 (HTTP 500)."})))
    f0, c0 = fruits(), calls(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "partial", limit=60); c = lab(pg, "cut"); spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(seen[-1] == "partial/partial" and no_bottle(seen) and c["outcome"]["state"] == "partial" and c["outcome"]["stage"] == "second",
           f"main fruit on, second fruit not placed: no bottle and no finished look ({seen}; outcome {c['outcome']})")
    expect(spent == {"grass_seed": 2} and "풀씨 2개" in c["note"] and "덧열매는 쓰지 않았어요" in c["note"] and "등" in c["note"],
           f"it says how far it got and what was taken: only the main fruit ({c['note']!r}; spent {spent})")
    expect(pg.is_visible("[data-testid=cut-more]") and lab(pg, "recipe").get("back", {}).get("material") == "grass_seed" and calls() == c0, "the main fruit is kept on the Livly and the film offers to go on with the second fruit")
    shot(pg, "partial_end")
    # going on: only the placing is asked again, and the main fruit is not taken a second time
    del asked[:]; pg.click("[data-testid=cut-more]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "partial_again", limit=60); c = lab(pg, "cut"); spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    kinds = sorted(set(a.split("/")[0] for a in asked))
    expect("slots" not in kinds and "layout" in kinds and spent == {"grass_seed": 2}, f"going on asks for the placing only; nothing more is taken (requests {kinds}; spent in all {spent})")
    expect(seen[-1] == "fail/fail" and "열매는 쓰지 않았어요" in c["note"], f"and when the placing fails again it is a mix that made nothing, told as such ({seen[-1]}; {c['note']!r})")
    pg.unroute("**/api/creatures/*/layout")


def filmfail(pg):
    """The mix is made and kept, but the film cannot show the new look (its second set of pictures fails): that is the film's
    failure, not the mix's. The Livly is shown as made, the fruit is told as used, and nothing says it was not made."""
    cid = call("api/creatures", {"species": "tori"})["id"]
    open_part(pg, cid, "back", held=3_000); choose(pg, "grass_seed")
    pg.evaluate("() => { const real = MixDuet.prepare; let n = 0; MixDuet.prepare = (...a) => ++n === 2 ? Promise.reject(new Error('film render failed (test)')) : real(...a); }")
    f0 = fruits(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    pg.wait_for_selector("[data-testid=cutscene]", state="hidden", timeout=30_000); pg.wait_for_timeout(400)
    spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}; st = pg.inner_text("#status"); c = lab(pg, "cut")
    expect(spent == {"grass_seed": 2} and lab(pg, "recipe").get("back", {}).get("material") == "grass_seed" and not c["active"], f"the film steps aside and the made Livly is in the workshop (spent {spent})")
    expect(st.startswith("완성했습니다") and "풀씨 2개" in st and "만들지 못했어요" not in st + c["note"], f"the workshop says it is made and what it took; nothing says it failed ({st!r})")
    shot(pg, "filmfail_end")
    # and a film that breaks while it is drawn (during the wait): the mix goes on in the card
    pg.evaluate("() => { const real = MixDuet.prepare; MixDuet.prepare = async (...a) => { const p = await real(...a); const d = p.draw; let n = 0; p.draw = (...b) => { if (++n > 40) throw new Error('film draw failed (test)'); return d(...b); }; return p; }; }")
    pg.evaluate(HOLD, [6_000, False]); pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving"); choose(pg, "pearl"); f1 = fruits()
    pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    pg.wait_for_selector("[data-testid=cutscene]", state="hidden", timeout=10_000)
    expect(pg.is_visible("[data-testid=brew]"), "a film that breaks during the wait gives way to the flask in the card")
    pg.wait_for_function("__lab.recipe.back && __lab.recipe.back.material === 'pearl' && !document.body.classList.contains('busy')", timeout=30_000)
    spent = {k: f1[k] - v for k, v in fruits().items() if f1[k] != v}; st = pg.inner_text("#status")
    expect(spent == {"pearl": 2} and st.startswith("완성했습니다"), f"and the mix is made all the same, charged once ({spent}; {st[:40]!r})")


def lost(pg):
    """The server makes and keeps the mix, and its answer never arrives. The page asks the server what became of the request and
    goes by that: made, the fruit taken once, the film finishes."""
    cid = call("api/creatures", {"species": "stella"})["id"]
    open_part(pg, cid, "back"); choose(pg, "grass_seed")
    def drop(route):
        route.fetch(); route.abort("connectionreset")          # carried out on the server; the answer is lost on the way
    pg.route("**/api/creatures/*/slots/*", drop)
    f0 = fruits(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    pg.wait_for_function("__lab.cut.note.includes('확인')", timeout=15_000); note = lab(pg, "cut")["note"]
    seen = watch(pg, "lost", limit=60, at=(13.4,)); c = lab(pg, "cut"); spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}; st = pg.inner_text("#status")
    expect("확인하고 있어요" in note, f"while it asks, the film says the result is being checked ({note!r})")
    expect(seen[-1] == "done/done" and c["outcome"]["state"] == "ok" and spent == {"grass_seed": 2} and lab(pg, "recipe").get("back", {}).get("material") == "grass_seed",
           f"the answer was lost but the mix was made: the film finishes and the fruit is taken once ({seen[-2:]}; spent {spent})")
    expect("풀씨 2개" in st and "실패" not in st and "못했" not in st, f"the workshop tells it as made, with what it took ({st!r})")
    pg.unroute("**/api/creatures/*/slots/*"); pg.click("[data-testid=cut-done]")
    g = pg.inner_text("[data-testid=slot-main]")
    expect("개 사용" not in g, f"and the bench does not ask for the fruit again ({' '.join(g.split())!r})")


def unknown(pg):
    """The answer is lost and the server cannot be asked either: nothing is claimed. Not "failed", not a cost that may be wrong.
    Pressing again asks for the same request: made already, so nothing more is taken, and it is told that way."""
    cid = call("api/creatures", {"species": "stella"})["id"]
    open_part(pg, cid, "back"); choose(pg, "grass_seed")
    def drop(route):
        route.fetch(); route.abort("connectionreset")
    pg.route("**/api/creatures/*/slots/*", drop)
    pg.route("**/api/creatures/" + cid, lambda r: r.abort("connectionreset"))          # the question about it does not get through either
    f0 = fruits(); pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "unknown", limit=60); c = lab(pg, "cut"); st = pg.inner_text("#status")
    expect(seen[-1] == "unknown/unknown" and no_bottle(seen) and c["outcome"]["state"] == "unknown", f"what became of the request is not known: no bottle, and it is not called a failure ({seen[-1]}; outcome {c['outcome']['state']})")
    expect("확인하지 못했어요" in c["note"] and "두 번 쓰지 않아요" in c["note"] and "만들지 못했어요" not in c["note"] and "두 번 쓰지 않습니다" in st, f"it says the result is not known and that nothing is taken twice ({c['note']!r})")
    pg.click("[data-testid=cut-done]"); g = " ".join(pg.inner_text("[data-testid=slot-main]").split())
    expect("앞선 요청 확인 중" in g and "개 사용" not in g, f"the bench says the earlier request is still being checked and names no cost that may be wrong ({g!r})")
    shot(pg, "unknown_bench")
    spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(spent == {"grass_seed": 2}, f"(the server did make it and took the fruit once: {spent})")
    # pressed again with the line back: the same request, answered as already made
    pg.unroute("**/api/creatures/*/slots/*"); pg.unroute("**/api/creatures/" + cid); pg.evaluate("window.__posts = 0")
    pg.wait_for_function("!document.querySelector('[data-testid=mix-go]').disabled"); pg.click("[data-testid=mix-go]")
    pg.wait_for_selector("[data-testid=cutscene]", state="visible", timeout=10_000)
    seen = watch(pg, "unknown_again", limit=60); c = lab(pg, "cut"); st = pg.inner_text("#status"); spent = {k: f0[k] - v for k, v in fruits().items() if f0[k] != v}
    expect(seen[-1] == "done/done" and c["outcome"]["state"] == "ok" and spent == {"grass_seed": 2}, f"pressed again: it is found made and the film finishes; nothing more is taken (spent in all {spent})")
    expect("이번에는 더 쓰지 않았습니다" in st and "풀씨 2개" in st, f"and it says the fruit was taken the first time, not now ({st!r})")
    pg.click("[data-testid=cut-done]"); g = " ".join(pg.inner_text("[data-testid=slot-main]").split())
    expect("확인 중" not in g and "개 사용" not in g, f"the bench is settled ({g!r})")


with sync_playwright() as pw:
    for name, fn in (("first", first), ("decorated", decorated), ("slow", slow), ("skip", skip), ("fail", fail), ("partial", partial), ("filmfail", filmfail), ("lost", lost), ("unknown", unknown)):
        run(pw, name, fn)
print("\n" + ("PASSED" if not fails else f"FAILED ({len(fails)})"))
sys.exit(1 if fails else 0)
