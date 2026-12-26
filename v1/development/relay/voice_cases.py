"""Open development dialogue. Never treat these scenes as a qualification panel."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from relay_cases import HOLD, MODES, digest, key, require
from scenes import scene


def identifier(s):
    return bool(re.fullmatch(r"[a-z][a-z0-9_]{0,25}", s))


def words(values, minimum, label):
    require(isinstance(values, list) and minimum <= len(values) <= 32, label)
    require(all(isinstance(v, str) and v == v.strip() and 0 < len(v) <= 64 and v.isprintable()
                for v in values), label)
    require(len(set(map(key, values))) == len(values), "Repeated alias in " + label)


def room(data, base):
    require(set(data) == {"id", "actor", "addresses", "verbs", "items", "absent"}, "World shape")
    sid = data["id"]
    verbs, items = data["verbs"], data["items"]
    require(identifier(sid) and identifier(data["actor"]) and len(verbs) == len(items) == 4, sid)
    words(data["addresses"], 2, sid + " address")
    words(data["absent"], 6, sid + " absent")
    known = set()
    for action, tokens in verbs.items():
        require(identifier(action), action)
        words(tokens, 12, action)
        vocabulary = set(map(key, tokens))
        require(known.isdisjoint(vocabulary), "Verb collision: " + action)
        known.update(vocabulary)
    nouns = set()
    visible = []
    require(len({it["id"] for it in items}) == len(items), "Item IDs")
    for i, item in enumerate(items):
        require(set(item) == {"id", "label", "names"} and identifier(item["id"]), sid)
        words(item["names"], 10, item["id"])
        require(len(item["names"]) <= 16, "At most 16 aliases plus the label for " + item["id"])
        words([item["label"]], 1, item["id"])
        nouns.update(key(s) for s in [item["label"], *item["names"]])
        visible.append({**item, "generation": base+i, "distance": i+2, "player_distance": 5-i,
                        "alignment": 0.65, "horizontal": 2*i-3, "tags": []})
    require(nouns.isdisjoint(map(key, data["absent"])), "An absent alias is visible")
    return scene(sid, data["actor"], data["addresses"], verbs, visible, data["absent"])


def dialogue(content, world, seen):
    lines = content.splitlines()
    require(lines[0].split("\t") == "lang topic expected prior lead text".split(), "TSV header")
    pairs = {(v, t["id"]) for t in world["items"] for v in t["verbs"]}
    cases = []
    for number, line in enumerate(lines[1:], 2):
        ref = f'{world["id"]}:{number}'
        lang, topic, expected, opening, lead, text = line.split("\t")
        require(lang in ("zh", "en") and topic and bool(lead) == bool(opening), ref)
        prior = opening.split(":") if lead else ["", ""]
        require(not lead or tuple(prior) in pairs, ref + " prior")
        for s in ([lead, text] if lead else [text]):
            require(s and s == s.strip() and s.isprintable() and len(s) <= 120, ref + " line")
            require(key(s) not in seen, ref + " duplicate line: " + s)
            seen.add(key(s))
        if expected in ("hold", "cancel"):
            truth = [expected, "", ""]
        else:
            require(tuple(expected.split(":")) in pairs, ref + " action")
            truth = ["preview", *expected.split(":")]
        cases.append(dict(ref=ref, topic=topic, inputs=[world["id"], lang, text, "", lead],
                          prior=prior, truth=truth))
    for lang in ("zh", "en"):
        rows = [r for r in cases if r["inputs"][1] == lang]
        require(Counter(c["truth"][0] for c in rows) == {"preview": 24, "hold": 12, "cancel": 12}
                and sum(bool(c["inputs"][4]) for c in rows) >= 16, lang + " balance")
        require(all(len({r["truth"][i] for r in rows if r["truth"][i]}) == 4 for i in (1, 2)), lang)
    return cases


def freeze():
    worlds, rows, seen = [], [], set()
    for index, label in enumerate(("sky", "events"), 1):
        base = HERE / "voices" / label
        world = room(json.loads((base / "world.json").read_bytes()), index * 1000)
        worlds.append(world)
        rows.extend(dialogue((base / "dialogue.tsv").read_text("utf8"), world, seen))
    require(worlds[0]["id"] != worlds[1]["id"], "Same scene")
    fixture = {"worlds": worlds, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return fixture, digest(fixture)


if __name__ == "__main__":
    print(freeze()[1])
