"""Score a single immutable kit in Godot. Count unique cases separately from timing samples."""
from collections import Counter
import csv
import math
from statistics import median

import runner
from train import metrics

MODES = ("baseline", "guarded", "fast", "auto", "parallel", "review")


def p95(values):
    return sorted(values)[math.ceil(len(values) * .95) - 1]


def stats(records, fallback):
    first = [r for r in records if r["repeat"] == 1]
    active = sum(r["expected"] != fallback for r in first)
    result = metrics([(r["expected"], r["actual"]) for r in first], fallback)
    sample = [r["wallUs"] for r in records]
    worker = [r["workerUs"] for r in records if r["workerUs"]]
    disagreements = 0
    agreed_wrong = 0
    reviewed = 0
    fixes = 0
    regressions = 0
    for r in first:
        votes = r["votes"].split("|") if r["votes"] else []
        if len(votes) > 1:
            disagreements += len(set(votes)) > 1
            agreed_wrong += len(set(votes)) == 1 and votes[0] != r["expected"]
        if votes and r["checks"]:
            reviewed += 1
            top, n = Counter(votes).most_common(1)[0]
            before = top if 2 * n > len(votes) else fallback
            fixes += before != r["expected"] and r["actual"] == r["expected"]
            regressions += before == r["expected"] and r["actual"] != r["expected"]
    rejected = sum(r["expected"] == fallback and r["actual"] != fallback for r in first)
    missed = sum(r["expected"] != fallback and r["actual"] == fallback for r in first)
    result.update(negatives=len(first) - active, falsePositive=rejected, wrongTarget=result["wrongActive"] - rejected,
                  multiModel=sum("|" in r["votes"] for r in first),
                  halted=sum(r["reason"] == "halted" for r in first),
                  positives=active, missed=missed, disagreements=disagreements, agreedWrong=agreed_wrong,
                  reviewed=reviewed, fixedByReview=fixes, harmedByReview=regressions,
                  timingSamples=len(sample), p50Us=median(sample), p95Us=p95(sample), maxUs=max(sample),
                  workerSamples=len(worker), workerP95Us=p95(worker) if worker else None,
                  deadlineMisses=sum(r["wallUs"] > r["budgetMs"] * 1000 for r in records),
                  timeouts=sum(r["reason"] == "timeout" for r in records),
                  skipped=sum(r["reason"] == "budget" for r in records),
                  unstableCases=sum(len({x["actual"] for x in records if x["id"] == r["id"]}) > 1 for r in first))
    return result


def evaluate(engine, kit, tasks, output, split, budget, repeats):
    jobs, cases = [], []
    # Round-robin order prevents one mode always running first. No expected IDs enter Godot.
    for repeat in range(1, repeats + 1):
        for key, task in tasks.items():
            for i, row in enumerate(task["splits"][split]):
                context = task["contexts"][row["language"]]
                offset = (repeat + i) % len(MODES)
                for mode in MODES[offset:] + MODES[:offset]:
                    if mode == "guarded" and task["kind"] != "control":
                        continue
                    jobs.append({"kind": task["kind"], "mode": mode,
                                 "request": {**context, "input": row["input"]}})
                    cases.append((repeat, key, row, mode))
    results = runner.run(engine, kit, {"inputs": jobs, "budgetMs": budget}, output)
    records = []
    for (repeat, key, row, mode), reply in zip(cases, results, strict=True):
        if reply.get("reason") not in ("ok", "halted", "lowConfidence", "timeout", "budget"):
            raise ValueError(f"Invalid run {key} {row['id']} {mode} {reply.get('reason')}")
        task = tasks[key]
        actual = reply["choiceId"] if task["kind"] == "control" else (reply["routeId"] or task["keys"][0])
        if actual not in task["keys"]:
            raise ValueError("Unexpected action or route")
        review = reply.get("review", {})
        records.append(dict(task=key, id=row["id"], language=row["language"], mode=mode, repeat=repeat,
                            expected=row["expected"], actual=actual, reason=reply["reason"],
                            votes="|".join(review.get("votes", [])), checks="|".join(review.get("checks", [])),
                            budgetMs=budget, workerUs=review.get("workerUs", 0), wallUs=reply["wallUs"]))
    with (output / "decisions.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return {k: {m: stats([r for r in records if r["task"] == k and r["mode"] == m], t["keys"][0])
                for m in MODES if m != "guarded" or t["kind"] == "control"} for k, t in tasks.items()}
