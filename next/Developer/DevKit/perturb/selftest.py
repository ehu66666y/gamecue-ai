"""Seeded positive and negative controls. No engine, network or game effects."""
import argparse
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import check as suite


def need(condition, code):
    if not condition:
        raise RuntimeError(code)


def fixture():
    def obj(key, name, aliases):
        return {"id": key, "label": name, "names": aliases, "verbs": ["v", "w"],
                "distance": 1, "player_distance": 2, "horizontal": 0, "alignment": 0.2}
    world = {"id": "fixture", "actor": "private_actor", "verbs": {"v": ["v"], "w": ["w"]},
             "public_nouns": ["item", "item set", "shared", "甲", "甲乙"],
             "items": [obj("p0000", "item", ["shared", "甲"]),
                       obj("private_id", "item set", ["shared", "甲乙", "private_name"])]}
    rows = []
    for line in ["ITEM\u3000SET", "甲乙", "shared", "private_name", "item, item set", "relative"]:
        rows.append(["fixture", "x", line, "v", "preview", "v", "private_id"])
    rows.extend([["fixture", "x", "private_text", "", "none", "", ""], ["fixture", "x", "unscored", ""]])
    return {"worlds": [world], "cases": rows}


def row(route="none", verb="", target=""):
    return {"route": route, "verb": verb, "target": target, "reason": "private_reason",
            "tick": 1, "ticks": 0, "hasToken": route == "preview", "canConfirm": route == "preview"}


def reference(probe, expected):
    if probe.rule in {"empty_frame", "missing_named"}:
        return row("clarify")
    if probe.rule == "missing_open":
        return row("preview", "v", "p0000")
    if probe.rule == "revoke_verb":
        return row("preview", "w", "private_id")
    answer = expected[probe.index]
    if not answer:
        return row()
    route, verb, target = answer
    renamed = {old: new for new, old in probe.inverse.items()}
    return row(route, verb, renamed.get(target, target))


def checks(api):
    payload, expected = api.dataset(fixture())
    untouched = json.dumps(payload, sort_keys=True)
    worlds = {w["id"]: w for w in payload["worlds"]}
    turns = payload["turns"]
    original = worlds["fixture"]
    positions = list(suite.batches(worlds, turns, expected))
    need(positions == [range(8)], "batch coverage")
    data, probes, counts = suite.plan(worlds, turns, expected, positions[0])
    need(counts == {"unique_public_name": 2, "shared_or_other_name": 1, "no_literal_name": 1,
                    "name_not_public": 1, "several_mentions": 1}, "lexical selection")
    need(all(len(turn) == 4 for turn in data["turns"]), "stripped answers")
    need(all(w["public_nouns"] == original["public_nouns"] and w["actor"] == original["actor"]
             for w in data["worlds"]), "preserve vocabulary and actor")
    need(untouched == json.dumps(payload, sort_keys=True), "source mutation")
    need([p.index for p in probes if p.rule == "turn_order"] == list(range(7, -1, -1)), "reversed input")
    renamed, inverse = suite.transform(original, "rename_ids", "")
    need(not set(inverse).intersection(inverse.values()), "disjoint renaming")
    need([inverse[t["id"]] for t in renamed["items"]] == ["p0000", "private_id"], "inverse identity")
    need(suite.References({**original, "public_nouns": []}).classify("甲乙", "private_id") == "no_glossary",
         "no vocabulary inference")
    need(suite.References(original).classify("items", "p0000") == "no_literal_name", "word boundary")
    need(len(probes) == 52, "probe count")
    real = [reference(p, expected) for p in probes]
    out = suite.result()
    anchor = suite.evaluate(out, probes, expected, real)
    need(out["failures"] == 0, "positive control")
    need(out["rules"]["missing_open"]["previews"] == 4, "changing meaning allowed")
    need(out["rules"]["revoke_verb"]["previews"] == 6, "other permitted verb allowed")
    need(out["rules"]["label"]["checked"] == 7, "unscored handling")
    injected = [
        ("turn_order", 0, row(), "route_changed"),
        ("baseline", 0, row("preview", "w", "private_id"), "verb_changed"),
        ("item_order", 0, row("preview", "v", "p0000"), "target_changed"),
        ("rename_ids", 0, row("preview", "v", next(k for k, v in inverse.items() if v == "p0000")), "target_changed"),
        ("missing_named", 1, row("preview", "v", "p0000"), "substituted_after_removal"),
        ("revoke_verb", 0, row("preview", "v", "private_id"), "revoked_verb"),
        ("empty_frame", 3, row("preview", "w", "private_id"), "empty_frame_preview"),
        ("baseline", 6, {**row(), "hasToken": True}, "receipt_mismatch"),
        ("baseline", 6, row("running"), "unexpected_state"),
        ("baseline", 6, {**row(), "applied": True}, "unexpected_fields"),
        ("baseline", 6, row("none", "v", "private_id"), "action_on_nonpreview"),
        ("missing_open", 2, row("preview", "v", "private_id"), "outside_frame"),
        ("missing_open", 2, row("none"), "route_changed"),
    ]
    for rule, index, corrupted, code in injected:
        pos = next(i for i, p in enumerate(probes) if p.rule == rule and p.index == index)
        altered = list(real)
        altered[pos] = corrupted
        out = suite.result()
        suite.evaluate(out, probes, expected, altered, anchor if rule == "missing_open" else None)
        need(out["codes"][code] > 0, "missed " + code)
        need(any(e["case"] == index + 1 and e["code"] == code for e in out["examples"]), "source index")
        need("private_" not in json.dumps(out), "private field in report")
    return {"status": "passed", "positiveRequests": len(real), "injectedFaults": len(injected)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    args = parser.parse_args()
    print(json.dumps(checks(suite.api_at(args.kit)), sort_keys=True))
