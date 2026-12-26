"""Load the hand-written dialogue, check its invariants and fingerprint the full input."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scenes import worlds

MODES = ("passive", "all", "after", "late_deny", "replace", "lost_ack")
HOLD = ("none", "clarify")


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return sha256((raw + "\n").encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def key(text):
    return " ".join(normalize("NFKC", text).casefold().split())


def load_scene(world, seen):
    sid = world["id"]
    verbs = world["verbs"]
    names = {t["id"]: {t["label"], *t["names"]} for t in world["items"]}
    shared = set.intersection(*names.values())
    unseen = set(world["public_nouns"]) - set.union(*names.values())
    aliases = [key(a) for forms in verbs.values() for a in forms]
    require(len(aliases) == len(set(aliases)) and shared and unseen, sid + " vocabulary")
    pairs = {(v, obj["id"]) for obj in world["items"] for v in obj["verbs"]}
    path = HERE / (sid + ".txt")
    rows = []
    for number, raw in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        if not raw or raw.startswith("#"):
            continue
        ref = f"{path.name}:{number}"
        lang, topic, expected, pending, lead, text = raw.split("|")
        require(lang in ("zh", "en") and topic and bool(lead) == bool(pending), ref)
        for line in ([lead, text] if lead else [text]):
            require(line and key(line) not in seen and len(line.encode("utf-16-le")) <= 512, ref)
            seen.add(key(line))
        prior = pending.split(":") if pending else ["", ""]
        if lead:
            # Keep the first turn explicit even if the reply needs a pronoun or an edit.
            actions = [v for v, forms in verbs.items() if any(a in key(lead) for a in forms)]
            objects = [t for t, terms in names.items() if any(a in key(lead) for a in terms - shared)]
            require(tuple(prior) in pairs and [*actions, *objects] == prior, ref + " opening")
        if expected in ("hold", "cancel"):
            truth = [expected, "", ""]
        else:
            pair = expected.split(":")
            require(tuple(pair) in pairs, ref + " unknown pair")
            truth = ["preview", *pair]
        require((topic == "missing") == any(a in key(text) for a in unseen), ref + " absence")
        if topic == "distance":
            require(not any(a in key(text) for a in set.union(*names.values()) - shared), ref + " distance")
        if topic in ("carry_verb", "carry_target", "keep"):
            require(lead and truth[0] == "preview", ref)
            same = [a == b for a, b in zip(prior, truth[1:], strict=True)]
            require(same == [topic != "carry_target", topic != "carry_verb"], ref + " edit")
        rows.append(dict(ref=ref, topic=topic, inputs=[sid, lang, text, "", lead],
                         prior=prior, truth=truth))
    for lang in ("zh", "en"):
        subset = [r for r in rows if r["inputs"][1] == lang]
        require(Counter(r["truth"][0] for r in subset) == {"preview": 14, "cancel": 6, "hold": 10}
                and sum(bool(r["inputs"][4]) for r in subset) == 11, sid + " " + lang)
        require(Counter(r["truth"][2] for r in subset if r["truth"][2]) == {t: 7 for t in names},
                sid + " target balance")
    require(Counter(r["truth"][1] for r in rows if r["truth"][1]) == {v: 7 for v in verbs},
            sid + " action balance")
    return rows


def freeze():
    scenes, seen = worlds(), set()
    cases = [r for w in scenes for r in load_scene(w, seen)]
    spec = {"worlds": scenes, "rows": cases, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    fixture, fingerprint = freeze()
    print("Rows", len(fixture["rows"]), "SHA-256", fingerprint)
    print("Topics", dict(Counter(r["topic"] for r in fixture["rows"])))
