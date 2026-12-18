"""Check the reference roster and silhouette maps. Run from any directory."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def duplicates(values):
    return sorted(key for key, count in Counter(values).items() if count > 1)


def main():
    source = read(HERE.parent / "picturebook_index.json")["species"]
    mapping = read(HERE / "mapping.json")
    archetypes = read(HERE / "archetypes.json")
    indexed = {row["id"]: row for row in source}
    defined = {row["id"]: row for row in archetypes}
    ids = [row["id"] for row in mapping]
    used = {row["archetype_id"] for row in mapping}
    known, seen = set(indexed), set(ids)
    problems = {
        "duplicate source IDs": duplicates(row["id"] for row in source),
        "duplicate species IDs": duplicates(ids),
        "missing species IDs": sorted(known - seen),
        "unexpected species IDs": sorted(seen - known),
        "duplicate archetype IDs": duplicates(row["id"] for row in archetypes),
        "undefined archetypes": sorted(used - defined.keys()),
        "unused archetypes": sorted(defined.keys() - used),
    }
    if len(source) != 105:
        problems["expected 105 source rows, found"] = [len(source)]
    for row in mapping:
        sid = row["id"]
        original = indexed.get(sid)
        if original and (row["no"], row["name"]) != (original["no"], original["kind"]):
            problems.setdefault("mismatched species labels", []).append(sid)
        if row["confidence"] not in {"high", "medium", "low"}:
            problems.setdefault("invalid confidence", []).append(sid)
        archetype = defined.get(row["archetype_id"])
        if archetype and set(row["slots"]) - archetype["slot_anchors"].keys():
            problems.setdefault("missing slot anchors", []).append(sid)
    assignments = {row["id"]: row["archetype_id"] for row in mapping}
    for row in archetypes:
        key = row["id"]
        if assignments.get(row["representative"]["id"]) != key:
            problems.setdefault("invalid representatives", []).append(key)
        neighbour = row["nearest_neighbour"]["archetype_id"]
        if neighbour == key or neighbour not in defined:
            problems.setdefault("invalid nearest neighbours", []).append(key)
    errors = {label: values for label, values in problems.items() if values}
    print(f"Species coverage: {len(known & seen)}/{len(source)}")
    print(f"Duplicate species IDs: {len(problems['duplicate species IDs'])}")
    print(f"Undefined archetypes: {len(problems['undefined archetypes'])}")
    print(f"Archetypes: {len(defined)}")
    for label, values in errors.items():
        print(f"{label}: {', '.join(map(str, values))}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
