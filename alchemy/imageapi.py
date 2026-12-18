"""Minimal client for the image edit endpoint (stdlib only).

Reads the key from OPENAI_API_KEY. `edit()` covers both uses here: generating
from a silhouette guide (no mask) and inpainting (mask given).
"""
from __future__ import annotations

import base64
import threading
import io
import json
import os
import sys
import urllib.error
import urllib.request
import re
import time
import uuid

from PIL import Image

URL = "https://api.openai.com/v1/images/edits"
MODELS = ["gpt-image-2", "gpt-image-1.5", "gpt-image-1"]  # tried in order; the first one the key can use wins


CALLS = 0
# Parameters a model answered HTTP 400 to (seen 2026-12-12); more are learned while the process runs.
# The seeds are what out/server*.log showed on that day; if a model starts taking the parameter, remove its entry here.
REFUSED: dict[str, frozenset[str]] = {m: frozenset({"input_fidelity"}) for m in ("gpt-image-2", "gpt-image-2.6-flare", "gpt-image-2.6-sunburst")}
_REFUSED_LOCK = threading.Lock()


class ApiError(RuntimeError):
    def __init__(self, status: int, body: dict):
        self.status, self.body = status, body
        super().__init__(f"HTTP {status}: {json.dumps(body, ensure_ascii=False)[:600]}")

    @property
    def message(self) -> str:
        return str((self.body.get("error") or {}).get("message", ""))


def _png_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def api_mask(mask: Image.Image) -> Image.Image:
    """Our masks are L images with 255 = edit. The API wants alpha 0 = edit."""
    rgba = Image.new("RGBA", mask.size, (0, 0, 0, 255))
    rgba.putalpha(mask.point(lambda v: 0 if v >= 128 else 255))
    return rgba


def _post(fields: dict[str, str], files: list[tuple[str, str, bytes]]) -> dict:
    boundary = uuid.uuid4().hex
    body = io.BytesIO()
    for k, v in fields.items():
        body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for name, filename, data in files:
        body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                   f'Content-Type: image/png\r\n\r\n'.encode())
        body.write(data)
        body.write(b"\r\n")
    body.write(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(URL, data=body.getvalue(), method="POST", headers={
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    global CALLS
    CALLS += 1                                  # every request that leaves for the image API is counted
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {"error": {"message": raw[:600]}}
        raise ApiError(e.code, payload) from None


def edit(prompt: str, image, mask: Image.Image | None = None, *,
         size: str = "1024x1024", quality: str = "high", model: str | None = None,
         background: str = "opaque", complexity: str | None = None) -> tuple[Image.Image, dict]:
    """Return (image, meta). `image` is one image or a list (reference images).
    `mask` is an L image, 255 = area to repaint."""
    images = image if isinstance(image, (list, tuple)) else [image]
    name = "image" if len(images) == 1 else "image[]"
    files = [(name, f"image{i}.png", _png_bytes(im.convert("RGBA"))) for i, im in enumerate(images)]
    if mask is not None:
        files.append(("mask", "mask.png", _png_bytes(api_mask(mask))))
    last = None
    for m in ([model] if model else MODELS):
        fields = {"model": m, "prompt": prompt, "size": size, "quality": quality,
                  "input_fidelity": "high", "background": background, "output_format": "png"}
        if complexity:
            fields["complexity"] = complexity
        with _REFUSED_LOCK:                         # this request's own view: another thread may learn a refusal meanwhile
            known = tuple(REFUSED.get(m, ()))
        gone: list[str] = [k for k in known if fields.pop(k, None) is not None]      # refused before by this model: not sent again
        t0 = time.time()
        for _ in range(5):
            try:
                t_call = time.time()
                res = _post(fields, files)
            except ApiError as e:
                last = e
                print(f"[imageapi] {m}: HTTP {e.status} {re.sub(r'sk-[A-Za-z0-9_*.-]+', 'sk-…', e.message[:160])}", file=sys.stderr)
                dropped = [k for k in ("input_fidelity", "background", "output_format", "complexity") if k in fields and k in e.message]
                if e.status == 400 and dropped:
                    for k in dropped:
                        fields.pop(k)
                    # remembered only when the model says the parameter itself is not supported; a bad value or a bad
                    # combination is this request's problem and must not switch the parameter off for later ones
                    lasting = [k for k in dropped if re.search(rf"does not support the '{k}' parameter|[Uu]nknown parameter:? '?{k}", e.message)]
                    if lasting:
                        with _REFUSED_LOCK:
                            REFUSED[m] = frozenset(REFUSED.get(m, ())) | frozenset(lasting)
                    gone += dropped
                    continue
                break
            im = Image.open(io.BytesIO(base64.b64decode(res["data"][0]["b64_json"])))
            im = im.convert("RGBA" if fields.get("background") == "transparent" else "RGB")
            gone = sorted(set(gone))                 # what this request left out or had refused
            meta = {"model": m, "params": {k: v for k, v in fields.items() if k not in ("prompt", "model")},
                    "usage": res.get("usage"), "masked": mask is not None, "inputs": len(images),
                    "params_refused_by_model": gone,
                    "api_seconds": round(time.time() - t_call, 2),          # the call that returned the image
                    "api_seconds_with_retries": round(time.time() - t0, 2)}
            return im, meta
        if last is not None and last.status not in (400, 403, 404):
            break
    raise last
