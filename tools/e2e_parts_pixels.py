"""One decoration on a replaced part is recoloured; the rendered Livly before and after is compared pixel by pixel in the
same pose, apart from the app's own count. Every changed pixel must lie on the tapped piece. The edit is undone afterwards.
No image API call. Exits 1 on failure.

  python tools/e2e_parts_pixels.py --creature ID --part tail [--tint grass_seed] [--url http://127.0.0.1:8766/]
Out: out/e2e/parts/pixels_<creature>/ (before.png, after.png, diff.png)."""
import base64
import io
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL, CID, PART, TINT = opt("--url", "http://127.0.0.1:8766/"), opt("--creature"), opt("--part", "tail"), opt("--tint", "grass_seed")
OUT = ROOT / "out" / "e2e" / "parts" / f"pixels_{CID}"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
calls = lambda: json.loads(urllib.request.urlopen(URL + "api/stats").read())["image_api_calls"]
fails = []

# a page point on a piece that really shows: on a texel the piece owns, with nothing drawn in front of it (a tail runs behind
# the body). None when the whole piece is hidden in this pose.
VISIBLE = """([op, rx, ry]) => { const O = objects(), idx = O.list.findIndex(o => o.op === op && o.piece.root[0] === rx && o.piece.root[1] === ry); if (idx < 0) return null;
  const m = layerMatrix(matL, world), r = cv.getBoundingClientRect(), k = r.width / W, front = mk(W, H), fx = front.getContext('2d'); let after = false;
  for (const l of layers) { if (l === matL) { after = true; continue; } if (!after || l.hidden || SURF_OF.get(l) === cur) continue; setM(fx, layerMatrix(l, world)); fx.drawImage(source(l), 0, 0); }
  fx.setTransform(1, 0, 0, 1, 0, 0); const fd = fx.getImageData(0, 0, W, H).data;
  const open = (x, y) => { const q = pt(m, x + .5, y + .5), sx = Math.round(q[0]), sy = Math.round(q[1]); return sx >= 0 && sy >= 0 && sx < W && sy < H && fd[(sy * W + sx) * 4 + 3] === 0 ? q : null; };
  let best = null, bd = -1;
  for (let i = 0; i < O.owner.length; i++) if (O.owner[i] === idx) { const x = i % LW, y = (i - x) / LW, q = open(x, y); if (!q) continue; let c = 0;
    for (let dy = -6; dy <= 6; dy += 2) for (let dx = -6; dx <= 6; dx += 2) { const xx = x + dx, yy = y + dy; if (xx >= 0 && xx < LW && yy >= 0 && yy < LH && O.owner[yy * LW + xx] === idx && open(xx, yy)) c++; }
    if (c > bd) { bd = c; best = q; } }
  return best ? { x: r.left + best[0] * k, y: r.top + best[1] * k } : null; }"""


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


# both frames are drawn in one fixed view (the bench's whole view, no dimming): the stage itself zooms and dims between the two moments
PIN = "const sv = VIEW, sd = DIM, an = VANIM; VANIM = null; DIM = 0; setView(BENCH_VIEW); const w = pose('walk', 0.2); try { %s } finally { DIM = sd; setView(sv); VANIM = an; }"
FRAME = "(() => { " + PIN % "const c = mk(W, H), x = c.getContext('2d'); drawCreature(x, w); return c.toDataURL('image/png');" + " })()"
# the tapped piece alone (the texels it shows, and its own soft edge where no other object shows), drawn through the same
# matrix as the layer it sits on: where a change is allowed. A texel another object shows is never allowed.
MASK = "(() => { " + PIN % """const O = objects(), one = mk(LW, LH); drawPieces(one, [...picked]); const d = one.getContext('2d').getImageData(0, 0, LW, LH).data;
  const allow = new Uint8Array(LW * LH); let hard = 0, soft = 0;
  for (let i = 0; i < O.owner.length; i++) { const own = O.owner[i]; if (own >= 0 && picked.has(O.list[own].piece)) { allow[i] = 1; hard++; }
    else if (own < 0 && d[i * 4 + 3] > 0) { allow[i] = 1; soft++; } }      // its own faint edge texels: drawn by this piece, shown by no other object
  window.__allow = { id: cur.id, allow, hard, soft };
  // where those texels reach on screen, through the app's own drawing: the frame with them painted one colour, then another
  const shots = []; for (const cv2 of [cur.matC, cur.effC]) { const x2 = cv2.getContext('2d'), keep = x2.getImageData(0, 0, LW, LH);
    for (const col of [[255, 0, 255], [0, 255, 0]]) { const im = new ImageData(new Uint8ClampedArray(keep.data), LW, LH);
      for (let i = 0; i < allow.length; i++) if (allow[i]) { im.data[i * 4] = col[0]; im.data[i * 4 + 1] = col[1]; im.data[i * 4 + 2] = col[2]; im.data[i * 4 + 3] = 255; }
      x2.putImageData(im, 0, 0); const c = mk(W, H), x = c.getContext('2d'); drawCreature(x, w); shots.push(c.toDataURL('image/png')); }
    x2.putImageData(keep, 0, 0); }
  return shots;""" + " })()"
# every layer canvas of the Livly, texel by texel: the exact record of what an edit touched
KEEP = "window.__tx0 = surfs().map(sf => ({ id: sf.id, mat: new Uint8ClampedArray(texels(sf.matC)), eff: new Uint8ClampedArray(texels(sf.effC)) })); __tx0.length"
COUNT = """(() => { let inside = 0, outside = 0; const now = surfs();
  if (now.length !== __tx0.length) return { inside: -1, outside: -1 };
  now.forEach((sf, n) => { const a = __tx0[n]; for (const [k, c] of [['mat', sf.matC], ['eff', sf.effC]]) { const d = texels(c), o = a[k];
    if (d.length !== o.length) { outside += 1e9; continue; }
    for (let i = 0; i < d.length; i += 4) if (d[i] !== o[i] || d[i + 1] !== o[i + 1] || d[i + 2] !== o[i + 2] || d[i + 3] !== o[i + 3]) { if (sf.id === __allow.id && __allow.allow[i >> 2]) inside++; else outside++; } } });
  return { inside, outside, layers: now.length * 2 }; })()"""
png = lambda s: np.asarray(Image.open(io.BytesIO(base64.b64decode(s.split(",", 1)[1]))).convert("RGBA")).astype(int)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 430, "height": 932})
    page.add_init_script("localStorage.setItem('livlyDev', '1')")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lab = lambda expr: page.evaluate(f"window.__lab.{expr}")
    idle = lambda: page.wait_for_function("!document.body.classList.contains('busy') && !window.__lab.save.saving", timeout=120_000)
    page.goto(URL + "?creature=" + CID); page.wait_for_function("window.__lab && window.__lab.ready && !window.__lab.save.saving", timeout=30_000)
    page.click("[data-testid=open-livly]"); page.click("[data-testid=to-workshop]"); page.wait_for_timeout(600)
    page.click(f"[data-testid=part-{PART}]"); page.wait_for_function("!__lab.bench.moving")
    page.click("[data-testid=tool-brush]"); page.wait_for_function("!__lab.bench.moving"); page.click("[data-testid=mode-object]")
    page.evaluate("window.scrollTo(0, 0); __lab.setPose('walk', 0.2)"); page.wait_for_timeout(150)
    for sfc in [p for p in lab("parts()") if p["slot"] == PART]:
        lab(f"usePart('{sfc['id']}')")
        added = [o for o in lab("objectPoints()") if o["op"] and o["op"] > 0]
        if added:
            break
    spots = [(o, page.evaluate(VISIBLE, [o["op"], o["root_x"], o["root_y"]])) for o in added]
    o, at = next((o, p) for o, p in spots if p)          # a piece that shows, tapped where it shows
    page.mouse.move(at["x"], at["y"]); page.mouse.down(); page.mouse.move(at["x"] + 2, at["y"] + 1, steps=2); page.mouse.up()
    expect(lab("picked") == 1, f"one piece is picked by a real tap on {sfc['id']} ({lab('picked')} picked of {len(added)} placed)")
    before, h0, e0, c0 = png(page.evaluate(FRAME)), lab("backHash()"), lab("edits"), calls()
    m = [png(s) for s in page.evaluate(MASK)]; mask = (m[0] != m[1]).any(axis=2) | (m[2] != m[3]).any(axis=2)
    expect(int((png(page.evaluate(FRAME)) != before).sum()) == 0, "measuring the piece's reach left the picture as it was")
    page.evaluate(KEEP)
    tex = page.evaluate("({ hard: __allow.hard, soft: __allow.soft })")
    page.click("[data-testid=slot-second]"); page.click(f"[data-testid=tray-{TINT}]"); page.click("[data-testid=kind-tone]"); page.click("[data-testid=mix-go]"); idle()
    after, tc = png(page.evaluate(FRAME)), page.evaluate(COUNT)
    t_in, t_out = tc["inside"], tc["outside"]
    expect(t_in > 0 and t_out == 0, f"layer texels compared on every part ({tc.get('layers')} layers): {t_out} changed outside the tapped piece, {t_in} inside it")
    changed = (before != after).any(axis=2)
    inside, outside = int((changed & mask).sum()), int((changed & ~mask).sum())
    Image.fromarray(before.astype("uint8")).save(OUT / "before.png"); Image.fromarray(after.astype("uint8")).save(OUT / "after.png")
    d = np.zeros(before.shape[:2] + (3,), "uint8") + 255; d[mask] = (200, 225, 255); d[changed & mask] = (0, 120, 60); d[changed & ~mask] = (255, 0, 0)
    ys, xs = np.where(mask); Image.fromarray(d).crop((max(0, xs.min() - 150), max(0, ys.min() - 150), xs.max() + 150, ys.max() + 150)).save(OUT / "diff.png")
    expect(lab("edits") == e0 + 1 and inside > 0, f"the recolour changed the picture on the piece ({inside} px of {int(mask.sum())} px of the piece)")
    expect(outside == 0, f"same pose, rendered frames compared: {outside} px changed outside the tapped piece (frame {before.shape[1]}x{before.shape[0]})")
    page.click("[data-testid=tool-brush]") if page.locator("[data-testid=undo]").is_hidden() else None
    page.click("[data-testid=undo]"); page.click("[data-testid=ask-yes]"); idle()
    back = png(page.evaluate(FRAME))
    expect(lab("edits") == e0 and lab("backHash()") == h0 and int((back != before).sum()) == 0, f"undo: the rendered frame is the one before the edit ({int((back != before).any(axis=2).sum())} px differ)")
    expect(calls() == c0, "no image API call")
    expect(not errors, f"no page errors ({errors})")
    browser.close()
print("FAILED" if fails else "PASSED", CID, PART, {"changed_inside_px": inside, "changed_outside_px": outside, "piece_texels": tex, "texels_changed_inside": t_in, "texels_changed_outside": t_out})
sys.exit(1 if fails else 0)
