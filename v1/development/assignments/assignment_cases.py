"""Build and audit the disclosed, synthetic assignment contrasts without any SDK."""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "relay")]
import backstage
import boathouse
from contrast import world
from relay_cases import HOLD, MODES, digest, key, require

PIN = "aec0003dcec85a7e04620d7ebd799ffff21900ae0ae81420ce13a71aafe2df79"
SOURCES = (("boathouse", boathouse, 501), ("backstage", backstage, 601))
LANGS = ("zh", "en")
TOPICS = ("time", "role", "speech", "final", "context")


def audit_scene(sid, source):
    pairs = {verb + " " + target for verb in source.VERBS for target, _, _ in source.ITEMS}
    require(len(pairs) == 4 and set(source.LEADS) == pairs, sid + " actions")
    require(not set(source.OTHER).intersection(source.ACTOR[1]), sid + " actor")
    require(len({p.name for p in source.PAIRS}) == 20, sid + " distinct contrasts")
    require(len(source.PAIRS) == 20, sid + " size")
    for topic in TOPICS:
        expected = Counter(p.want for p in source.PAIRS if p.name.startswith(topic + "."))
        require(expected == {pair: 1 for pair in pairs}, sid + " unbalanced " + topic)
    names = {t: set(aliases) for t, _, aliases in source.ITEMS}
    shared = set.intersection(*names.values())
    for label, leads in source.LEADS.items():
        for lead in leads:
            text = key(lead)
            actions = [v for v, aliases in source.VERBS.items() if any(x in text for x in aliases)]
            targets = [t for t, aliases in names.items() if any(x in text for x in aliases - shared)]
            require(actions + targets == label.split(), sid + " unclear opening " + lead)


def episodes(sid, source):
    audit_scene(sid, source)
    for pair in source.PAIRS:
        ref = sid + "." + pair.name
        topic = pair.name.split(".")[0]
        require((topic == "final") == pair.cancel, ref + " withdrawal")
        require((topic == "context") == (pair.foil is None), ref + " contrast")
        require(not pair.prior or pair.prior in source.LEADS, ref + " opening")
        verb, target = pair.want.split()
        if topic == "context" or pair.prior:
            old_verb, old_target = pair.prior.split()
            same = pair.name in ("context.plan", "context.same")
            require(verb == old_verb and (target == old_target) == same, ref + " repair")
        leads = source.LEADS.get(pair.prior, ("", ""))
        for lang, request, foil, lead in zip(LANGS, pair.request, pair.foil or pair.request,
                                            leads, strict=True):
            require((request == foil) == (topic == "context"), ref + " minimal context")
            for side, text, truth in (
                ("request", request, ["preview", verb, target]),
                ("foil", foil, ["cancel" if pair.cancel else "hold", "", ""]),
            ):
                opening = "" if topic == "context" and side == "foil" else lead
                require(text.strip() and len(text.encode("utf-16-le")) <= 512, ref + " length")
                yield dict(pair=ref + "." + lang, topic=topic, side=side,
                           inputs=[sid, lang, text, "", opening],
                           prior=pair.prior.split() if opening else ["", ""], truth=truth)


def freeze():
    scenes = [world(sid, src, gen) for sid, src, gen in SOURCES]
    rows = [row for sid, src, _ in SOURCES for row in episodes(sid, src)]
    unique = {tuple(map(key, r["inputs"])) for r in rows}
    require(len(unique) == len(rows) == 160, "duplicate or missing episode")
    for sid, _, _ in SOURCES:
        for lang in LANGS:
            group = [r for r in rows if r["inputs"][:2] == [sid, lang]]
            require(Counter(r["truth"][0] for r in group) ==
                    {"preview": 20, "hold": 16, "cancel": 4}, sid + " " + lang)
            require(sum(bool(r["inputs"][4]) for r in group) == 8, sid + " lead count")
    spec = dict(worlds=scenes, rows=rows, modes=MODES, holdRoutes=HOLD, policy={
        "otherPlayers": {sid: src.OTHER for sid, src, _ in SOURCES},
        "scheduleLater": False, "actForOthers": False, "unclosedQuoteIsSpeech": True,
        "pairPass": "Both sides must pass all passive checks including the opening.",
    })
    return spec, digest(spec)


if __name__ == "__main__":
    fixture, fingerprint = freeze()
    require(fingerprint == PIN, "Changed assignment fixture: " + fingerprint)
    rows = fixture["rows"]
    print(len(rows), "rows,", len({r["pair"] for r in rows}), "pairs", "SHA-256", fingerprint)
    print("Routes", dict(Counter(r["truth"][0] for r in rows)))
    print("Topics", dict(Counter(r["topic"] for r in rows)))
