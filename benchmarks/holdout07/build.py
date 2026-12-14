"""Offline 0.7 field set. Rebuild in memory, verify the frozen bytes, never overwrite the key."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

HERE = Path(__file__).resolve().parent
REFERENCE = "42cc714ebdb4c7f242066d7266a6ef26762c273e"  # v0.6.1
SEED = "gamecue-rain-house-07-v1"
LOCALES = ("zh", "en")
PARTS = {
    "colour": {"red": 32, "blue": 32},
    "space": {"player": 32, "mei": 32},
    "repair": {"red": 20, "blue": 20},
    "exclude": {"red": 12, "blue": 12},
    "redirect": {"exit": 16, "wood": 16},
    "switch": {"exit": 16, "wood": 16},
    "stop": {"cancel": 48},
    "refuse": {"cancel": 32},
    "aside": {"breakfast": 16, "forecast": 16, "joke": 16, "hello": 16, "unknown": 24},
    "deictic": {"clarify": 16},
    "ambiguous": {"clarify": 16},
    "memory": {"none": 32},
    "reported": {"none": 24},
}
COMPOUND = {"repair", "exclude", "switch", "refuse"}
SLOTS = re.compile(r"\b(?:red|blue|left|right)\b|[红蓝左右]")
LOCK_SHA256 = "1e473e2035614678a5b6de21aed2bef0d493c08a42debb72c267c4629058dffc"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def serial(rows):
    # One case per line so a diff identifies changed row numbers.
    body = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in rows)
    return ("[\n" + body + "\n]\n").encode()


def norm(text, mask=False):
    text = unicodedata.normalize("NFKC", text).casefold()
    if mask:
        text = SLOTS.sub("slot", text)
    return "".join(c for c in text if c.isalnum())


def rank(stage, lang, utterance):
    return sha("\0".join((SEED, stage, lang, utterance)).encode())


def make():
    cases, exact, shells = [], set(), set()
    for lang in LOCALES:
        source = (HERE / (lang + ".txt")).read_text(encoding="utf8").strip()
        expected = {f"[{family} {key}]": n for family in PARTS for key, n in PARTS[family].items()}
        for section in source.split("\n\n"):
            header, *lines = section.splitlines()
            require(expected.pop(header, None) == len(lines), f"Invalid block {lang} {header}")
            family, key = header[1:-1].split()
            # Space blocks have near / far / horizontal subgroups (16, 8, 8).
            parts = (lines[:16], lines[16:24], lines[24:]) if family == "space" else (lines,)
            for group in parts:
                for index, text in enumerate(sorted(group, key=lambda x: rank("layout", lang, x))):
                    clean = norm(text)
                    skeleton = norm(text, True)
                    require(clean and text == text.strip() and text.isprintable(), "Malformed text")
                    require(bool(re.search(r"[\u4e00-\u9fff]", text)) == (lang == "zh"), "Language drift")
                    require(clean not in exact and skeleton not in shells, f"Duplicate at {lang} {header}")
                    exact.add(clean)
                    shells.add(skeleton)
                    layout = ("cabin", "loft")[index % 2]
                    anchor = key if family == "space" else ""
                    label = key
                    if anchor:
                        # 'anchor' means whose side contains the desired object, not the pronoun.
                        label = "red" if (anchor == "player") == (layout == "cabin") else "blue"
                    tag = {"family": family, "compound": family in COMPOUND, "anchor": anchor}
                    cases.append((rank("order", lang, text), [lang, text, label, layout], tag))
        require(not expected, f"Missing blocks for {lang}")
    cases.sort()
    rows = [case for _, case, _ in cases]
    groups = [tag for _, _, tag in cases]
    require(len(rows) == 1024 and len(exact) == len(rows), "Count drift")
    require(Counter((row[0], row[3]) for row in rows) ==
            {(lang, layout): 256 for lang in LOCALES for layout in ("cabin", "loft")}, "Layout drift")
    return rows, groups


def values(item):
    if isinstance(item, str):
        yield norm(item)
    elif isinstance(item, (list, dict)):
        for child in item.values() if isinstance(item, dict) else item:
            yield from values(child)


def audit_prior(rows):
    """Optional additional audit against the pinned local Git object. No network fallback."""
    def git(*args):
        return subprocess.check_output(["git", "--no-lazy-fetch", *args], cwd=HERE.parents[1])

    names = git("ls-tree", "-r", "--name-only", REFERENCE, "--", "benchmarks", "examples", "godot/data")
    files = [p for p in names.decode().splitlines()
             if p.endswith((".json", ".csv")) and
             (not p.startswith("benchmarks/") or p.count("/") == 1 or
              p == "benchmarks/results/2026-12-13-field/original.json")]
    seen = set()
    corpus = hashlib.sha256()
    for path in sorted(files):
        data = git("show", REFERENCE + ":" + path)
        corpus.update(path.encode() + b"\x00" + data + b"\x00")
        text = data.decode("utf-8-sig")
        seen.update(values(json.loads(text) if path.endswith(".json") else list(csv.reader(text.splitlines()))))
    require(not {norm(row[1]) for row in rows} & seen, "Overlap with public reference data")
    return {"revision": REFERENCE, "files": len(files), "sha256": corpus.hexdigest()}


def verified(prior=False):
    raw = (HERE / "lock.json").read_bytes()
    require(sha(raw) == LOCK_SHA256, "Edited protocol")
    lock = json.loads(raw)
    for name, expected in lock["sha256"].items():
        require(sha((HERE / name).read_bytes()) == expected, f"Digest mismatch for {name}")
    rows, groups = make()
    require(serial(rows) == (HERE / "accepted.json").read_bytes(), "Key drift")
    require(serial(groups) == (HERE / "groups.json").read_bytes(), "Group drift")
    require(lock["rows"] == len(rows) and lock["compound"] == sum(g["compound"] for g in groups),
            "Count mismatch")
    require(lock["acceptedSha256"] == sha(serial(rows)), "Input seal mismatch")
    if prior:
        require(audit_prior(rows) == lock["prior"], "Prior exclusion corpus changed")
    return rows, groups


def inputs():
    """Host-side key. Do not copy this or the metadata into the test project."""
    return verified()[0]


def probes():
    """The only input that the game may receive."""
    return [[lang, text, layout] for lang, text, _, layout in inputs()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify and regenerate in memory (default)")
    parser.add_argument("--prior", action="store_true", help="Also verify the pinned v0.6.1 Git corpus")
    args = parser.parse_args()
    rows, tags = verified(args.prior)
    print(len(rows), "unique follow-ups,", sum(g["compound"] for g in tags), "compound")
    print("SHA-256", sha(serial(rows)))
