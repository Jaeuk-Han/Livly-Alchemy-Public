"""A shared copy of what the workshop keeps, for a host that runs it on several instances at once (Vercel Functions).

The server keeps creatures and the wallet as files in one folder, and each instance has a folder of its own. So a visitor's
folder (creatures + wallet; api/index.py names the visitor with a cookie) is described in a store all instances see (Redis
over HTTP, Upstash):

  m:<visitor>:<revision>   the folder at that revision: every file's path and the hash of what is in it
  b:<hash>                 a file's bytes, once, whoever has it

Most of a creature is what the deployment already carries (a species' own layers, the kits that came with it): those files
are named by hash only and are copied from the deployment, never sent. What is sent is what the visitor made.

The browser carries the name of its newest revision in a second cookie. An instance that already holds that revision asks
the store nothing; one that is behind reads that revision and fetches the files it lacks. A request that wrote sends the
files that are new and one new revision.

One player per browser is assumed: two requests of one visitor that write on two instances at the same moment are not merged,
the later revision stands. A host with one long-lived process and a disk needs none of this: without the store's address in
the environment every call here does nothing."""
import base64
import hashlib
import json
import os
import re
import shutil
import threading
import time
import urllib.request
from pathlib import Path

URL = os.environ.get("KV_REST_API_URL")
TOKEN = os.environ.get("KV_REST_API_TOKEN")
KEEP = str(14 * 24 * 3600)       # seconds a revision and a file are kept: a trial, not an archive
LOCK = threading.RLock()
HAVE: dict[str, str] = {}        # visitor -> the newest revision this instance holds
SIG: dict[str, str] = {}         # visitor -> what the folder looked like when that revision was taken or sent
SHIPPED: dict[str, Path] = {}    # hash -> a file of the deployment with those bytes
SENT: set[str] = set()           # hashes this instance knows the store has
_SHA: dict[tuple, str] = {}
REV = re.compile(r"^\d{20}$")


def ship(*roots: Path):
    """Name the folders of the deployment whose files need not be sent."""
    for root in roots:
        for f in root.rglob("*"):
            if f.is_file():
                SHIPPED.setdefault(_sha(f), f)


def _sha(f: Path) -> str:
    st = f.stat(); k = (str(f), st.st_size, st.st_mtime_ns)
    if k not in _SHA:
        _SHA[k] = hashlib.sha1(f.read_bytes()).hexdigest()
    return _SHA[k]


def _sig(folder: Path) -> str:
    h = hashlib.sha1()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        st = f.stat(); h.update(f"{f.relative_to(folder).as_posix()}|{st.st_size}|{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


def _ask(cmds: list[list[str]]) -> list:
    r = urllib.request.Request(URL + "/pipeline", data=json.dumps(cmds).encode(), headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(r, timeout=40).read())
    for o in out:
        if "error" in o:
            raise RuntimeError(o["error"])
    return [o.get("result") for o in out]


def _batches(items: list, size_of, limit: int = 4_000_000, most: int = 24):
    """Requests of a few megabytes each: the store refuses a very large one."""
    batch, total = [], 0
    for it in items:
        n = size_of(it)
        if batch and (total + n > limit or len(batch) >= most):
            yield batch; batch, total = [], 0
        batch.append(it); total += n
    if batch:
        yield batch


def before(data: Path, vid: str, asked: str | None):
    """Bring the visitor's folder up to the revision the browser names, when this instance is behind it."""
    if not URL:
        return
    with LOCK:
        if not asked or not REV.match(asked) or asked <= HAVE.get(vid, ""):
            SIG.setdefault(vid, _sig(data))                 # what a request finds here is what it is compared with afterwards
            return
        raw = _ask([["GET", f"m:{vid}:{asked}"]])[0]
        if raw is None:
            raise LookupError("revision not in the store")
        files: dict[str, str] = json.loads(raw)
        tmp = data.with_name(data.name + ".in"); shutil.rmtree(tmp, ignore_errors=True); (tmp / "creatures").mkdir(parents=True)
        lacking: list[tuple[str, str]] = []
        for rel, sha in files.items():
            if rel.startswith("/") or ".." in rel.split("/") or not re.fullmatch(r"[a-f0-9]{40}", sha):
                raise ValueError("bad revision")
            here, to = data / rel, tmp / rel; to.parent.mkdir(parents=True, exist_ok=True)
            if here.is_file() and _sha(here) == sha:
                shutil.copy2(here, to)
            elif sha in SHIPPED:
                shutil.copyfile(SHIPPED[sha], to)
            else:
                lacking.append((rel, sha))
        got: dict[str, bytes] = {}
        wanted = sorted({sha for _, sha in lacking})
        for part in _batches(wanted, lambda _: 400_000):
            for sha, v in zip(part, _ask([["GET", "b:" + sha] for sha in part])):
                if v is None:
                    raise LookupError("a file of the revision is not in the store")
                got[sha] = base64.b64decode(v)
        for rel, sha in lacking:
            (tmp / rel).write_bytes(got[sha])
        SENT.update(wanted)
        old = data.with_name(data.name + ".old"); shutil.rmtree(old, ignore_errors=True)
        data.rename(old); tmp.rename(data); shutil.rmtree(old, ignore_errors=True)
        HAVE[vid] = asked; SIG[vid] = _sig(data)


def after(data: Path, vid: str) -> str | None:
    """Send what this request changed, before the answer leaves. Returns the new revision's name, if there is one."""
    if not URL:
        return None
    with LOCK:
        s = _sig(data)
        if SIG.get(vid) == s:
            return None
        files = {f.relative_to(data).as_posix(): _sha(f) for f in sorted(p for p in data.rglob("*") if p.is_file())}
        where = {sha: data / rel for rel, sha in files.items()}
        new = sorted(sha for sha in where if sha not in SHIPPED and sha not in SENT)
        if new:                                             # another instance may have sent some of them already
            there = _ask([["EXISTS", "b:" + sha] for sha in new])
            SENT.update(sha for sha, n in zip(new, there) if n); new = [sha for sha, n in zip(new, there) if not n]
        for part in _batches(new, lambda sha: where[sha].stat().st_size * 4 // 3):
            _ask([["SET", "b:" + sha, base64.b64encode(where[sha].read_bytes()).decode(), "EX", KEEP] for sha in part])
            SENT.update(part)
        rev = max(f"{time.time_ns():020d}", f"{int(HAVE.get(vid) or 0) + 1:020d}")
        _ask([["SET", f"m:{vid}:{rev}", json.dumps(files), "EX", KEEP]])
        HAVE[vid] = rev; SIG[vid] = s
        return rev
