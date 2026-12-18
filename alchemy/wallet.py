"""The demo player's fruits, and the one place they are taken from.

One wallet file for the whole workshop (the demo has one player). Every deduction carries a key;
a key is charged at most once, so a retry, a repeated request or a refresh cannot take fruits twice.
Costs (test values decided 2026-12-09): 2 of the main fruit per body part, 1 of the secondary fruit
when one is chosen or replaced, no dd. Drawing again with the same two fruits costs nothing.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.environ.get("ALCHEMY_DATA") or ROOT / "data") / "wallet.json"      # ALCHEMY_DATA: tests keep their own wallet
COST = {"main": 2, "secondary": 1, "dd": 0}
DEMO_STOCK = {"cat_grass": 10, "white_bellflower": 3, "dry_twig": 6, "grass_seed": 6, "wildflower_seed": 6, "seashell": 4,
              "wreath_ribbon": 6, "star_ornament": 6, "pearl": 6, "snow_crystal": 6, "red_mushroom": 6, "castle_bell": 6}
# The island mock: one tree on the player's own island. In the game the owner's harvest gives 5 of the tree's fruit
# (research/livly_game/06_harvest_and_potion_ui.md); here it ripens again only when the demo is reset.
TREES = {"bellflower_wagasa": {"name_ko": "도라지꽃 나무", "name_note": "시제품 이름", "fruit": "white_bellflower", "amount": 5}}
ISLAND_STOCK = {**DEMO_STOCK, "white_bellflower": 0}       # the island demo starts without the fruit that is harvested there
_LOCK = threading.RLock()


class Short(ValueError):
    """Not enough fruits."""


def _read() -> dict:
    if not FILE.exists():
        return {"fruits": dict(DEMO_STOCK), "dd": 0, "ledger": []}
    w = json.loads(FILE.read_text(encoding="utf-8"))
    for k, n in DEMO_STOCK.items():                 # a fruit added to the game after this wallet was made arrives with its starting stock
        w["fruits"].setdefault(k, n)
    return w


def _write(w: dict):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(w, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, FILE)


def view() -> dict:
    with _LOCK:
        w = _read()
        return {"fruits": w["fruits"], "dd": w["dd"], "cost": COST, "charges": len(w["ledger"]),
                "trees": {k: {**t, "ripe": k not in w.get("harvested", {})} for k, t in TREES.items()}}


def harvest(tree: str) -> dict:
    """The owner's one harvest of a ripe tree: its fruits go into the same wallet the workshop takes from."""
    with _LOCK:
        w = _read()
        if tree not in TREES:
            raise ValueError("unknown tree")
        if tree in w.setdefault("harvested", {}):
            raise ValueError("이 나무는 이미 수확했습니다. 다음에 열매가 열리면 다시 수확할 수 있습니다.")
        t = TREES[tree]
        before = w["fruits"].get(t["fruit"], 0)
        w["fruits"][t["fruit"]] = before + t["amount"]
        w["harvested"][tree] = time.strftime("%Y-%m-%d %H:%M:%S")
        _write(w)
    return {"tree": tree, "fruit": t["fruit"], "gained": t["amount"], "before": before, "after": before + t["amount"], "wallet": view()}


def has(items: dict[str, int]) -> bool:
    with _LOCK:
        f = _read()["fruits"]
        return all(f.get(k, 0) >= n for k, n in items.items())


def need(items: dict[str, int], names: dict[str, str] | None = None):
    """Raise Short, naming what is missing, before any work is started."""
    with _LOCK:
        f = _read()["fruits"]
        lack = [f"{(names or {}).get(k, k)} {f.get(k, 0)}/{n}" for k, n in items.items() if f.get(k, 0) < n]
    if lack:
        raise Short("열매가 모자랍니다 (보유/필요): " + ", ".join(lack))


def charged(key: str) -> bool:
    with _LOCK:
        return any(e["key"] == key for e in _read()["ledger"])


def charge(key: str, items: dict[str, int], note: str = "", names: dict[str, str] | None = None) -> bool:
    """Take the fruits once for this key. Returns False when the key was already charged."""
    items = {k: n for k, n in items.items() if n}
    with _LOCK:
        w = _read()
        if any(e["key"] == key for e in w["ledger"]):
            return False
        lack = [f"{(names or {}).get(k, k)} {w['fruits'].get(k, 0)}/{n}" for k, n in items.items() if w["fruits"].get(k, 0) < n]
        if lack:
            raise Short("열매가 모자랍니다 (보유/필요): " + ", ".join(lack))
        for k, n in items.items():
            w["fruits"][k] -= n
        w["ledger"].append({"key": key, "items": items, "note": note, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
        _write(w)
        return True


def refund(key: str):
    """Undo a charge whose result could not be applied after all."""
    with _LOCK:
        w = _read()
        for e in list(w["ledger"]):
            if e["key"] == key:
                for k, n in e["items"].items():
                    w["fruits"][k] = w["fruits"].get(k, 0) + n
                w["ledger"].remove(e)
        _write(w)


def reset(island: bool = False) -> dict:
    """Demo only: back to the starting stock (island: before today's harvest). The tree is ripe again."""
    with _LOCK:
        _write({"fruits": dict(ISLAND_STOCK if island else DEMO_STOCK), "dd": 0, "ledger": []})
    return view()
