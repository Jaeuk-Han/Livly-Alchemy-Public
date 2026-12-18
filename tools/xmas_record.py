"""Record the workshop as it plays in the browser tab (picture and the tab's own sound together), for the demo film.

  python tools/xmas_record.py --url http://127.0.0.1:8768/ --data <ALCHEMY_DATA> --from <stage 3 creature> --out out/e2e/xmas/swap.mp4 --do swap [--size large]
  python tools/xmas_record.py --url ... --creature <id> --out out/e2e/xmas/walk_s3.mp4 --do walk

swap: a copy of the stage-3 creature; the highest bellflower is tapped and changed for a star, every step a real pointer event.
walk: the creature walking in the workshop. Nothing is added afterwards; the webm from the tab is only re-packed as mp4."""
import base64, json, shutil, subprocess, sys, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright

args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
URL, OUT, DO, SIZE = opt("--url", "http://127.0.0.1:8768/"), Path(opt("--out")), opt("--do", "swap"), opt("--size", "large")
OUT.parent.mkdir(parents=True, exist_ok=True); sys.stdout.reconfigure(encoding="utf-8")
cid = opt("--creature")
if DO == "swap":
    DATA = Path(opt("--data")) / "creatures"; cid = f"stella_{uuid.uuid4().hex[:8]}"; shutil.copytree(DATA / opt("--from"), DATA / cid)
    f = DATA / cid / "creature.json"; c = json.loads(f.read_text(encoding="utf-8")); c["name"] = cid; f.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
webm = OUT.with_suffix(".webm")
with sync_playwright() as pw, open(webm, "wb") as f:
    b = pw.chromium.launch(channel="msedge", headless=True, ignore_default_args=["--mute-audio"],
                           args=["--autoplay-policy=no-user-gesture-required", "--auto-accept-this-tab-capture", "--enable-features=TabCaptureAudio"])
    pg = b.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=1).new_page()
    pg.expose_function("__chunk", lambda s: f.write(base64.b64decode(s)) and None)
    pg.goto(URL + "?creature=" + cid); pg.wait_for_function("window.__lab && __lab.ready && !__lab.save.saving", timeout=30_000)
    pg.evaluate("document.getElementById('reuse').checked = true")
    print("capture:", pg.evaluate("""async () => { try {
      const st = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: { suppressLocalAudioPlayback: true }, preferCurrentTab: true, selfBrowserSurface: 'include', systemAudio: 'exclude' });
      const rec = new MediaRecorder(st, { mimeType: 'video/webm;codecs=vp9,opus', videoBitsPerSecond: 4500000, audioBitsPerSecond: 160000 }); let q = Promise.resolve();
      rec.ondataavailable = e => { q = q.then(async () => { const u = new Uint8Array(await e.data.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); await window.__chunk(btoa(s)); }); };
      window.__stop = () => new Promise(r => { rec.onstop = () => q.then(() => { st.getTracks().forEach(t => t.stop()); r(true); }); rec.stop(); });
      rec.start(500); return st.getTracks().map(t => t.kind).join(', '); } catch (e) { return 'ERR ' + e; } }"""))
    w = lambda ms: pg.wait_for_timeout(ms)
    w(800); pg.click("[data-testid=open-livly]"); w(700); pg.click("[data-testid=to-workshop]"); w(1500)
    if DO == "walk":
        pg.click("#motion [data-clip=walk]"); w(7000)
    else:
        pg.click("[data-testid=part-back]"); pg.wait_for_function("!__lab.bench.moving"); w(900)
        pg.click("[data-testid=slot-second]"); w(900); pg.click("[data-testid=tray-star_ornament]"); w(1100)
        pg.click("[data-testid=kind-swap]"); pg.wait_for_function("!__lab.bench.moving"); pg.evaluate("window.scrollTo(0, 0)"); w(1200)
        pts = [o for o in pg.evaluate("__lab.objectPoints()") if o["material"] == "white_bellflower"]; top = min(pts, key=lambda o: o["root_y"] - o["height"])
        pg.mouse.move(top["x"] + 60, top["y"] + 80); pg.mouse.move(top["x"], top["y"], steps=14); w(300); pg.mouse.click(top["x"], top["y"])
        pg.wait_for_function("__lab.picked === 1 && __lab.swap && __lab.swap.piece", timeout=15_000); w(1600)
        if SIZE != "mid":
            pg.click(f"[data-testid=swap-{SIZE}]"); w(1600)
        print("plan:", json.dumps({k: v for k, v in pg.evaluate("__lab.swap").items() if k in ("posture", "scale", "seen", "notes", "warn")}, ensure_ascii=False))
        pg.click("[data-testid=mix-go]"); pg.wait_for_selector("[data-testid=cut-done]", state="visible", timeout=120_000); w(1500); pg.click("[data-testid=cut-done]")
        pg.wait_for_function("!__lab.save.saving", timeout=60_000); w(1200); pg.click("[data-testid=part-whole]"); w(2500)
        print("check:", json.dumps({k: v for k, v in pg.evaluate("__lab.check").items() if "outside" in k}), "| film", pg.evaluate("__lab.cut.outcome"), "| status", pg.inner_text("#status")[:60])
    pg.evaluate("window.__stop()"); b.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-r", "30", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:a", "aac", "-b:a", "160k", str(OUT)], check=True)
webm.unlink(); print("CREATURE", cid); print(OUT)
