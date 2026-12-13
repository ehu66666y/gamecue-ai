"""Independent read-only audit of the published Rain House field trials.

Python 3.11+, no Git, engine, model, network or original scoring code needed.
All row numbers are one-based. Run with --check for a short verification or
--json for the reconstructed tables, confidence intervals and paired changes.
"""

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path


BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
ARCHIVE = BENCH / "results" / "2026-12-13-field"
TIERS = ("generate", "intent", "offline")
ADAPTERS = ("candidate", "baseline")
TRIALS = (1, 2, 3)
PREVIEWS = {"red", "blue", "wood", "exit"}
ASIDES = {"hello", "forecast", "breakfast", "joke", "unknown"}
LABELS = PREVIEWS | ASIDES | {"cancel", "clarify", "none"}

# The lock predates the run. The other two digests are post-run integrity
# checks, not evidence of when anybody saw the questions.
LOCK_SHA = "7e0502042d4d4328eb2a94d49b9e8e4e9d1a3b90d525ee70bc2692a03fedbb2a"
CAPTURE_SHA = "43c039fa0e524278da13a0dca2cb040a33411053ccfbda315ac9063dc70c142c"
CORPUS_SHA = "13bcd62e054c3b23aa92b0888244f1600d57246a0bcc656e3a42e234b131885c"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def content(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def digest(base, names):
    h = hashlib.sha256()
    for name in sorted(names):
        h.update(name.encode("utf-8") + b"\0" + content(base / name) + b"\0")
    return h.hexdigest()


def normalized(text):
    return "".join(c for c in text.lower() if c.isalnum())


def values(obj):
    if isinstance(obj, str):
        yield normalized(obj)
    elif isinstance(obj, (dict, list)):
        for item in obj.values() if isinstance(obj, dict) else obj:
            yield from values(item)


def exclusions(original, accepted):
    # The 38 JSON files at the lock's reference revision. A standalone report
    # can verify the exact locked pair even if the old corpus is unavailable.
    parts = {
        "benchmarks": "answers-v4-test cabin-followup cabin-generalization cabin-inputs commands "
                      "guide-v4-test holdout reader-inputs transfer.lock turns-followup turns-inputs",
        "examples/cabin": "drafts replay",
        "examples/fit": "answers-train answers-valid ferry guide-train query",
        "examples/pocket": "intent lines",
        "godot/data": "cabin ferry.en ferry relations side_dialogue",
        "godot/data/edge": "checks.en checks clips control.en control gameplay.en gameplay image "
                           "motion personality search.en search video",
    }
    names = [f"{folder}/{name}.json" for folder, files in parts.items() for name in files.split()]
    present = all((ROOT / name).is_file() for name in names)
    matched = present and digest(ROOT, names) == CORPUS_SHA
    known = {"红伞", "蓝"}
    if matched:
        known = {s for name in names for s in values(json.loads(content(ROOT / name)))}
    keep, removed = [], []
    for index, row in enumerate(original, 1):
        key = normalized(row[1])
        require(key, f"empty utterance at original row {index}")
        if key in known:
            removed.append(index)
        else:
            keep.append(row)
        known.add(key)
    require(removed == [12, 13] and keep == accepted, "exclusions, order or labels changed")
    return {"removedOriginalRows": removed, "referenceCorpusVerified": matched}


def questions():
    raw = content(BENCH / "field.lock.json")
    require(hashlib.sha256(raw).hexdigest() == LOCK_SHA, "preregistration changed")
    lock = json.loads(raw)
    tables = []
    for name in ("original", "accepted"):
        data = content(ARCHIVE / f"{name}.json")
        require(hashlib.sha256(data).hexdigest() == lock[name + "Sha256"], f"{name} digest")
        tables.append(json.loads(data))
    original, accepted = tables
    require(len(original) == 112 and len(accepted) == lock["rows"], "row count")
    require(Counter(q[0] for q in accepted) == {k: lock[k] for k in ("zh", "en")}, "languages")
    require(all(q[2] in LABELS and q[3] in {"cabin", "loft"} for q in accepted), "case labels")
    checks = exclusions(original, accepted)

    # Hand-coded interpretations of the 18 positional requests only, including
    # the final correction on row 78. Player x=76, Mei x=458. The umbrellas
    # switch sides in the loft. Audit gold independently of observed labels.
    positions = {"cabin": {"red": 158, "blue": 303}, "loft": {"red": 303, "blue": 158}}
    anchors = {76: (36, 42, 43, 44, 65, 68, 69, 82, 89, 92),
               458: (21, 40, 50, 54, 62, 70, 78, 79)}
    for x, indices in anchors.items():
        for i in indices:
            _, _, expected, layout = accepted[i - 1]
            coords = positions[layout]
            require(min(coords, key=lambda color: abs(coords[color] - x)) == expected, f"layout row {i}")
    checks["spatialRowsVerified"] = sum(map(len, anchors.values()))
    return accepted, checks


def latency(rows):
    times = sorted(row[1] for row in rows)
    if not times:
        return {"n": 0}
    ranks = {f"p{p}": times[math.ceil(len(times) * p / 100) - 1] for p in (50, 95, 99)}
    return {"n": len(times), **ranks, "max": times[-1]}


def counts(cases):
    total = dict.fromkeys(("n", "correct", "wrongPreview", "missedPreview", "lostOffer",
                          "started", "moved", "effect", "worker", "timeout"), 0)
    for (_, _, gold, _), (actual, _, _, worker, same, started, moved, effect) in cases:
        total["n"] += 1
        total["correct"] += actual == gold
        total["wrongPreview"] += actual in PREVIEWS and actual != gold
        total["missedPreview"] += gold in PREVIEWS and actual not in PREVIEWS
        total["lostOffer"] += gold in ASIDES and not same
        total["started"] += started
        total["moved"] += moved
        total["effect"] += effect
        total["worker"] += worker
        total["timeout"] += actual == "timeout"
    return total


def group(cases, column):
    return {key: counts((q, r) for q, r in cases if q[column] == key)
            for key in sorted({q[column] for q, _ in cases})}


def wilson(hits, n):
    # Descriptive intervals over first-pass cases only. Replays are paired.
    if not n:
        return None
    z = statistics.NormalDist().inv_cdf(0.975)
    middle = hits + z * z / 2
    radius = z * math.sqrt(hits * (1 - hits / n) + z * z / 4)
    return [round((middle + sign * radius) / (n + z * z), 8) for sign in (-1, 1)]


def reconstruct(questions, runs):
    rows = [run["rows"] for run in runs]
    first = list(zip(questions, rows[0], strict=True))
    trials = [counts(zip(questions, run, strict=True)) for run in rows]
    pooled = [r for run in rows for r in run]
    summary = {
        "first": trials[0], "trials": trials,
        "changed": sum(len({r[0] for r in series}) > 1 for series in zip(*rows, strict=True)),
        "byLanguage": group(first, 0), "byLabel": group(first, 2),
        "misses": [i for i, (q, r) in enumerate(first, 1) if q[2] != r[0]],
        "firstUs": latency(rows[0]), "allUs": latency(pooled),
        "readerUs": latency(r for r in pooled if r[3]),
        "otherUs": latency(r for r in pooled if not r[3]),
        "prefillUs": [run["prefillUs"] for run in runs],
        "startupUs": [run["startupUs"] for run in runs],
    }
    commands = counts((q, r) for q, r in first if q[2] in PREVIEWS)
    negatives = counts((q, r) for q, r in first if q[2] not in PREVIEWS)
    issued = sum(r[0] in PREVIEWS for _, r in first)
    extra = {
        "byLayout": group(first, 3), "commands": commands, "otherCases": negatives,
        "issuedPreviews": issued,
        "wrongPreviewRows": [i for i, (q, r) in enumerate(first, 1)
                             if r[0] in PREVIEWS and q[2] != r[0]],
        "wrongCancelRows": [i for i, (q, r) in enumerate(first, 1) if r[0] == "cancel" and q[2] != r[0]],
        "offerLostOnNone": [i for i, (q, r) in enumerate(first, 1) if q[2] == "none" and not r[4]],
        "wilson95": {
            "accuracy": wilson(trials[0]["correct"], len(first)),
            "commandAccuracy": wilson(commands["correct"], commands["n"]),
            "wrongPerCase": wilson(trials[0]["wrongPreview"], len(first)),
            "wrongPerIssued": wilson(trials[0]["wrongPreview"], issued),
            "falsePositive": wilson(negatives["wrongPreview"], negatives["n"]),
            "unconfirmedEffect": wilson(trials[0]["effect"], len(first)),
        },
        "trialUs": [latency(run) for run in rows],
    }
    return summary, extra


def paired(questions, old, new):
    result = {"bothCorrect": [], "bothWrong": [], "fixed": [], "regressed": []}
    for i, (q, a, b) in enumerate(zip(questions, old, new, strict=True), 1):
        before, after = a[0] == q[2], b[0] == q[2]
        if before == after:
            result["bothCorrect" if before else "bothWrong"].append(i)
        else:
            result["fixed" if after else "regressed"].append(i)
    return result


def check_csv(questions, runs):
    columns = ("case language layout utterance expected adapter tier trial observed correct us "
               "source reader offerPreserved started moved effect").split()
    with (ARCHIVE / "trials.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        require(next(reader, None) == columns, "CSV header")
        count = 0
        for tier in TIERS:
            for trial in TRIALS:
                for adapter in ADAPTERS:
                    rows = runs[f"{tier}-{adapter}"][trial - 1]["rows"]
                    for i, (q, r) in enumerate(zip(questions, rows, strict=True), 1):
                        lang, text, gold, layout = q
                        expected = [i, lang, layout, text, gold, adapter, tier, trial,
                                    r[0], int(r[0] == gold), *r[1:]]
                        count += 1
                        require(next(reader, None) == list(map(str, expected)), f"CSV record {count}")
        require(next(reader, None) is None, "extra CSV rows")
    return count


def audit():
    cases, checks = questions()
    runs, summaries, extra = {}, {}, {}
    captures = ["environment.json"]
    env = json.loads(content(ARCHIVE / "environment.json"))
    require(env["smoke"] is False and env["models"]["threads"] == 4, "environment")
    require(env["files"]["benchmarks/field.lock.json"] == LOCK_SHA, "recorded lock")
    for tier in TIERS:
        for adapter in ADAPTERS:
            key = f"{tier}-{adapter}"
            runs[key] = []
            for trial in TRIALS:
                name = f"{key}-{trial}.json"
                run = json.loads(content(ARCHIVE / name))
                captures.append(name)
                require(run["tier"] == tier and len(run["rows"]) == len(cases), name)
                require((run["prefillUs"] > 0) == (tier == "generate"), f"prefill {name}")
                for i, row in enumerate(run["rows"], 1):
                    require(len(row) == 8 and row[0] in LABELS | {"timeout"}
                            and type(row[1]) is int and row[1] > 0 and isinstance(row[2], str)
                            and all(type(b) is bool for b in row[3:]), f"{name} row {i}")
                runs[key].append(run)
            summaries[key], extra[key] = reconstruct(cases, runs[key])
    saved = json.loads(content(ARCHIVE / "summary.json"))
    require(saved.keys() == summaries.keys(), "summary groups")
    for key, table in summaries.items():
        require(table.keys() == saved[key].keys(), f"summary keys {key}")
        for name, value in table.items():
            require(json.dumps(value, sort_keys=True) == json.dumps(saved[key][name], sort_keys=True),
                    f"summary mismatch {key}.{name}")
    checks["csvRows"] = check_csv(cases, runs)
    require(digest(ARCHIVE, captures) == CAPTURE_SHA, "capture or environment digest")
    comparisons = {tier: [paired(cases, a["rows"], b["rows"]) for a, b in zip(
        runs[f"{tier}-baseline"], runs[f"{tier}-candidate"], strict=True)] for tier in TIERS}
    checks["candidateTierChanges"] = [
        i for i, series in enumerate(zip(*(run["rows"] for tier in TIERS
                                          for run in runs[f"{tier}-candidate"]), strict=True), 1)
        if len({r[0] for r in series}) > 1]
    return {"checks": checks, "summary": summaries, "firstPass": extra, "paired": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify and print a short status")
    mode.add_argument("--json", action="store_true", help="print full independent audit as JSON")
    args = parser.parse_args()
    try:
        report = audit()
    except (OSError, ValueError, TypeError, KeyError, IndexError, csv.Error) as error:
        parser.exit(1, f"Field audit failed: {error}\n")
    if args.json:
        print(json.dumps(report, indent=2))
        return
    checks = report["checks"]
    corpus = "38 historical files verified" if checks["referenceCorpusVerified"] else (
        "locked exclusions verified, historical corpus absent or changed")
    print(f"Field audit OK. 112 -> 110 cases, {checks['csvRows']} replay rows, {corpus}.")
    if not args.check:
        for key, table in report["summary"].items():
            score = table["first"]
            low, high = report["firstPass"][key]["wilson95"]["accuracy"]
            print(f"{key:19} {score['correct']}/{score['n']}   Wilson 95% {low:.2%} to {high:.2%}"
                  f"   wrong previews {score['wrongPreview']}   changed {table['changed']}"
                  f"   p95 {table['firstUs']['p95']} us")
        for tier, pairs in report["paired"].items():
            print(f"{tier} first pass: fixed {len(pairs[0]['fixed'])}, regressed {pairs[0]['regressed']}")


if __name__ == "__main__":
    main()
