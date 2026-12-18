"""Each species as it comes out of the cage, for the Livly swap window: assets/island/livly_<species>.png.

  python tools/make_livly_thumbs.py [BASE_URL]

Needs a running server (no image API call: a fresh Livly of each species is opened and its own portrait is saved).
Point it at a scratch data folder: it creates one creature per species."""
import base64
import json
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8767"


def post(path, body):
    req = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))


if __name__ == "__main__":
    species = [s["id"] for s in json.load(urllib.request.urlopen(BASE + "/api/catalog"))["species"]]
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 430, "height": 932})
        for sp in species:
            cid = post("/api/creatures", {"species": sp})["id"]
            page.goto(f"{BASE}/?creature={cid}"); page.wait_for_function("window.__lab && __lab.ready")
            page.wait_for_timeout(500)
            url = page.evaluate("__lab.portrait()")
            out = ROOT / "assets" / "island" / f"livly_{sp}.png"
            out.write_bytes(base64.b64decode(url.split(",", 1)[1])); print(sp, out.stat().st_size)
        b.close()
