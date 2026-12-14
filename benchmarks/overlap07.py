"""Recompute the supplemental text-overlap audit for H, D and Transfer C offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent
INDEX = "0888ff5e00b3468899511bf13a9d410b8ae6dc8ae969237480b5cd9349d3dd6f"
PANELS = (
    ("H", "holdout07h/accepted.json", 1, 320, "366cb47f6f15925b96c1d1efa7686b8f45d432b7c9f0ff988937ba0753c66b2c"),
    ("D", "interrupt07d/cases.json", 1, 176, "2f8342d8ddc92d9fa14abb9f16281d45879d56c5dd5bb708514c9249a30ebf1c"),
    ("C", "transfer07c/cases.json", 2, 256, "51ed4c604ce4a911d87ee56984bdcabeb5b56950d54b4d5b7b7d4ec4e4ae88ee"),
)
MASK = re.compile(r"\b(?:red|blue|left|right)\b|[红蓝左右]")


def read(name, seal):
    raw = (ROOT / name).read_bytes()
    if sha256(raw).hexdigest() != seal:
        raise ValueError("Unrecognized file: " + name)
    return json.loads(raw)


def hashes(text):
    value = unicodedata.normalize("NFKC", text).casefold()
    return tuple(sha256("".join(c for c in s if c.isalnum()).encode()).hexdigest()
                 for s in (value, MASK.sub("slot", value)))


def audit():
    entries = read("overlap07.json", INDEX)
    exact, masked = set(), set()
    for name, rows in entries.items():
        if not rows or sorted(set(rows)) != rows:
            raise ValueError("Invalid index for " + name)
        for pair in rows:
            if not re.fullmatch(r"(?:[a-f0-9]{64}){1,2}", pair):
                raise ValueError("Invalid key for " + name)
            exact.add(pair[:64])
            masked.add(pair[-64:])
    print(f"{len(entries)} groups, {len(exact)} distinct normalized strings, {len(masked)} masked strings")
    for label, path, column, count, sha in PANELS:
        panel = read(path, sha)
        if len(panel) != count:
            raise ValueError("Panel size changed: " + label)
        keys = [hashes(row[column]) for row in panel]
        hits = [i for i, (x, _) in enumerate(keys, 1) if x in exact]
        similar = [i for i, (x, y) in enumerate(keys, 1) if x not in exact and y in masked]
        print(f"{label} n={count} exact={hits} masked-only={similar}")
        if hits or similar:
            raise ValueError("Overlap count changed: " + label)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.parse_args()
    audit()
