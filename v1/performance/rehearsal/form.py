"""Validate an authored pair set or a second, independent opinion. No inference."""
import argparse
from pathlib import Path
import re

COUNT = 64
INPUT = ("id","scene","plot","beat","tone","observation","english","chinese")
LABELS = ("id","preference")
PREFERENCES = ("still","index_raise")


def require(test, message):
    if not test:
        raise ValueError(message)


def table(path, fields):
    raw = path.read_bytes()
    require(b"\r" not in raw and raw.endswith(b"\n") and len(raw) < 80000, "LF, UTF-8, one trailing newline")
    lines = raw.decode("utf-8").splitlines()
    require(len(lines) == COUNT + 1 and lines[0].split("\t") == list(fields), "header or row count")
    rows = []
    for i,line in enumerate(lines[1:],1):
        cells = line.split("\t")
        require(len(cells) == len(fields) and cells[0] == f"G{i:02}" and
                all(s == s.strip() and s and s.isprintable() for s in cells), f"Check columns at G{i:02}")
        rows.append(dict(zip(fields,cells,strict=True)))
    return rows


def read_inputs(path):
    rows = table(path,INPUT)
    for i,r in enumerate(rows,1):
        require(all(re.fullmatch("[a-z][a-z0-9_]{0,31}",r[k]) for k in INPUT[1:6]),f"Bad marker at G{i:02}")
        require(len(r["english"]) <= 330 and len(r["chinese"]) <= 190,f"Long description at G{i:02}")
        require(not any(s in r[k] for k in INPUT[1:6] for s in ("index_raise","hand_gesture","no_gesture","finger_up","hold_still")),
                f"Pose label in a feature at G{i:02}")
    for x,y in zip(rows[::2],rows[1::2],strict=True):
        require(all(x[k] == y[k] for k in ("scene","beat")) and
                all(x[k] != y[k] for k in ("plot","tone","observation","english","chinese")),
                "Invalid context pair " + x["id"])
    require(len({r["scene"] for r in rows}) == COUNT//2 and len({r["beat"] for r in rows}) == COUNT//2,
            "Repeated scene or beat")
    return rows


def read_labels(path, *, paired):
    rows = table(path,LABELS)
    labels = [r["preference"] for r in rows]
    require(set(labels) <= set(PREFERENCES),"Unknown vote")
    if paired:
        require(all(a != b for a,b in zip(labels[::2],labels[1::2],strict=True)),"Expected an opposite preference per pair")
    return labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review",action="store_true")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    read_inputs(here/"contexts.tsv")
    read_labels(here/("review.tsv" if args.review else "author.tsv"),paired=not args.review)
    print("FORM OK",COUNT)
