"""Record the mixing film as it plays in the workshop: the tab's own picture and the sound the browser plays, together.

  python tools/duet_record.py --url http://127.0.0.1:8767/ --out out/e2e/duet_stella.mp4 --species stella --main wildflower_seed
                              [--pre horn:dry_twig] [--hold 45000] [--part back]

Nothing is added afterwards: the picture and the sound are taken from the tab while it plays (getDisplayMedia of this tab, with
its audio) and only re-packed as mp4. Free: shared kits ("저장해 둔 재료 그림 쓰기"); --hold keeps the request back in the page for
that many ms to show a long wait. Runs against the test server only."""
import base64
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL = opt("--url", "http://127.0.0.1:8767/")
OUT = Path(opt("--out")); OUT.parent.mkdir(parents=True, exist_ok=True)
SP, MAIN, PART, HOLD = opt("--species", "stella"), opt("--main", "grass_seed"), opt("--part", "back"), int(opt("--hold", "0"))
sys.stdout.reconfigure(encoding="utf-8")


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


cid = call("api/creatures", {"species": SP})["id"]
for q in (opt("--pre") or "").split(","):
    if q:
        s, m = q.split(":"); call(f"api/creatures/{cid}/slots/{s}", {"material": m, "reuse": True})
webm = OUT.with_suffix(".webm")
with sync_playwright() as pw, open(webm, "wb") as f:
    b = pw.chromium.launch(channel="msedge", headless=True, ignore_default_args=["--mute-audio"],
                           args=["--autoplay-policy=no-user-gesture-required", "--auto-accept-this-tab-capture", "--enable-features=TabCaptureAudio"])
    pg = b.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=1).new_page()
    pg.expose_function("__chunk", lambda s: f.write(base64.b64decode(s)) and None)
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.evaluate("document.getElementById('reuse').checked = true")
    if HOLD:
        pg.evaluate("""ms => { const f = window.fetch; let held = 0; window.fetch = (u, o) => { const make = o && o.method === 'POST' && /\\/(slots|kits)(\\/|$)/.test(String(u));
          if (make && !held) { held = 1; return new Promise(r => setTimeout(r, ms)).then(() => f(u, o)); } return f(u, o); }; }""", HOLD)
    ok = pg.evaluate("""async () => { try {
      const st = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: { suppressLocalAudioPlayback: true }, preferCurrentTab: true, selfBrowserSurface: 'include', systemAudio: 'exclude' });
      const rec = new MediaRecorder(st, { mimeType: 'video/webm;codecs=vp9,opus', videoBitsPerSecond: 3500000, audioBitsPerSecond: 160000 }); let q = Promise.resolve();
      rec.ondataavailable = e => { q = q.then(async () => { const u = new Uint8Array(await e.data.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); await window.__chunk(btoa(s)); }); };
      window.__stop = () => new Promise(r => { rec.onstop = () => q.then(() => { st.getTracks().forEach(t => t.stop()); r(true); }); rec.stop(); });
      rec.start(500); return st.getTracks().map(t => t.kind + ':' + t.label.slice(0, 12)).join(', '); } catch (e) { return 'ERR ' + e; } }""")
    print("capture:", ok)
    pg.wait_for_timeout(800)
    pg.click("[data-testid=open-livly]"); pg.wait_for_timeout(700); pg.click("[data-testid=to-workshop]"); pg.wait_for_timeout(900)
    pg.click(f"[data-testid=part-{PART}]"); pg.wait_for_function("!__lab.bench.moving"); pg.wait_for_timeout(700)
    pg.click("[data-testid=slot-main]"); pg.wait_for_timeout(700); pg.click(f"[data-testid=tray-{MAIN}]"); pg.wait_for_timeout(1100)
    t0 = time.time(); pg.click("[data-testid=mix-go]")
    pg.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=HOLD + 90_000)
    c = pg.evaluate("__lab.cut"); log = pg.evaluate("MixDuetSound.log")
    pg.wait_for_timeout(1500); pg.click("[data-testid=cut-done]"); pg.wait_for_timeout(2200)
    pg.evaluate("window.__stop()")
    print(f"film {time.time() - t0 - 3.7:.1f}s, laps added {c['loops']}, outcome {c['outcome']['state']}, audio {c['audio']['context']}, pieces {[e['name'] for e in log]}")
    b.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-r", "30", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-c:a", "aac", "-b:a", "160k", str(OUT)], check=True)
webm.unlink()
print(OUT)
