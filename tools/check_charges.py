"""Fruit charging rules, checked against the server functions with a stand-in image API (no paid calls).

  python tools/check_charges.py

Uses a temporary data folder and wallet. Exits 1 when any rule is broken:
main fruit 2 per part, secondary 1 only when chosen or replaced, drawing again free, charged once
when the result is applied (saved), never on failure, retry, repeat or refresh."""
import base64
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alchemy import imageapi, kits, server, wallet  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
tmp = Path(tempfile.mkdtemp(prefix="charges_"))
server.DATA = tmp / "creatures"
server.DATA.mkdir()
wallet.FILE = tmp / "wallet.json"
fails = []
calls = {"n": 0, "fail": False}


def fake_edit(prompt, image, mask=None, **kw):          # stands in for the image API
    calls["n"] += 1
    if calls["fail"]:
        raise imageapi.ApiError(500, {"error": {"message": "stand-in failure"}})
    im = (image if isinstance(image, Image.Image) else image[0]).convert("RGB").copy()
    px = np.asarray(im).copy()
    px[380:520, 300:520] = (250, 40, 200)               # something new, well inside the test selection
    return Image.fromarray(px), {"model": kw.get("model"), "params": {}, "api_seconds": 0.0, "params_refused_by_model": []}


imageapi.edit = fake_edit


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def fruits():
    return dict(wallet.view()["fruits"])


def url(im):
    b = io.BytesIO(); im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def crop_body(mix):
    frame = Image.new("RGB", (1024, 1024), (140, 140, 140))
    sel = Image.new("L", (1024, 1024), 0); sel.paste(255, (250, 330, 570, 570))
    return {"mix": mix, "backdrop": [140, 140, 140], "frame": url(frame), "bare": url(frame), "mask": url(sel)}


def save(cid, ops, rev):
    c = json.loads((server.DATA / cid / "creature.json").read_text(encoding="utf-8"))
    size = next(l for l in c["layers"] if l["id"] == "back:material")["size"]
    blank = url(Image.new("RGBA", tuple(size)))
    return server.save_state(cid, {"rev": rev, "hash": 1, "material_png": blank, "effect_png": blank,
                                   "ops": [{"material": "grass_seed", "method": "inpaint", "margin": 45, "pieces": [], "stroke": blank,
                                            "patch": blank, "mix": o["mix"], "overlay": o["overlay"], "charge": o["charge"]["token"]} for o in ops]})


wallet.reset()
start = fruits()
cid = server.new_creature("stella")["id"]

# --- main fruit: 2 per part, once per request
server.fill_slot(cid, "back", "grass_seed", True, "req-back-0001")
expect(fruits()["grass_seed"] == start["grass_seed"] - 2, "first alchemy takes 2 of the main fruit")
r = server.fill_slot(cid, "back", "grass_seed", True, "req-back-0001")
expect(r["slot"].get("repeated") and fruits()["grass_seed"] == start["grass_seed"] - 2, "the same request again takes nothing")
server.fill_slot(cid, "horn", "dry_twig", True, "req-horn-0001")
expect(fruits()["dry_twig"] == start["dry_twig"] - 2 and fruits()["grass_seed"] == start["grass_seed"] - 2, "another part takes its own main fruit only")

# --- a failed drawing takes nothing
before, calls["fail"] = fruits(), True
try:
    server.fill_slot(cid, "back", "white_bellflower", False, "req-back-fail")
    expect(False, "a failing image API raises")
except imageapi.ApiError:
    expect(fruits() == before, "a failed first alchemy takes nothing")
calls["fail"] = False
expect(not kits.kit_dir("white_bellflower", "back", server.DATA / cid / "kits").exists(), "a failed kit is not kept")

# --- secondary fruit: nothing until the applied result is saved
mixA = {"secondary": "white_bellflower", "mode": "trait", "attr": "color"}
before = fruits()
a1 = server.inpaint(cid, crop_body(mixA))
expect(a1["charge"]["amount"] == 1 and fruits() == before, "drawing with a new secondary fruit quotes 1 and takes nothing yet")
calls["fail"] = True
try:
    server.inpaint(cid, crop_body(mixA)); expect(False, "a failing image API raises")
except imageapi.ApiError:
    expect(fruits() == before, "a failed drawing takes nothing")
calls["fail"] = False
a2 = server.inpaint(cid, crop_body(mixA))                # retry after the failure
expect(fruits() == before, "a retry takes nothing until it is applied")
s1 = save(cid, [a2], json.loads((server.DATA / cid / "creature.json").read_text(encoding="utf-8")).get("rev_base", 0))     # the revision a page gets when it loads now
expect(fruits()["white_bellflower"] == before["white_bellflower"] - 1, "saving the applied result takes 1 of the secondary fruit")
s2 = save(cid, [a2], s1["rev"])                          # autosave again, or the page saving after a refresh
expect(fruits()["white_bellflower"] == before["white_bellflower"] - 1, "saving the same result again takes nothing")
server.bundle(cid); server.bundle(cid)                   # refresh
expect(fruits()["white_bellflower"] == before["white_bellflower"] - 1, "opening the creature again takes nothing")

# --- drawing again with the same two fruits is free, whatever the mode or property
rev = s2["rev"]
for mix in ({"secondary": "white_bellflower", "mode": "trait", "attr": "texture"}, {"secondary": "white_bellflower", "mode": "trait", "attr": "form"},
            {"secondary": "white_bellflower", "mode": "look"}, mixA):
    r = server.inpaint(cid, crop_body(mix))
    rev = save(cid, [a2, r], rev)["rev"]
    expect(r["charge"]["amount"] == 0 and fruits()["white_bellflower"] == before["white_bellflower"] - 1,
           f"same two fruits again ({mix['mode']}{'/' + mix['attr'] if mix.get('attr') else ''}) is free")

# --- replacing the secondary fruit takes 1 of the new one
mixB = {"secondary": "wildflower_seed", "mode": "look"}
b1 = server.inpaint(cid, crop_body(mixB))
b2 = server.inpaint(cid, crop_body(mixB))                # drawn twice before saving, both applied
rev = save(cid, [a2, b1, b2], rev)["rev"]
expect(fruits()["wildflower_seed"] == start["wildflower_seed"] - 1 and fruits()["white_bellflower"] == before["white_bellflower"] - 1,
       "a replaced secondary fruit takes 1 of the new fruit, once even when applied twice")
c = json.loads((server.DATA / cid / "creature.json").read_text(encoding="utf-8"))
expect(c["recipe"]["back"]["secondary"] == "wildflower_seed" and c["recipe"]["back"]["spent"] == {"main": 2, "secondary": 2},
       "the recipe records the secondary fruit and what was spent")
expect(c["saved"]["ops"][1]["mix"] == mixB | {"attr": None}, "the saved edit keeps how the secondary fruit was used")

# --- not enough fruits: refused before drawing
w = json.loads(wallet.FILE.read_text(encoding="utf-8")); w["fruits"]["seashell"] = 0; w["fruits"]["cat_grass"] = 1
wallet.FILE.write_text(json.dumps(w), encoding="utf-8")
n = calls["n"]
for what, f in (("secondary", lambda: server.inpaint(cid, crop_body({"secondary": "seashell", "mode": "look"}))),
                ("main", lambda: server.fill_slot(cid, "back", "cat_grass", False, "req-back-short"))):
    try:
        f(); expect(False, f"a short wallet refuses ({what})")
    except wallet.Short as e:
        expect(calls["n"] == n, f"a short wallet refuses before any drawing ({what}): {e}")

# --- a result that could not be saved is not paid
w = json.loads(wallet.FILE.read_text(encoding="utf-8")); w["fruits"]["seashell"] = 2
wallet.FILE.write_text(json.dumps(w), encoding="utf-8")
d1 = server.inpaint(cid, crop_body({"secondary": "seashell", "mode": "look"}))
try:
    save(cid, [a2, d1], rev - 1); expect(False, "a stale save is refused")
except server.Conflict:
    expect(fruits()["seashell"] == 2, "a refused save takes nothing")
real = server.rig.save_creature
def broken(*a, **k): raise OSError(28, "No space left on device")
server.rig.save_creature = broken
try:
    save(cid, [a2, d1], rev); expect(False, "a failing disk raises")
except OSError:
    expect(fruits()["seashell"] == 2, "a save that failed on disk gives the fruit back")
server.rig.save_creature = real
save(cid, [a2, d1], rev)
expect(fruits()["seashell"] == 1, "the same result saved later is paid once")

shutil.rmtree(tmp, ignore_errors=True)
print("PASSED" if not fails else f"FAILED ({len(fails)})")
sys.exit(1 if fails else 0)
