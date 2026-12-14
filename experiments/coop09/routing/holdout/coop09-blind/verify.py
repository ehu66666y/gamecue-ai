"""Check the sealed data and answer references locally. No imports from either engine."""
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
FILES = ("README.md", "audit.json", "cases.json", "masked.json", "verify.py", "worlds.json")
ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
HAN = re.compile(r"[\u3400-\u9fff]")
LATIN = re.compile(r"[a-zA-Z]")
GROUPS = {
    "named": ("preview", 8, 0),
    "offered": ("preview", 3, 3),
    "spatial": ("preview", 4, 2),
    "repair": ("preview", 3, 2),
    "cancel": ("cancel", 4, 4),
    "report": ("none", 4, 2),
    "ambiguous": ("clarify", 3, 2),
    "aside": ("none", 3, 1),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compact(text):
    return "".join(ch for ch in normalize("NFKC", text).casefold() if ch.isalnum())


def line(text, limit=48):
    return (isinstance(text, str) and 0 < len(text) <= limit and text.isprintable()
            and text == text.strip() and not any(x in text for x in ("  ", "<", ">")))


def aliases(values):
    require(isinstance(values, list) and 4 <= len(values) <= 16, "alias count")
    require(all(line(v) for v in values), "alias text")
    require(len(set(v.casefold() for v in values)) == len(values), "alias collision")
    for script in (HAN, LATIN):
        require(sum(bool(script.search(v)) for v in values) >= 2, "bilingual aliases")


def mentions(text, values, lang):
    if lang == "zh":
        return any(v in text for v in values)
    return any(re.search(r"(?<![a-zA-Z])" + re.escape(v) + r"(?![a-zA-Z])", text, re.I)
               for v in values)


def unique_keys(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def read_seal():
    contents, expected = {}, []
    for filename in FILES:
        raw = (HERE / filename).read_bytes()
        require(raw.endswith(b"\n") and b"\r" not in raw, "line endings")
        require(not raw.startswith(b"\xef\xbb\xbf"), "byte order mark")
        expected.append(f"{sha256(raw).hexdigest()}  {filename}\n")
        if filename.endswith(".json"):
            contents[filename] = json.loads(raw.decode("utf8"), object_pairs_hook=unique_keys)
    seal = (HERE / "SHA256SUMS").read_bytes()
    require(seal == "".join(expected).encode("ascii"), "manifest mismatch")
    return contents, sha256(seal).hexdigest()


def check_worlds(worlds):
    require(len(worlds) == 4, "world count")
    ids, words, objects, index = set(), set(), set(), {}

    def register(value):
        require(ID.fullmatch(value) and value not in ids, "invalid or reused identifier")
        ids.add(value)

    for w in worlds:
        require(set(w) == {"id", "actor", "addresses", "verbs", "items"}, "world fields")
        register(w["id"])
        register(w["actor"])
        cn, en = w["addresses"]
        require(line(cn) and line(en) and HAN.search(cn) and LATIN.search(en), "addresses")
        verbs, items = w["verbs"], {}
        require(len(verbs) == 4 and len(w["items"]) == 6, "world dimensions")
        for verb, names in verbs.items():
            register(verb)
            aliases(names)
            require(LATIN.search(names[0]) and HAN.search(names[1]), "alias order")
            words.update(map(compact, names))
        for obj in w["items"]:
            require(set(obj) == {"id", "generation", "label", "verbs", "names", "tags",
                                 "distance", "player_distance", "horizontal", "alignment"}, "item fields")
            register(obj["id"])
            require(type(obj["generation"]) is int and obj["generation"] == 1, "generation")
            aliases(obj["names"])
            require(line(obj["label"]) and obj["label"].casefold() == obj["names"][0], "label")
            for value in map(compact, obj["names"]):
                require(value and value not in objects, "duplicate item name")
                objects.add(value)
            for field in ("tags", "verbs"):
                values = obj[field]
                require(values and len(set(values)) == len(values) and all(map(ID.fullmatch, values)),
                        "tags or actions")
            require(set(obj["verbs"]) <= verbs.keys(), "action not in world")
            items[obj["id"]] = obj
        for field in ("distance", "player_distance", "horizontal", "alignment"):
            values = [item[field] for item in items.values()]
            require(len(set(values)) == 6 and all(isfinite(v) for v in values), "ambiguous coordinates")
            if field == "alignment":
                require(all(-1 <= v <= 1 for v in values), "alignment")
            elif field != "horizontal":
                require(min(values) >= 0, "distance")
        index[w["id"]] = (verbs, items)
    require(not any(v in n for v in words for n in objects), "action alias embedded in item name")
    return index


def check_rows(index, cases, masked, audit):
    require(len(cases) == 256 and masked == [r[:4] for r in cases], "rows or masking")
    notes = {n["row_1based"]: n for n in audit}
    require(len(notes) == len(audit) == 112, "audit size")
    seen, covered = set(), set()
    counts, offered, cancels = Counter(), Counter(), Counter()
    for number, row in enumerate(cases, 1):
        err = f"row {number}"
        require(len(row) == 8 and all(isinstance(c, str) for c in row), err)
        wid, lang, text, prior, route, verb, target, group = row
        verbs, items = index[wid]
        require(lang in ("zh", "en") and bool(HAN.search(text)) == (lang == "zh"), err)
        key = compact(text)
        require(line(text, 180) and key and key not in seen, err)
        seen.add(key)
        require(GROUPS[group][0] == route and (not prior or prior in verbs), err)
        counts[wid, lang, group] += 1
        offered[wid, lang, group] += bool(prior)
        note = notes.get(number)
        require(bool(note) == (group in ("repair", "ambiguous", "spatial", "cancel")), err)
        if route == "preview":
            require(verb in items[target]["verbs"] and (not prior or prior == verb), err)
            require(prior or mentions(text, verbs[verb], lang), err)
            require(group == "spatial" or mentions(text, items[target]["names"], lang), err)
            covered.add((wid, verb, target))
        else:
            require(verb == target == "", err)
        if group == "offered":
            require(not mentions(text, verbs[verb], lang), err)
        if group == "spatial":
            choose = {"min": min, "max": max}[note["order"]]
            require(choose(items, key=lambda k: items[k][note["axis"]]) == target, err)
        if group == "repair":
            rejected = items[note["rejected"]]
            require(rejected["id"] != target and verb in rejected["verbs"], err)
            require(mentions(text, rejected["names"], lang), err)
        if group == "ambiguous":
            action, options = note["verb"], note["choices"]
            require(prior == action if prior else mentions(text, verbs[action], lang), err)
            require(len(options) == len(set(options)) == 2, err)
            require(all(action in items[k]["verbs"] for k in options), err)
        if group == "cancel":
            kind = note["kind"]
            cancels[kind] += 1
            names = [i for i in items.values() if mentions(text, i["names"], lang)]
            require(not names if kind == "general" else len(names) == 1 and prior in names[0]["verbs"], err)
            if kind == "interrupted":
                require(mentions(text, verbs[prior], lang), err)
    for wid in index:
        for language in ("zh", "en"):
            for category, (_, total, active) in GROUPS.items():
                require(counts[wid, language, category] == total, "group allocation")
                require(offered[wid, language, category] == active, "prior allocation")
    eligible = {(wid, v, item) for wid, (_, items) in index.items()
                for item, obj in items.items() for v in obj["verbs"]}
    require(eligible == covered and len(eligible) == 73, "pair coverage")
    require(cancels == {"general": 16, "targeted": 8, "interrupted": 8}, "withdrawals")


if __name__ == "__main__":
    data, digest = read_seal()
    check_rows(check_worlds(data["worlds.json"]), data["cases.json"], data["masked.json"], data["audit.json"])
    print(f"Verified 4 worlds, 256 requests, 73 eligible pairs, 112 audit notes. SHA256SUMS {digest}")
