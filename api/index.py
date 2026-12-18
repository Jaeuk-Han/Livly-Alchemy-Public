"""The workshop as one Vercel Function (a trial deployment: nothing is kept for long).

A function's files are read-only, so everything the workshop writes goes to the instance's temporary folder: the creatures, the
wallet and the kits that are drawn. Requests are spread over several instances, each with a folder of its own, so the
creatures and the wallet are copied through a shared store around every request (deploy/mirror.py). On a host with one
long-lived process and a disk the same server runs unchanged: ALCHEMY_DATA points at the disk.
The image API key is the OPENAI_API_KEY environment variable of the project, never a file here."""
import io
import os
import re
import secrets
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.gettempdir()) / "alchemy"
TMP.mkdir(parents=True, exist_ok=True)
if not (TMP / "kits").exists():
    shutil.copytree(ROOT / "assets" / "kits", TMP / "kits")
os.environ["ALCHEMY_DATA"] = str(TMP)
# The hosts this deployment answers on, as the platform names them (its own address and the project's fixed one).
_hosts = [os.environ.get(k) for k in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")]
os.environ.setdefault("ALCHEMY_PUBLIC_HOST", "|".join(re.escape(h) for h in _hosts if h) or r"(?!)")
sys.path.insert(0, str(ROOT))

from alchemy import kits, server, wallet  # noqa: E402
from deploy import mirror  # noqa: E402

kits.KITS = TMP / "kits"                                # kits drawn here are written next to the ones that came with the deployment
mirror.ship(ROOT / "assets" / "species", ROOT / "assets" / "kits")      # what every instance has already: never sent to the store

# Every browser has an island and a wallet of its own: a cookie names the visitor, and the folder the server reads and writes
# is that visitor's for the length of the request. The server's own code is unchanged: it is handed paths that look it up.
NOW = threading.local()
VISITOR = re.compile(r"(?:^|;\s*)aid=([a-f0-9]{32})(?:;|$)")
HELD = re.compile(r"(?:^|;\s*)rev=(\d{20})(?:;|$)")
COOKIE = "Path=/; Max-Age=2592000; HttpOnly; Secure; SameSite=Lax"


def home(vid: str) -> Path:
    d = TMP / "v" / vid
    if not (d / "wallet.json").exists():                # new here: a full wallet, until the shared copy is brought in
        (d / "creatures").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "deploy" / "seed" / "wallet.json", d / "wallet.json")
    return d


class Scoped:
    """A path that is the current visitor's each time it is used."""
    def __init__(self, leaf): self._leaf = leaf
    def _p(self): return home(getattr(NOW, "vid", None) or "0" * 32) / self._leaf
    def __getattr__(self, name): return getattr(self._p(), name)
    def __truediv__(self, other): return self._p() / other
    def __fspath__(self): return os.fspath(self._p())
    def __str__(self): return str(self._p())


server.DATA = Scoped("creatures")
wallet.FILE = Scoped("wallet.json")


class handler(server.Handler):
    def parse_request(self):
        """Every address is rewritten to this function (vercel.json), which hands the address asked for on as `__path`."""
        ok = super().parse_request()
        if ok:
            u = urlsplit(self.path); q = parse_qsl(u.query, keep_blank_values=True)
            asked = [v for k, v in q if k == "__path"]
            if asked:
                rest = urlencode([(k, v) for k, v in q if k != "__path"])
                self.path = "/" + asked[0].lstrip("/") + ("?" + rest if rest else "")
        return ok

    def end_headers(self):
        if getattr(self, "_greet", None):               # a browser seen for the first time is given its name
            self.send_header("Set-Cookie", f"aid={self._greet}; {COOKIE}"); self._greet = None
        super().end_headers()

    def _shared(self, do):
        """The instance's folder is brought up to date first; what the request wrote is put out before the answer is sent."""
        ck = self.headers.get("Cookie") or ""; m = VISITOR.search(ck); held = HELD.search(ck)
        vid = m[1] if m else secrets.token_hex(16); self._greet = None if m else vid
        NOW.vid = vid; data = home(vid)
        kept = self.path.split("?")[0].startswith(("/api/", "/files/"))
        if not kept:
            return do()
        try:
            mirror.before(data, vid, held[1] if held and m else None)
        except Exception as e:
            sys.stderr.write(f"[mirror] in {type(e).__name__} {e}\n")
        if not self.path.startswith("/api/"):
            return do()
        out, self.wfile = self.wfile, io.BytesIO()
        try:
            do()
        finally:
            body, self.wfile = self.wfile.getvalue(), out
            try:
                rev = mirror.after(data, vid)
                if rev:                                 # the browser carries the name of its newest revision to whichever instance is next
                    body = body.replace(b"\r\n", f"\r\nSet-Cookie: rev={rev}; {COOKIE}\r\n".encode(), 1)
            except Exception as e:
                sys.stderr.write(f"[mirror] out {type(e).__name__} {e}\n")
            self.wfile.write(body)

    def do_GET(self):
        self._shared(super().do_GET)

    def do_POST(self):
        self._shared(super().do_POST)
