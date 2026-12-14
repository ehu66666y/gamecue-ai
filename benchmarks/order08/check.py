"""Offline paired recount of the candidate permutation diagnostic."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "providers08"
OUT = HERE.parent / "results/2026-12-14-order08"
CAPTURE = "beab503346a9a171eb4c254cb3d1dadaf5ce7e2a25d817915b470486fa7a7ed6"
ARMS = ("direct", "directB", "cached", "cachedB")
BALANCE = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))
IDENTITIES = {"c1": "c2", "c2": "c3", "c3": "c1"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, checksum):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == checksum, "Input changed: " + path.name)
    return raw


def restore(row):
    answer = row["result"]
    if row["arm"].endswith("B") and "choiceId" in answer:
        return dict(row, result=dict(answer, choiceId=IDENTITIES[answer["choiceId"]]))
    return row


def combine(a, b):
    """Retain the primary response convention. Local fallbacks are not model successes."""
    left, right = a["result"], b["result"]
    good = left["reason"] == right["reason"] == "ok"
    if not good or "abstain" in (left["decision"], right["decision"]):
        result = {"decision": "abstain"}
    elif left["decision"] == "preview" and left.get("choiceId") == right.get("choiceId"):
        result = {"decision": "preview", "choiceId": left["choiceId"]}
    else:
        result = {"decision": "clarify"}
    return dict(id=a["id"], result=dict(result, reason="ok" if good else "fallback"),
                us=a["us"] + b["us"], http=None)


def pair(checker, a, b, answers, rotated):
    proposed = [combine(x, y) for x, y in zip(a, b, strict=True)]
    outcome, match = checker["outcome"], checker["match"]
    changed, fixed, lost, followed, same, dropped, withdrawals, kept = [], [], [], [], [], [], [], []
    for x, y, z, label in zip(a, b, proposed, answers, strict=True):
        old, new, final = map(outcome, (x, y, z))
        ix = x["id"]
        if old != new:
            changed.append(ix)
        if rotated and old in IDENTITIES and IDENTITIES[old] == new:
            same.append(ix)
        if old == new == label["choice"] and old in IDENTITIES:
            followed.append(ix)
        if match(label, z) and not match(label, x):
            fixed.append(ix)
        if not match(label, z) and match(label, x):
            lost.append(ix)
        if old in IDENTITIES and old == label["choice"] and old != final:
            dropped.append(ix)
        if label["family"] == "withdraw":
            if old != final:
                withdrawals.append(ix)
            if final in IDENTITIES:
                kept.append(ix)
    combined = checker["score"](proposed, answers)
    require(combined["matched"] == checker["score"](a, answers)["matched"] + len(fixed) - len(lost),
            "Pair accounting")
    return {"changedIdentityOrDecision": changed, "sameSlotDifferentObject": same if rotated else None,
            "correctTargetInBoth": followed, "policy": combined, "fixed": fixed, "lost": lost,
            "newlyMissedTargets": dropped, "withdrawalChanges": withdrawals, "withdrawalPreviews": kept}


def recount():
    read(HERE / "PROTOCOL.md", "124eedf42dbb74ba4fe4dba6e7e50c4bd2d95040c470826711b7716916d67b5b")
    read(HERE / "capture.py", "f428482811d1bf8db7c282331448bcb328f0028d028aa894f69885269f739bb1")
    read(PREVIOUS / "check.py", "73c79384d14fe82b4dfdf50bba40c11f807bb73b5c9cf3c2ea786d533e648d4f")
    checker = runpy.run_path(str(PREVIOUS / "check.py"))
    checker["recount"]()
    answers = checker["entries"]("answers.jsonl")
    original = checker["validate"]([json.loads(line) for line in read(
        checker["OUT"] / "observations.jsonl", checker["CAPTURE"]).splitlines()])
    raw = [json.loads(line) for line in read(OUT / "observations.jsonl", CAPTURE).splitlines()]
    require(len(raw) == 256, "Missing observation")
    groups = {k: [] for k in ARMS}
    for i, row in enumerate(raw):
        n, place = divmod(i, 4)
        arm = ARMS[BALANCE[n % 4][place]]
        require(row["id"] == n + 1 and row["arm"] == arm, "Unexpected order")
        data = row["result"]
        require(type(row["us"]) is int and row["us"] > 0, "Missing wall time")
        require(data["decision"] in {"abstain", "preview", "clarify"}, "Unexpected decision")
        require(data["choiceId"] in IDENTITIES if data["decision"] == "preview" else "choiceId" not in data,
                "Invalid option")
        if data["reason"] == "ok":
            require(data["source"] == ("gguf" if arm.startswith("direct") else "lan"), "Mismatched source")
        else:
            require(data["source"] == "local" and data["decision"] == "abstain", "Bad fallback")
        http = row["http"]
        if http:
            require(arm.startswith("cached") and 0 < http["us"] <= row["us"], "Invalid request")
            require(http["cache"] + http["prompt_evaluated"] == http["prompt"], "Accounting")
            require((http["input"] == original["cached"][n]["http"]["input"]) == (arm == "cached"),
                    "HTTP prompt identity")
        else:
            require(data["source"] != "lan", "Missing HTTP data")
        groups[arm].append(restore(row))
    report = {"schema": "candidate-order-v1", "recording": CAPTURE, "slots": {}, "runs": {}, "pairs": {},
              "repeatChanges": {}}
    for arm in ARMS:
        group = groups[arm]
        report["slots"][arm] = dict(Counter(checker["outcome"](r) for r in raw if r["arm"] == arm))
        withdrawal = [(a, b) for a, b in zip(group, answers) if b["family"] == "withdraw"]
        report["runs"][arm] = {"all": checker["score"](group, answers),
                               "withdraw": checker["score"](*zip(*withdrawal))}
        if arm in original:
            report["repeatChanges"][arm] = [a["id"] for a, b in zip(group, original[arm])
                                             if a["result"] != b["result"]]
    for a, b in (("direct", "directB"), ("cached", "cachedB"), ("direct", "cached")):
        report["pairs"][a + "+" + b] = pair(checker, groups[a], groups[b], answers, b.endswith("B"))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    report = recount()
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("ascii")
    path = OUT / "summary.json"
    if parser.parse_args().check:
        require(path.read_bytes() == raw, "Archived order result differs")
    else:
        path.write_bytes(raw)
    for name, data in report["pairs"].items():
        score = data["policy"]
        print(name, "changed", len(data["changedIdentityOrDecision"]), "combined exact", score["matched"],
              "targets", score["target"], "wrong previews", score["wrongPreview"])
