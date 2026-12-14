"""Verify the sealed independent transfer fixtures with the standard library."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent
FILES = ("README.md", "audit.json", "cases.json", "masked.json", "verify.py", "worlds.json")
GROUPS = dict(named=8, offered=3, repair=3, spatial=4, cancel=4, ambiguous=3, report=4, aside=3)
OFFERS = dict(offered=3, repair=2, spatial=2, cancel=4, ambiguous=2, report=2, aside=1)
ROUTES = dict(cancel="cancel", ambiguous="clarify", report="none", aside="none")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def source(filename):
    raw = (ROOT / filename).read_bytes()
    text = raw.decode("utf-8")
    require(not text.startswith("\ufeff") and "\r" not in text and text.endswith("\n"), filename)
    require(unicodedata.normalize("NFC", text) == text, filename)
    return raw


def contains(text, phrase):
    term = phrase.casefold()
    if term.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text.casefold()) is not None
    return term in text.casefold()


def main():
    files = {name: source(name) for name in FILES}
    digest = {name: sha256(raw).hexdigest() for name, raw in files.items()}
    manifest = "".join(f"{digest[name]}  {name}\n" for name in FILES)
    require(source("SHA256SUMS") == manifest.encode(), "SHA256SUMS mismatch")
    worlds, cases, masked, audit = (
        json.loads(files[name + ".json"]) for name in ("worlds", "cases", "masked", "audit")
    )
    require(audit["worlds_sha256"] == digest["worlds.json"] and audit["index_base"] == 0, "freeze")
    require(len(cases) == 256 and masked == [r[:4] for r in cases], "mask or size")
    require(len({r[2].casefold() for r in cases}) == len(cases), "repeated utterance")
    order = [sha256("\x1f".join(["coop09-v1"] + r[:3]).encode()).digest() for r in cases]
    require(order == sorted(order), "row order")
    index = {w["id"]: w for w in worlds}
    require(len(index) == len(worlds) == 4 and index.keys() == audit["geometry"].keys(), "worlds")
    legal, seen = set(), set()
    for wid, w in index.items():
        geo = audit["geometry"][wid]
        items = w["items"]
        require(len(w["verbs"]) == 4 and len(w["addresses"]) == 2, wid)
        require(w["addresses"][0].lower() == w["actor"], wid)
        require(len(items) == len({t["id"] for t in items}) == 6, wid)
        require(len({tuple(t["verbs"]) for t in items}) > 1, wid)
        for t in items:
            key = t["id"]
            require(t["generation"] == 1 and t["label"] in t["names"], key)
            require(0 < len(set(t["verbs"])) == len(t["verbs"]) and set(t["verbs"]) <= set(w["verbs"]), key)
            legal.update((wid, v, key) for v in t["verbs"])
            x, y = geo["points"][key]
            distance = math.hypot(x, y)
            require(t["horizontal"] == x and t["distance"] == round(distance, 3), key)
            require(t["player_distance"] == round(math.dist(geo["player"], (x, y)), 3), key)
            require(t["alignment"] == round(y / distance, 4), key)
        for lang in ("en", "zh"):
            subset = [r for r in cases if r[:2] == [wid, lang]]
            require(Counter(r[7] for r in subset) == GROUPS, (wid, lang, "groups"))
            require(Counter(r[7] for r in subset if r[3]) == OFFERS, (wid, lang, "offers"))
    for group in ("repair", "ambiguous", "spatial"):
        require(set(audit[group]) == {str(i) for i, r in enumerate(cases) if r[7] == group}, group)
    for key, group in (("action_then_cancel", "cancel"), ("incidental_overlap", "aside")):
        rows = [cases[i] for i in audit[key]]
        require(len(rows) == len({tuple(r[:2]) for r in rows if r[7] == group}) == 8, key)

    filtered = 0
    split = set()
    for i, row in enumerate(cases):
        require(len(row) == 8 and all(isinstance(cell, str) for cell in row), i)
        wid, lang, text, offer, route, verb, target, group = row
        require(bool(text.strip()) and bool(re.search(r"[\u4e00-\u9fff]", text)) == (lang == "zh"), i)
        verbs, items = index[wid]["verbs"], index[wid]["items"]
        require(not offer or offer in verbs, i)
        require(route == ROUTES.get(group, "preview"), i)
        if route == "preview":
            require((wid, verb, target) in legal and offer in ("", verb), i)
            seen.add((wid, verb, target))
        else:
            require(verb == target == "", i)

        k = str(i)
        counts = Counter(a.casefold() for t in items for a in t["names"])
        mentions = {t["id"] for t in items for a in t["names"]
                    if counts[a.casefold()] == 1 and contains(text, a)}
        action = verb
        if group in ("named", "offered"):
            require(mentions == {target}, i)
        elif group == "repair":
            old = audit["repair"][k]
            require(old != target and mentions == {old, target} and (wid, verb, old) in legal, i)
        elif group == "ambiguous":
            action, shared, options = audit[group][k]
            require(not mentions and (not shared or contains(text, shared)), i)
            valid = [t["id"] for t in items if action in t["verbs"] and (not shared or shared in t["names"])]
            require(offer in ("", action) and options == valid and len(valid) >= 2, i)
        elif group == "spatial":
            field, direction, second, margin, count = audit[group][k]
            require(field in ("horizontal", "distance", "player_distance", "alignment"), i)
            require(not mentions and direction in ("min", "max"), i)
            ordered = sorted(items, key=lambda t: t[field], reverse=direction == "max")
            valid = [t for t in ordered if verb in t["verbs"]]
            require(count == len(valid) >= 2 and [target, second] == [t["id"] for t in valid[:2]], i)
            require(0 < margin == round(abs(valid[0][field] - valid[1][field]), 4), i)
            filtered += ordered[0]["id"] != target
        if action and not offer and not any(contains(text, a) for a in verbs[action]):
            left, right = audit["discontinuous_phrases"][k]
            require(f"{left} {right}" in verbs[action], i)
            require(0 <= text.casefold().find(left) < text.casefold().find(right), i)
            split.add(k)
    require(split == set(audit["discontinuous_phrases"]), "split phrases")
    require(legal == seen and len(seen) == 72 and filtered == 5, "coverage")
    print(f"OK  {len(worlds)} worlds  {len(cases)} cases  {len(seen)} legal pairs  {filtered} filtered extrema")
    print(dict(sorted(Counter(r[4] for r in cases).items())))


if __name__ == "__main__":
    main()
