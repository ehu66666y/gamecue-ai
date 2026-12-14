"""Rebuild and verify the 320 Rain House follow-ups in panel H."""
import argparse
import ast
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK_SHA256 = "d8b185970a7d814232c992720a4e6b900f84123950a30ea20c5c98be518acbc3"
HASH_INDEX = "revision07-development.json"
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
    "holdout07f/accepted.json":
        (320, "b4f6451b1b723c3f969d360316d80dbf71349f3ef37e399925fb63ff0ba02ea0"),
    "holdout07g/accepted.json":
        (320, "fae78de37f500d453a9baa97970a7e8cc06371934029a3a7522cbf3c125779be"),
    "interrupt07/cases.json":
        (176, "e3bd46a05a998f2a473d11463d24bdd61cf6955bd3754b3fecb95eb35f2c143a"),
    "interrupt07b/cases.json":
        (176, "37d25ec55cf588f0262b9e93241cd4ddfa794bbd793a93a910c477e672dad54d"),
    "interrupt07c/cases.json":
        (176, "2b8d5cb2c1585bf19b685bb1d0587bd4d3ce7abd69ff710bdaff891f460ffed7"),
    HASH_INDEX:
        (1651, "9f56f101b93d5868a4d88fb08db14f90250fc6188ad419bd719803522e368a94"),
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


def hashes(text):
    return tuple(digest(s.encode("utf-8")) for s in keys(text))


def reference():
    exact, masked = set(), set()
    for name, (count, seal) in PRIOR.items():
        raw = (HERE.parent / name).read_bytes()
        require(digest(raw) == seal, "Different reference corpus: " + name)
        old = json.loads(raw)
        if name == HASH_INDEX:
            require(isinstance(old, dict) and all(isinstance(v, list) for v in old.values()),
                    "Invalid development index")
            pairs = [pair for group in old.values() for pair in group]
            require(len(pairs) == count, "Unexpected size: " + name)
            for pair in pairs:
                require(isinstance(pair, list) and len(pair) == 2 and
                        all(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h) for h in pair),
                        "Invalid development digest pair")
                exact.add(pair[0])
                masked.add(pair[1])
            continue
        require(len(old) == count, "Unexpected size: " + name)
        # The earlier panels and interruptions store the reply in the second field.
        for row in old:
            require(isinstance(row, list) and len(row) >= 2 and isinstance(row[1], str),
                    "Malformed reference row in " + name)
            key, shell = hashes(row[1])
            exact.add(key)
            masked.add(shell)
    return exact, masked


def scene_checks(raw):
    """Reconstruct the test inputs from literals without importing or running the tests."""
    try:
        tree = ast.parse(raw.decode("utf-8-sig"))
    except SyntaxError:
        raise ValueError("Cannot parse scene test literals") from None
    inputs = {"OTHER", "EXPECTED"}
    parts = [("NO", "VERB", "OBJECT"), ("STOP", "ACTION")]
    for suffixes in parts:
        inputs.update(lang + "_" + s for lang in ("ZH", "EN") for s in suffixes)
    values = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and node.targets[0].id in inputs}
    require(values.keys() == inputs, "Missing scene test literals")
    negatives = []
    for suffixes in parts:
        for lang, joiner in (("ZH", ""), ("EN", " ")):
            fields = [values[lang + "_" + s] for s in suffixes]
            negatives.extend(joiner.join(p) for p in product(*fields))
    unique = list(dict.fromkeys(negatives))
    require((len(negatives), len(unique)) == (2642, 2630), "Recheck negatives() generator")
    return unique + list(values["OTHER"]) + list(values["EXPECTED"])


def current_snapshot():
    """Collect only input hashes and file metadata for the changing fitting and test files."""
    sources = {}
    exact, masked = set(), set()
    paths = [f"tools/gamecue_fit/data/{name}/{lang}.tsv"
             for name in ("scene", "turn_roles") for lang in ("zh", "en")]
    for name in paths + ["tests/scene_intent.py"]:
        raw = (ROOT / name).read_bytes()
        if name.endswith(".tsv"):
            rows = [line.split("\t") for line in raw.decode("utf-8-sig").splitlines()
                    if line.strip() and not line.startswith("#")]
            require(rows and all(len(row) == 2 for row in rows), "Recheck TSV format: " + name)
            lines = [text for _, text in rows]
        else:
            lines = scene_checks(raw)
        sources[name] = {"rows": len(lines), "sha256": digest(raw)}
        for text in lines:
            key, shell = hashes(text)
            exact.add(key)
            masked.add(shell)
    return sources, exact, masked


def screen_current(cases):
    """Check mutable fitting and scene tests separately from the pinned historic splits."""
    sources, exact, masked = current_snapshot()
    for i, (_, text, _, _) in enumerate(cases, start=1):
        key, shell = hashes(text)
        require(key not in exact and shell not in masked,
                f"Fitting or scene test overlap at follow-up row {i}")
    return sources


def rank(kind, lang, text):
    return digest("\0".join(("rain-house-07h-v1", kind, lang, text)).encode("utf-8"))


def make():
    exact, masked = reference()
    records = []
    for lang in ("zh", "en"):
        source = (HERE / f"{lang}.txt").read_bytes().decode("utf-8")
        require("\r" not in source and source.endswith("\n") and source.rstrip() + "\n" == source,
                "Expected LF source lines for " + lang)
        expected = {f"[{f} {k}]": n for f, group in BLOCKS.items() for k, n in group.items()}
        for section in source.strip().split("\n\n"):
            header, *lines = section.splitlines()
            require(expected.pop(header, None) == len(lines), f"Unexpected block: {lang} {header}")
            family, key = header[1:-1].split()
            # Split before sorting so each review stratum spans both layouts equally.
            n = REVIEW.get((family, key), 0)
            for review, chunk in ((True, lines[:n]), (False, lines[n:])):
                require(len(chunk) % 2 == 0, "Uneven layout stratum")
                for index, text in enumerate(sorted(chunk, key=lambda s: rank("layout", lang, s))):
                    require(any(c.isalnum() for c in text) and text == text.strip()
                            and text.isprintable(), "Malformed line")
                    require(bool(re.search(r"[\u4e00-\u9fff]", text)) == (lang == "zh"), "Language mismatch")
                    value, shell = hashes(text)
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
            strata = Counter((tag["family"], tag["anchor"] or row[2])
                             for row, tag in zip(cases, groups) if row[0] == lang and row[3] == room)
            require(strata == {(f, k): n // 2 for f, b in BLOCKS.items() for k, n in b.items()},
                    f"Family drift: {lang} {room}")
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
    require(lock["set"] == "holdout07h", "Wrong dataset")
    require(set(lock["sha256"]) == {"accepted.json", "groups.json", "zh.txt", "en.txt", "README.md"},
            "Wrong file list")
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
    parser.add_argument("--check", action="store_true",
                        help="Verify the eleven earlier corpora, development index and this set")
    parser.add_argument("--screen-current", action="store_true",
                        help="Also compare against current fitting and scene test inputs")
    args = parser.parse_args()
    cases, groups = verified()
    if args.screen_current:
        sources = screen_current(cases)
        lock = json.loads((HERE / "lock.json").read_bytes())
        print("Screened against", sum(v["rows"] for v in sources.values()), "fitting/test inputs")
        print("Fitting and test files match the original snapshot:", sources == lock["screened"])
    print(len(cases), "unique follow-ups,", sum(g["compound"] for g in groups), "compound,",
          sum(g["review_probe"] for g in groups), "review probes")
    print("Verified against", sum(count for count, _ in PRIOR.values()), "pinned inputs")
    print("SHA-256", digest(serial(cases)))
