"""Offline, read-only validation for the synthetic bilingual Semantic Transfer T panel."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from collections import Counter

BASE = Path(__file__).resolve().parent
HISTORICAL = BASE.parent / "past.sha256"
WORLD_SHA256 = "ba43094c849d0142fea12bbf901e5c7c8d3bea6318bec3ca331eee019f39f861"
LOCKED_FILES = ("worlds.json", "inventory.sha256", "cases.json", "masked.json",
                "build.py", "README.md")
QUOTAS = {
    "attribute": 3, "meaning": 3, "location": 2, "repair": 2,
    "ambiguous": 2, "missing": 1, "cancel": 1, "aside": 2,
}
ROUTE = {
    "attribute": "preview", "meaning": "preview", "location": "preview",
    "repair": "preview", "ambiguous": "clarify", "missing": "clarify",
    "cancel": "cancel", "aside": "none",
}
LANGS = {"zh", "en"}
IDENTIFIER = re.compile(r"[a-z][a-z0-9_]{1,23}")
HAN = re.compile(r"[\u4e00-\u9fff]")
EN_CONNECTORS = frozenset("a at in on an of the with and or for that to is from".split())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def norm(text):
    return unicodedata.normalize("NFKC", text).casefold()


def fingerprint(text):
    alnum = "".join(char for char in norm(text) if char.isalnum())
    require(alnum, "empty normalized utterance")
    return digest(alnum.encode("utf-8"))


def exact_phrase(text, phrase, lang):
    if lang == "zh":
        return phrase in text
    return bool(re.search(r"\b" + re.escape(phrase) + r"\b", text, re.I))


def features(text, noun, lang):
    """Literal reuse audit for these six inventories, not a semantic judge."""
    content = norm(text).replace(norm(noun), "")
    if lang == "en":
        return set(re.findall("[a-z]+", content)) - EN_CONNECTORS
    return {content[i:i + 2] for i in range(len(content) - 1)
            if all(HAN.fullmatch(c) for c in content[i:i + 2])}


def fields(value, names, context):
    require(isinstance(value, dict) and set(value) == set(names), context)


def clean(text, context):
    require(isinstance(text, str) and text and text.strip() == text
            and text.isprintable(), context)


def read_json(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def validate_worlds(worlds):
    require(isinstance(worlds, list) and len(worlds) == 6, "six worlds required")
    ids, labels, by_id = set(), set(), {}

    def check_id(identifier):
        require(isinstance(identifier, str) and IDENTIFIER.fullmatch(identifier)
                and identifier not in ids, "invalid or repeated identifier")
        ids.add(identifier)

    for i, w in enumerate(worlds, 1):
        context = f"world {i}"
        fields(w, ("id", "kind", "noun", "items"), context + " schema")
        check_id(w["id"])
        by_id[w["id"]] = w
        require(w["kind"] in ("bring", "inspect"), context + " kind")
        fields(w["noun"], LANGS, context + " nouns")
        require(isinstance(w["items"], list) and 3 <= len(w["items"]) <= 5,
                context + " inventory size")
        for item in w["items"]:
            fields(item, ("id", "zh", "en"), context + " item schema")
            check_id(item["id"])
            for lang in LANGS:
                label, noun = item[lang], w["noun"][lang]
                clean(noun, context + " noun")
                clean(label, context + " label")
                require(len(label) <= 64 and norm(label) not in labels,
                        context + " repeated or oversized label")
                require(exact_phrase(label, noun, lang), context + " absent shared noun")
                require(bool(HAN.search(label)) == (lang == "zh"), context + " language")
                labels.add(norm(label))
    require(Counter(w["kind"] for w in worlds) == {"bring": 3, "inspect": 3},
            "verb balance")

    expected = {
        3: [(1, 1), (1, 2), (1, 3)],
        4: [(1, 1), (1, 2), (2, 1), (2, 2)],
        5: [(1, 2), (2, 1), (2, 2), (2, 3), (3, 2)],
    }
    for w in worlds:
        for item, (row, col) in zip(w["items"], expected[len(w["items"])]):
            require(item["zh"].startswith(f"第{row}行第{col}列 | ") and
                    item["en"].startswith(f"R{row}C{col} | "),
                    "inconsistent public coordinates")
    return by_id


def validate_rows(worlds, rows, masked, historical):
    by_id = validate_worlds(worlds)
    require(isinstance(rows, list) and len(rows) == 192, "192 cases required")
    require(isinstance(masked, list) and len(masked) == len(rows), "masked size")
    seen, totals = set(), Counter()
    counts = {(wid, lang): Counter() for wid in by_id for lang in LANGS}
    targets = {pair: Counter() for pair in counts}
    literals = {
        (wid, lang): {o["id"]: features(o[lang], w["noun"][lang], lang)
                      for o in w["items"]}
        for wid, w in by_id.items() for lang in LANGS
    }
    for number, row in enumerate(rows, 1):
        loc = f"row {number} "
        require(isinstance(row, list) and len(row) == 6 and
                all(isinstance(s, str) for s in row), loc + "schema")
        wid, lang, text, route, target, group = row
        pair = (wid, lang)
        require(pair in counts, loc + "world/language")
        require(masked[number - 1] == row[:3], loc + "mask mismatch")
        require(group in ROUTE and route == ROUTE[group], loc + "route/group")
        clean(text, loc + "unclean text")
        require(bool(HAN.search(text)) == (lang == "zh"), loc + "language")
        require(len(text) <= (48 if lang == "zh" else 128), loc + "length")
        fp = fingerprint(text)
        require(fp not in seen, loc + "duplicate fingerprint")
        require(fp not in historical, loc + "historical fingerprint")
        seen.add(fp)
        counts[pair][group] += 1
        totals[route] += 1
        w = by_id[wid]
        noun = w["noun"][lang]
        if route == "preview":
            require(target in literals[pair], loc + "target outside world")
            targets[pair][target] += 1
        else:
            require(target == "", loc + "unexpected target")
        if route in {"preview", "clarify"}:
            verbs = ([w["kind"]] if lang == "en" else
                     ["拿来", "递给我"] if w["kind"] == "bring" else ["检查"])
            require(exact_phrase(text, noun, lang) and
                    any(exact_phrase(text, v, lang) for v in verbs), loc + "noun/verb")
        terms = literals[pair]
        overlap = features(text, noun, lang) & set().union(*terms.values())
        if group == "attribute":
            require(overlap and [k for k, t in terms.items() if overlap <= t] == [target],
                    loc + "attribute uniqueness")
        else:
            require(not overlap, loc + "attribute copied outside direct subset")
    for pair, groups in counts.items():
        require(groups == QUOTAS, "per-world/language quota")
        freq = [targets[pair][item] for item in literals[pair]]
        require(min(freq) >= 1 and max(freq) - min(freq) <= 1, "target balance")
    require(totals == {"preview": 120, "clarify": 36, "cancel": 12, "none": 24},
            "route totals")
    return {
        "worlds": len(by_id),
        "items": sum(len(w["items"]) for w in worlds),
        "cases": len(rows),
        "languages": dict(Counter(r[1] for r in rows)),
        "groups": dict(Counter(r[5] for r in rows)),
        "routes": dict(totals),
        "unique_fingerprints": len(seen),
        "prior_overlaps": len(seen & historical),
    }


def manifest():
    content = {name: (BASE / name).read_bytes() for name in LOCKED_FILES}
    sidecar = (WORLD_SHA256 + "  worlds.json\n").encode("ascii")
    require(content["inventory.sha256"] == sidecar and
            digest(content["worlds.json"]) == WORLD_SHA256,
            "inventory differs from the pre-authoring digest")
    prior = HISTORICAL.read_bytes()
    lines = prior.decode("utf-8-sig").splitlines()
    require(lines and all(re.fullmatch("[0-9a-fA-F]{64}", s) for s in lines),
            "expected one SHA-256 digest per line in historical reference")
    historical = {s.lower() for s in lines}
    stats = validate_rows(read_json(content["worlds.json"]), read_json(content["cases.json"]),
                          read_json(content["masked.json"]), historical)
    return {
        "format": 1,
        "inventory_prior_sha256": WORLD_SHA256,
        "sha256": {name: digest(content[name]) for name in LOCKED_FILES},
        "reference": {
            "path": "../past.sha256",
            "sha256": digest(prior), "lines": len(lines), "unique": len(historical),
            "fingerprint": "NFKC -> casefold -> retain isalnum -> UTF-8 -> SHA-256",
        },
        "quotas_per_world_per_language": QUOTAS,
        "counts": stats,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True,
                        help="Validate the existing files without rebuilding or writing them.")
    parser.parse_args()
    current = manifest()
    frozen = read_json((BASE / "lock.json").read_bytes())
    require(current == frozen, "bundle or reference changed since the freeze")
    counts = current["counts"]
    print(f"OK  {counts['worlds']} worlds  {counts['items']} objects  "
          f"{counts['cases']} cases  {counts['unique_fingerprints']} unique  "
          f"{counts['prior_overlaps']} prior overlaps  {len(LOCKED_FILES)} files verified")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"CHECK FAILED  {exc}", file=sys.stderr)
        sys.exit(1)
