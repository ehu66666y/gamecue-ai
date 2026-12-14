"""Rebuild the 320-case Rain House sixth follow-up set in memory and verify its seal."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
LOCK_SHA256 = "0d912ba52d800da17dbcddc114690385f443827ff95a6f1edb71626a821989bc"
PRIOR = {
    "results/2026-12-13-field/accepted.json":
        (110, "c84a0f677c9a82fc93c9d261c6375b888f935e709899135ebdfefbb7d4b97f17"),
    "holdout07/accepted.json":
        (1024, "ef539077652ea78f3992a47d045ea84c7bfad8220c99b48fc9138ce8b0e7cf0f"),
    "holdout07b/accepted.json":
        (320, "26cacf75c2dc738fa7f75724ab8ae593c5950d4a64cbd16b98777ca4f768aeae"),
    "holdout07c/accepted.json":
        (320, "5611f4c38bc6821fd81437e98187548641eec202eb89d30b20e31125d7c78a79"),
    "holdout07d/accepted.json":
        (320, "f34d6334e1e8ea18dbd01fa2f4fbbf7024ce316818c714ca186c3a00fc783e7b"),
    "holdout07e/accepted.json":
        (320, "b067f26aeebb701396f4615af1dde3a4e1f5c089792baaea75508606efe8853a"),
    "interrupt07/cases.json":
        (176, "e3bd46a05a998f2a473d11463d24bdd61cf6955bd3754b3fecb95eb35f2c143a"),
}
BLOCKS = {
    "colour": {"red": 4, "blue": 4},
    "redirect": {"exit": 4, "wood": 4},
    "repair": {"red": 6, "blue": 6},
    "exclude": {"red": 2, "blue": 2},
    "space": {"player": 16, "mei": 16},
    "switch": {"exit": 8, "wood": 8},
    "stop": {"cancel": 16},
    "refuse": {"cancel": 16},
    "aside": {"breakfast": 4, "forecast": 4, "joke": 4, "hello": 4, "unknown": 4},
    "memory": {"none": 8},
    "reported": {"none": 8},
    "deictic": {"clarify": 6},
    "ambiguous": {"clarify": 6},
}
COMPOUND = {"repair", "exclude", "switch", "refuse"}
# In these blocks only, mark the first n records before shuffling.
REVIEW = {("space", "mei"): 16, ("space", "player"): 8,
          ("refuse", "cancel"): 4, ("reported", "none"): 4}
MASK = re.compile(r"\b(?:red|blue|left|right)\b|[红蓝左右]")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def keys(text):
    value = unicodedata.normalize("NFKC", text).casefold()
    return tuple("".join(c for c in s if c.isalnum()) for s in (value, MASK.sub("slot", value)))


def reference():
    exact, masked = set(), set()
    for name, (count, seal) in PRIOR.items():
        raw = (HERE.parent / name).read_bytes()
        require(digest(raw) == seal, "Different reference corpus: " + name)
        old = json.loads(raw)
        require(len(old) == count, "Unexpected size: " + name)
        # All reference formats store the reply in the second field.
        for row in old:
            key, shell = keys(row[1])
            exact.add(digest(key.encode()))
            masked.add(digest(shell.encode()))
    return exact, masked


def rank(kind, lang, text):
    return digest("\0".join(("rain-house-07f-v1", kind, lang, text)).encode("utf-8"))


def make():
    exact, masked = reference()
    records = []
    for lang in ("zh", "en"):
        source = (HERE / f"{lang}.txt").read_text("utf-8")
        expected = {f"[{f} {k}]": n for f, group in BLOCKS.items() for k, n in group.items()}
        for section in source.strip().split("\n\n"):
            header, *lines = section.splitlines()
            require(expected.pop(header, None) == len(lines), f"Unexpected block: {lang} {header}")
            family, key = header[1:-1].split()
            # Split before sorting so each review stratum spans both layouts equally.
            n = REVIEW.get((family, key), 0)
            for review, chunk in ((True, lines[:n]), (False, lines[n:])):
                for index, text in enumerate(sorted(chunk, key=lambda s: rank("layout", lang, s))):
                    value, shell = keys(text)
                    require(value and text == text.strip() and text.isprintable(), "Malformed line")
                    require(bool(re.search(r"[\u4e00-\u9fff]", text)) == (lang == "zh"), "Language mismatch")
                    value, shell = digest(value.encode()), digest(shell.encode())
                    require(value not in exact and shell not in masked,
                            f"Repeated form: {lang} {header} row {lines.index(text) + 1}")
                    exact.add(value)
                    masked.add(shell)
                    layout = ("cabin", "loft")[index % 2]
                    anchor = key if family == "space" else ""
                    label = key
                    if anchor:
                        label = "red" if (anchor == "player") == (layout == "cabin") else "blue"
                    case = [lang, text, label, layout]
                    group = {"family": family, "compound": family in COMPOUND,
                             "anchor": anchor, "review_probe": review}
                    records.append((rank("order", lang, text), case, group))
        require(not expected, "Missing blocks for " + lang)
    records.sort()
    cases = [row for _, row, _ in records]
    groups = [tag for _, _, tag in records]
    for lang in ("zh", "en"):
        for room in ("loft", "cabin"):
            counts = Counter(r[2] for r in cases if r[0] == lang and r[3] == room)
            require(counts == dict(red=14, blue=14, exit=6, wood=6, cancel=16,
                                   breakfast=2, forecast=2, joke=2, hello=2, unknown=2,
                                   none=8, clarify=6), f"Label drift: {lang} {room}")
            require(sum(tag["compound"] for row, tag in zip(cases, groups)
                        if row[0] == lang and row[3] == room) == 24,
                    f"Compound split drift: {lang} {room}")
            check = Counter((tag["family"], tag["anchor"]) for row, tag in zip(cases, groups)
                            if row[0] == lang and row[3] == room and tag["review_probe"])
            require(check == {("space", "mei"): 8, ("space", "player"): 4,
                              ("refuse", ""): 2, ("reported", ""): 2},
                    f"Review split drift: {lang} {room}")
    return cases, groups


def serial(items):
    body = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in items)
    return ("[\n" + body + "\n]\n").encode("utf-8")


def verified():
    raw = (HERE / "lock.json").read_bytes()
    require(digest(raw) == LOCK_SHA256, "Lock changed")
    lock = json.loads(raw)
    require(lock["set"] == "holdout07f", "Wrong dataset")
    require(lock["prior"] == {path: {"rows": count, "sha256": seal}
                              for path, (count, seal) in PRIOR.items()}, "Reference pins changed")
    for name, seal in lock["sha256"].items():
        require(digest((HERE / name).read_bytes()) == seal, "Changed file: " + name)
    cases, groups = make()
    require(len(cases) == lock["rows"] == 320, "Wrong count")
    require(sum(tag["compound"] for tag in groups) == lock["compound"] == 96, "Compound count")
    require(sum(tag["review_probe"] for tag in groups) == lock["review_probe"] == 64, "Review count")
    require(digest(serial(cases)) == lock["acceptedSha256"], "Answer key drift")
    require(serial(cases) == (HERE / "accepted.json").read_bytes(), "Changed case order")
    require(serial(groups) == (HERE / "groups.json").read_bytes(), "Changed group order")
    return cases, groups


def inputs():
    """Full key for host-side scoring only."""
    return verified()[0]


def probes():
    """Send this projection only to the game."""
    return [[lang, text, layout] for lang, text, _, layout in inputs()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify seven earlier corpora and this set")
    parser.parse_args()
    cases, groups = verified()
    print(len(cases), "unique follow-ups,", sum(g["compound"] for g in groups), "compound,",
          sum(g["review_probe"] for g in groups), "review probes")
    print("Verified against", sum(count for count, _ in PRIOR.values()), "earlier inputs")
    print("SHA-256", digest(serial(cases)))
