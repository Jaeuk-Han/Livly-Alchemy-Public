"""A page that loaded before the back was made anew must not be able to save its old state over it; the page that loads
after it can save, and what it saves carries a digest per kept part that is checked on the next open."""
import json, sys, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
URL, CID, DATA = "http://127.0.0.1:8766/", sys.argv[1], Path("out/testdata/creatures")
def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())
saved = lambda: json.loads((DATA / CID / "creature.json").read_text(encoding="utf-8")).get("saved") or {}
bad = 0
def expect(ok, what):
    global bad; bad += not ok; print(("ok   " if ok else "FAIL ") + what)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True); old = b.new_page(viewport={"width": 430, "height": 932})
    ready = lambda pg: pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    old.goto(URL + "?creature=" + CID); ready(old); r0 = saved().get("rev")
    call(f"api/creatures/{CID}/slots/back", {"material": sys.argv[2]}); r1 = saved().get("rev")
    expect(r1 == r0 + 1 and saved().get("surface_reset") is True, f"a new back moves the saved revision on ({r0} -> {r1}) and keeps the other parts ({[q['id'] for q in saved().get('parts', [])]})")
    old.evaluate("saveSoon()"); old.wait_for_function("!__lab.save.saving && __lab.save.state !== 'saving'", timeout=30_000); st = old.evaluate("__lab.save")
    expect(st["state"] == "error" and saved().get("rev") == r1, f"the page that loaded before it is refused ({st['state']}: {st['text'][:60]})")
    new = b.new_page(viewport={"width": 430, "height": 932}); new.goto(URL + "?creature=" + CID); ready(new)
    expect(new.evaluate("__lab.save.state") == "saved", "a page loaded after it opens the kept decorations as saved")
    new.evaluate("saveSoon()"); new.wait_for_function("!__lab.save.saving && __lab.save.state === 'saved'", timeout=30_000); s2 = saved()
    expect(s2.get("rev") == r1 + 1 and not s2.get("surface_reset") and all(type(q.get("hash")) is int for q in s2.get("parts", [])) and type(s2.get("hash")) is int,
           f"its save is a whole one again: revision {s2.get('rev')}, whole hash and a digest for each of {len(s2.get('parts', []))} parts")
    # the reviewer's case: after a reset, one kept part's stroke is blanked on disk -> must not open as a good editable restore
    call(f"api/creatures/{CID}/slots/back", {"material": sys.argv[3]}); s3 = saved(); q = s3["parts"][0]; stroke = DATA / CID / s3["dir"] / q["ops"][0]["stroke"]
    from PIL import Image
    keep = stroke.read_bytes(); Image.new("RGBA", Image.open(stroke).size, (0, 0, 0, 0)).save(stroke)
    pg = b.new_page(viewport={"width": 430, "height": 932}); pg.goto(URL + "?creature=" + CID); ready(pg); st = pg.evaluate("__lab.save")
    stroke.write_bytes(keep)
    expect(st["state"] == "error" and st["baked"], f"a kept part whose history no longer gives its saved layers is not opened as a good restore ({st['state']}, finished layers used: {st['baked']})")
    pg.goto(URL + "?creature=" + CID); ready(pg); expect(pg.evaluate("__lab.save.state") == "saved", "with the file back, it opens as saved again")
    b.close()
print("FAILED" if bad else "PASSED"); sys.exit(1 if bad else 0)
