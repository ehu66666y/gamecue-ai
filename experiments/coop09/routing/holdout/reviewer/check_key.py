"""Offline checks for one ordered, independently reviewed key."""

import hashlib
import json
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
WORLDS = "../coop09-blind/worlds.json"
MASKED = "../coop09-blind/masked.json"
INPUT_HASHES = {
    WORLDS: "9e38fb46784e6e00f8f8a00d08c469621d76e12084781bfa27caa84912330113",
    MASKED: "9f7c800ffe636ee4ec702dac576d33aba58e178b1c56aa678f8789c9020e5651",
}
FILES = (WORLDS, MASKED, "judgments.json", "Protocol.md", "check_key.py")
MANIFEST = HERE / "SHA256SUMS"

# Positional references transcribed by the reviewer, with one-based row numbers.
# These bookkeeping checks are specific to the pinned input. They never assign
# a route, settle a correction or decide whether an utterance is a request.
POSITIONS = {
    ("distance", min): (41, 93, 121, 189, 197, 198, 204, 211),
    ("distance", max): (37, 43, 237),
    ("player_distance", min): (29, 34, 67, 74, 129, 131, 139, 206),
    ("horizontal", min): (103, 168, 170, 176, 186, 245),
    ("horizontal", max): (5, 23, 130, 156, 225),
    ("alignment", max): (88, 215),
}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_review():
    data = {}
    for name in FILES:
        path = HERE / name
        require(path.is_file() and not path.is_symlink(), "Missing regular file")
        data[name] = path.read_bytes()
        if name in INPUT_HASHES:
            require(digest(data[name]) == INPUT_HASHES[name], "Input has changed")
    return data


def check_reference(index, row, world, verb, target):
    # Guard against transcription errors after semantic review. Candidate
    # presence alone cannot establish which item the speaker intended.
    text = row[2].casefold()
    aliases = world["verbs"][verb]
    require(verb == row[3] or any(alias.casefold() in text for alias in aliases),
            f"Recheck action transcription at row {index}")
    for (field, extreme), indices in POSITIONS.items():
        if index in indices:
            value = extreme(item[field] for item in world["items"])
            matches = [item["id"] for item in world["items"] if item[field] == value]
            require(matches == [target], f"Recheck position at row {index}")
            return
    selected = next(item for item in world["items"] if item["id"] == target)
    require(any(name.casefold() in text for name in selected["names"]),
            f"Recheck target transcription at row {index}")


def check(data):
    catalog = json.loads(data[WORLDS])
    rows = json.loads(data[MASKED])
    key = json.loads(data["judgments.json"])
    require(all(type(a) is list for a in (catalog, rows, key)), "Expected arrays")
    require(len(rows) == len(key) == 256, "Unexpected array length")
    worlds = {}
    for world in catalog:
        wid = world["id"]
        verbs = set(world["verbs"])
        targets = {item["id"]: set(item["verbs"]) for item in world["items"]}
        require(wid not in worlds and len(targets) == len(world["items"]), "Duplicate ID")
        require(verbs and targets and all(t and t <= verbs for t in targets.values()),
                "Invalid catalog verb")
        worlds[wid] = (verbs, targets, world)
    texts = set()
    for i, row in enumerate(rows, 1):
        require(type(row) is list and len(row) == 4 and all(type(v) is str for v in row),
                f"Input fields at row {i}")
        wid, lang, text, prior = row
        require(wid in worlds and lang in ("en", "zh") and text.strip(),
                f"Input metadata at row {i}")
        require(prior == "" or prior in worlds[wid][0], f"Input context at row {i}")
        texts.add(text.strip().casefold())
    for i, (row, result) in enumerate(zip(rows, key, strict=True), 1):
        require(type(result) is list and len(result) == 5 and all(type(v) is str for v in result),
                f"Judgment fields at row {i}")
        route, verb, target, status, reason = result
        require(route in ("preview", "cancel", "clarify", "none"), f"Route at row {i}")
        require(status in ("clear", "disputed"), f"Confidence at row {i}")
        require(12 <= len(reason) <= 160 and re.fullmatch(r"[A-Z][A-Za-z ,.'-]+\.", reason),
                f"Reason form at row {i}")
        require(not any(text in reason.casefold() for text in texts), f"Source copy at row {i}")
        if route == "preview":
            verbs, targets, world = worlds[row[0]]
            require(verb in verbs and target in targets and verb in targets[target],
                    f"Catalog pair at row {i}")
            check_reference(i, row, world, verb, target)
        else:
            require(verb == target == "", f"Unexpected identifiers at row {i}")
    return len(key)


def main():
    args = sys.argv[1:]
    require(args in ([], ["--seal"], ["--check-only"]), "Unknown argument")
    data = read_review()
    count = check(data)
    expected = "".join(f"{digest(data[name])}  {name}\n" for name in FILES).encode("ascii")
    if args == ["--check-only"]:
        print(f"Checked {count} rows without sealing")
        return
    if args == ["--seal"]:
        with MANIFEST.open("xb") as output:
            output.write(expected)
    require(MANIFEST.is_file() and not MANIFEST.is_symlink(), "Missing regular manifest")
    require(MANIFEST.read_bytes() == expected, "Digest manifest mismatch")
    require(read_review() == data, "Review changed during verification")
    print(f"Verified {count} rows and {len(data)} file digests")
    print(f"{digest(expected)}  SHA256SUMS")


if __name__ == "__main__":
    main()
