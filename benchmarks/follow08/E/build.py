"""Transfer 0.8 E data audit. Read-only checks for frozen synthetic data."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import sys
from unicodedata import normalize


HERE = Path(__file__).resolve().parent
WORLD_HASH = "200bf2a93de75e029f335bf5d6d248182cefdfbeb796aa74e7dd606bd006098d"
CASE_HASH = "98e0faaa90988a36551824a7891a1cb0ebd13a4cdcd926c1ab50b9537a8a0ad3"
MASK_HASH = "6d075317de0396e5c8604458bd4170dc1353a9fa2bcb12f3d0f0b2f7b0fc5f67"
ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
HAN = re.compile(r"[\u3400-\u9fff]")
LATIN = re.compile("[A-Za-z]")
LANGUAGES = ("zh", "en")
# Each quota applies separately to every (world, language) cell.
# Values are (route, count, count with an active offer).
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


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys)


def compact(value):
    """Ignore case, spaces, punctuation and compatibility variants."""
    return "".join(c for c in normalize("NFKC", value).casefold() if c.isalnum())


def line(value, limit=48):
    return (isinstance(value, str) and 1 <= len(value) <= limit
            and value == value.strip() and value.isprintable()
            and not any(token in value for token in ("  ", "<", ">")))


def bilingual(values, where):
    require(isinstance(values, list) and 2 <= len(values) <= 16, where)
    require(all(line(x) for x in values), where)
    require(len({x.casefold() for x in values}) == len(values), where)
    require(any(HAN.search(x) for x in values) and any(LATIN.search(x) for x in values), where)


def audit_worlds(data):
    require(isinstance(data, list) and len(data) == 4, "world count")
    ids = set()
    index = {}
    item_fields = {"id", "generation", "label", "verbs", "names", "tags",
                   "distance", "player_distance", "horizontal", "alignment"}

    def register(value, where):
        require(isinstance(value, str) and ID.fullmatch(value) and value not in ids, where)
        ids.add(value)

    for number, world in enumerate(data, 1):
        at = f"world {number}"
        require(isinstance(world, dict) and set(world) == {
            "id", "actor", "addresses", "verbs", "items"}, at + " fields")
        register(world["id"], at + " id")
        register(world["actor"], at + " actor")
        addresses = world["addresses"]
        bilingual(addresses, at + " addresses")
        require(len(addresses) == 2 and HAN.search(addresses[0]) and LATIN.search(addresses[1]),
                at + " address order")
        verbs = world["verbs"]
        require(isinstance(verbs, dict) and len(verbs) == 4, at + " verb count")
        for key, aliases in verbs.items():
            register(key, at + " verb id")
            bilingual(aliases, at + " verb aliases")
            require(sum(bool(HAN.search(x)) for x in aliases) >= 2
                    and sum(bool(LATIN.search(x)) for x in aliases) >= 2,
                    at + " action aliases per language")
            require(LATIN.search(aliases[0]) and HAN.search(aliases[1]), at + " verb order")

        objects = world["items"]
        require(isinstance(objects, list) and len(objects) == 6, at + " item count")
        items = {}
        eligible = Counter()
        positions = {key: set() for key in ("distance", "player_distance", "horizontal")}
        for ordinal, item in enumerate(objects, 1):
            here = f"{at}, item {ordinal}"
            require(isinstance(item, dict) and set(item) == item_fields, here + " fields")
            register(item["id"], here + " id")
            require(type(item["generation"]) is int and item["generation"] == 1, here + " generation")
            require(line(item["label"]), here + " label")
            bilingual(item["names"], here + " names")
            require(sum(bool(HAN.search(x)) for x in item["names"]) >= 2
                    and sum(bool(LATIN.search(x)) for x in item["names"]) >= 2,
                    here + " item aliases per language")
            for key in ("verbs", "tags"):
                values = item[key]
                require(isinstance(values, list) and values
                        and all(isinstance(x, str) and ID.fullmatch(x) for x in values)
                        and len(set(values)) == len(values), here + " " + key)
            require(set(item["verbs"]) <= verbs.keys(), here + " unknown action")
            eligible.update(item["verbs"])
            for key in (*positions, "alignment"):
                value = item[key]
                require(type(value) in (int, float) and isfinite(value), here + " numeric field")
                if key == "alignment":
                    require(-1 <= value <= 1, here + " alignment")
                else:
                    require(key == "horizontal" or value >= 0, here + " distance")
                    require(value not in positions[key], here + " tied position")
                    positions[key].add(value)
            items[item["id"]] = item
        require(eligible.keys() == verbs.keys() and max(eligible.values()) >= 3
                and min(eligible.values()) < len(objects), at + " eligibility")
        index[world["id"]] = (verbs, items)
    names = [compact(n) for w in data for i in w["items"] for n in i["names"]]
    actions = [compact(a) for w in data for aliases in w["verbs"].values() for a in aliases]
    require(len(names) == len(set(names)), "shared item alias")
    require(not any(a in n for a in actions for n in names), "action inside item alias")
    return index


def mentions(text, aliases, lang):
    if lang == "zh":
        return any(alias in text for alias in aliases)
    return any(re.search(r"(?<![A-Za-z])" + re.escape(alias) + r"(?![A-Za-z])",
                         text, re.IGNORECASE) for alias in aliases)


def audit_cases(data, worlds):
    require(isinstance(data, list) and len(data) == 256, "case count")
    seen = set()
    quotas, active, routes = Counter(), Counter(), Counter()
    for number, row in enumerate(data, 1):
        at = f"row {number}"
        require(isinstance(row, list) and len(row) == 8 and all(isinstance(x, str) for x in row),
                at + " shape")
        wid, lang, text, prior, route, verb, target, group = row
        require(wid in worlds and lang in LANGUAGES and group in GROUPS, at + " category")
        verbs, items = worlds[wid]
        require(line(text, 180) and bool(HAN.search(text)) == (lang == "zh"), at + " text")
        key = compact(text)
        require(key and key not in seen, at + " duplicate or empty")
        seen.add(key)
        require(route == GROUPS[group][0], at + " route")
        require(not prior or prior in verbs, at + " unknown offer")
        if route == "preview":
            require(verb in verbs and target in items and verb in items[target]["verbs"],
                    at + " invalid pair")
            require(not prior or prior == verb, at + " offer mismatch")
            require(prior or mentions(text, verbs[verb], lang), at + " missing action")
            require(group == "spatial" or mentions(text, items[target]["names"], lang),
                    at + " missing target")
            if group == "offered":
                require(not mentions(text, verbs[verb], lang), at + " repeated offer")
        else:
            require(verb == target == "", at + " unexpected pair")
        quotas[wid, lang, group] += 1
        active[wid, lang, group] += bool(prior)
        routes[route] += 1

    for wid in worlds:
        for lang in LANGUAGES:
            for group, (_, size, offers) in GROUPS.items():
                require(quotas[wid, lang, group] == size and active[wid, lang, group] == offers,
                        "group or offer quota")
    eligible = {(wid, action, tid) for wid, (_, items) in worlds.items()
                for tid, item in items.items() for action in item["verbs"]}
    covered = {(row[0], row[5], row[6]) for row in data if row[4] == "preview"}
    require(covered == eligible, "missing eligible pair")
    return {"worlds": len(worlds), "verbs": sum(len(v) for v, _ in worlds.values()),
            "items": sum(len(i) for _, i in worlds.values()), "cases": len(data),
            "distinct": len(seen), "offers": sum(active.values()), "routes": dict(routes)}


def frozen(name):
    data = (HERE / name).read_bytes()
    require(data.endswith(b"\n") and b"\r" not in data, name + " line endings")
    require(not data.decode("utf-8").startswith("\ufeff"), name + " byte order mark")
    return data


def check():
    names = ("worlds.json", "cases.json", "README.md", "build.py")
    raw = {name: frozen(name) for name in names}
    hashes = {name: sha256(raw[name]).hexdigest() for name in names}
    worlds = audit_worlds(decode(raw["worlds.json"]))
    cases = decode(raw["cases.json"])
    counts = audit_cases(cases, worlds)
    masked = frozen("masked.json")
    require(sha256(masked).hexdigest() == MASK_HASH, "mask seal")
    require(decode(masked) == [row[:4] for row in cases], "mask mismatch")
    require(hashes["worlds.json"] == WORLD_HASH, "world seal")
    require(hashes["cases.json"] == CASE_HASH, "case seal")
    expected = {"version": "0.8", "sha256": hashes, "counts": counts}
    require(decode(frozen("lock.json")) == expected, "lock mismatch")
    print(json.dumps(expected, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True, help="verify frozen files")
    parser.parse_args()
    try:
        check()
    except (OSError, TypeError, KeyError, OverflowError, ValueError) as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
