"""Rebuild the issue-review queue from sealed suggestions without passing answers to the ranker."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
STUDY = HERE / "transfer/3op"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def ranked(panel, ranker, weights):
    public = STUDY / panel / "open"
    worlds = {w["id"]: w for w in load(public / "worlds.json")}
    first = load(public / "masked.json")
    follow = load(public / "follow.json")
    require(len(first) == 256 and len(follow) == 96 and len(worlds) == 4, "incomplete panel")
    inputs = [[*row, ""] for row in first] + follow
    folder = STUDY / "predictions" / panel
    seal = load(folder / "seal.json")
    raw = (folder / "port-dotnet.jsonl").read_bytes()
    require(sha256(raw).hexdigest() == seal["port-dotnet.jsonl"], "capture changed")
    header, *body = raw.decode("utf8").splitlines()
    schema = json.loads(header)
    require(schema["columns"][:4] == ["route", "verb", "target", "reason"]
            and schema["n"] == len(body) >= len(inputs), "unexpected trace")
    passive = [json.loads(row)[:4] for row in body[:len(inputs)]]
    scored = []
    for number, (row, suggestion) in enumerate(zip(inputs, passive, strict=True), 1):
        if suggestion[0] != "preview":
            continue
        scene, _, line, offered, previous = row
        phase = "followup" if previous else "offer" if offered else "request"
        features = ranker["keys"](line, phase, *suggestion[1:], worlds[scene])
        score = sum(weights.get(k, 0) for k in features)
        scored.append((-score, number))
    return [n for _, n in sorted(scored)], inputs, passive


def measure(panel, order, inputs, passive):
    sealed = STUDY / panel / "sealed"
    opening = load(sealed / "cases.json")
    replies = load(sealed / "answers.json")
    cases = [[*r[:4], "", *r[4:]] for r in opening] + replies
    require([r[:5] for r in cases] == inputs, "answers shifted")
    failures = {i for i in order if passive[i - 1][:3] != cases[i - 1][5:8]}
    budgets = {}
    for pct in (1, 3, 5, 10, 20):
        n = math.ceil(len(order) * pct / 100)
        budgets[str(pct)] = [n, len(failures.intersection(order[:n]))]
    return {"order": order, "previews": len(order), "wrong": len(failures), "budgets": budgets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    args = parser.parse_args()
    root = args.kit.resolve() / "review"
    for script in ("check", "reproduce"):
        runpy.run_path(str(root / (script + ".py")))["check"]()
    ranker = runpy.run_path(str(root / "rank.py"))
    weights = ranker["read"](root / "weights.json", ranker["WEIGHTS"])
    # Finish both orderings before opening either answer file.
    queued = {p: ranked(p, ranker, weights) for p in ("O", "P")}
    report = {p: measure(p, *row) for p, row in queued.items()}
    expected = (HERE / "review17.json").read_bytes()
    require(sha256(expected).hexdigest() == "a64e59e6181c7d6a8d92c2031d97622f8d3212c285a9297ebe85a595984c0014", "reference report changed")
    require(json.loads(expected) == report, "review order or recall changed")
    for p, record in report.items():
        reviewed, caught = record["budgets"]["10"]
        print(p, "reviewed", reviewed, "of", record["previews"], "found", caught, "errors of", record["wrong"])


if __name__ == "__main__":
    main()
