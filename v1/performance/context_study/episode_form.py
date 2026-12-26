"""Time-ordered acting preferences. Uses the standalone ballot.py parser."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ballot import CHOICES, MARKERS, encode, read_rows, require

DIMENSIONS = ("plot", "tone", "observation")
FIELDS = MARKERS + tuple("earlier_" + k for k in DIMENSIONS)
INPUT = ("id", *FIELDS, "english", "chinese")
VOTE = ("id", "earlier", "now")
AXES = ("plot", "observation", "tone", "mixed")
FORBIDDEN = set("""
gesture gestures finger fingers index hand hands motion pose lift raise still nod
correct choice answer positive negative vote chosen silent_pose score emphasis emphatic
""".split())


def axis(row):
    changes = [k for k in DIMENSIONS if row[k] != row["earlier_" + k]]
    require(changes, "Change at least one fact in " + row["id"])
    return changes[0] if len(changes) == 1 else "mixed"


def inputs(path, blocked):
    rows = read_rows(path, INPUT, "G")
    denied = set(blocked.read_text("ascii").splitlines())
    scenes = set()
    for row in rows:
        for key in FIELDS:
            text = row[key]
            require(re.fullmatch("[a-z][a-z0-9_]{0,31}", text) and not set(text.split("_")) & FORBIDDEN,
                    "Invalid or answer-bearing " + key + " at " + row["id"])
            require(sha256(text.encode()).hexdigest() not in denied, "Previously used marker " + text)
        require(row["scene"] not in scenes, "Duplicate scene")
        scenes.add(row["scene"])
        require(12 <= len(row["english"]) <= 420 and 8 <= len(row["chinese"]) <= 250 and
                re.search("[a-zA-Z]", row["english"]) and re.search("[一-龥]", row["chinese"]),
                "Include both descriptions at " + row["id"])
    require(Counter(map(axis, rows)) == {key: 16 for key in AXES}, "Need sixteen per type of change")
    return rows


def labels(path, cases=None):
    rows = read_rows(path, VOTE, "R" if cases is None else "G")
    votes = [(r["earlier"], r["now"]) for r in rows]
    require(all(a in CHOICES and b in CHOICES for a, b in votes), "Unexpected label")
    if cases is not None:
        counts = Counter((axis(row), a, b) for row, (a, b) in zip(cases, votes, strict=True))
        require(all(counts[key, a, b] == 4 for key in AXES for a in CHOICES for b in CHOICES),
                "Each combination of earlier and current preference should occur four times per change type")
    return votes


def permutation(rows):
    return sorted(range(len(rows)), key=lambda i: sha256(encode([rows[i]], FIELDS)).digest())


def blind(rows):
    return encode([{**rows[j], "id": f"R{i:02}"} for i, j in enumerate(permutation(rows), 1)], INPUT)


def original(rows, votes):
    ordered = [None] * len(rows)
    for i, vote in zip(permutation(rows), votes, strict=True):
        ordered[i] = vote
    return ordered


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true")
    if parser.parse_args().review:
        read_rows(Path("blind.tsv"), INPUT, "R")
        labels(Path("review.tsv"))
        files = ("blind.tsv", "review.tsv")
    else:
        cases = inputs(Path("contexts.tsv"), Path("blocked.sha256"))
        labels(Path("author.tsv"), cases)
        files = ("contexts.tsv", "author.tsv")
    for name in files:
        print(name, sha256(Path(name).read_bytes()).hexdigest())
