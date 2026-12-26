"""A stand-alone file for the writer and the second, blinded reader."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re


COUNT = 64
MARKERS = ("scene", "plot", "beat", "tone", "observation")
INPUT = ("id", *MARKERS, "english", "chinese")
VOTE = ("id", "preference")
AXES = ("plot", "observation", "tone", "tone") * 8
CHOICES = ("still", "index_raise")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def encode(rows, columns):
    return ("\t".join(columns) + "\n" + "".join(
        "\t".join(r[name] for name in columns) + "\n" for r in rows)).encode("utf-8")


def read_rows(path, columns, prefix):
    raw = path.read_bytes()
    require(len(raw) <= 80000 and raw.endswith(b"\n") and b"\r" not in raw, "Use UTF-8 and LF")
    lines = raw.decode("utf8").splitlines()
    require(lines and lines[0].split("\t") == list(columns) and len(lines) == COUNT + 1, path.name)
    rows = []
    for idx, line in enumerate(lines[1:], 1):
        key = f"{prefix}{idx:02}"
        fields = line.split("\t")
        require(fields[0] == key and len(fields) == len(columns) and
                all(x.isprintable() and x.strip() == x and x for x in fields), f"Bad row {key}")
        rows.append(dict(zip(columns, fields, strict=True)))
    require(encode(rows, columns) == raw, "Non-canonical data")
    return rows


def inputs(path, blocked):
    rows = read_rows(path, INPUT, "G")
    banned = set(blocked.read_text("ascii").splitlines())
    for r in rows:
        for field in MARKERS:
            value = r[field]
            require(re.fullmatch("[a-z][a-z0-9_]{0,31}", value), f"Bad {field} at {r['id']}")
            require(not set(value.split("_")) & {"gesture", "gestures", "finger", "index", "hands",
                    "hand", "fingers", "motion", "pose", "raise", "still", "lift", "nod", "correct",
                    "choice", "answer", "positive", "negative"}, "Feature contains a pose or decision")
            if field in ("scene", "beat", "tone"):
                require(sha256(value.encode("ascii")).hexdigest() not in banned, "Use a new " + field)
        require(8 <= len(r["english"]) <= 330 and 5 <= len(r["chinese"]) <= 190, "Check notes")
        require(re.search("[a-zA-Z]", r["english"]) and re.search("[一-龥]", r["chinese"]), "Missing language")
    used = set()
    for a, b, axis in zip(rows[::2], rows[1::2], AXES, strict=True):
        require([key for key in MARKERS if a[key] != b[key]] == [axis], "Change only " + axis + " at " + a["id"])
        require(a["english"] != b["english"] and a["chinese"] != b["chinese"], "Identical notes")
        for key in ("scene", "beat", "tone"):
            for value in {a[key], b[key]}:
                require((key, value) not in used, "Repeated " + key + " across pairs")
                used.add((key, value))
    return rows


def labels(path, *, writer):
    rows = read_rows(path, VOTE, "G" if writer else "R")
    votes = [r["preference"] for r in rows]
    require(set(votes).issubset(CHOICES), "Unknown vote")
    if writer:
        require(all(a != b for a, b in zip(votes[::2], votes[1::2], strict=True)), "One preference per gesture per pair")
        for axis in set(AXES):
            sides = [vote for vote, focus in zip(votes[::2], AXES, strict=True) if focus == axis]
            require(min(sides.count(p) for p in CHOICES) >= len(sides) // 4, "Mix the order within " + axis)
    return votes


def permutation(rows):
    # Independent of preferences. Keep the public IDs out of the review.
    def key(i):
        return sha256(encode([rows[i]], MARKERS)).digest()
    return sorted(range(COUNT), key=key)


def blind_copy(rows):
    return encode([{**rows[j], "id": f"R{i:02}"} for i, j in enumerate(permutation(rows), 1)], INPUT)


def restore(rows, votes):
    result = [None] * COUNT
    for i, choice in zip(permutation(rows), votes, strict=True):
        result[i] = choice
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review", action="store_true")
    if p.parse_args().review:
        read_rows(Path("blind.tsv"), INPUT, "R")
        labels(Path("review.tsv"), writer=False)
        outputs = ["blind.tsv", "review.tsv"]
    else:
        inputs(Path("contexts.tsv"), Path("blocked.sha256"))
        labels(Path("author.tsv"), writer=True)
        outputs = ["contexts.tsv", "author.tsv"]
    for filename in outputs:
        print(filename, sha256(Path(filename).read_bytes()).hexdigest())
