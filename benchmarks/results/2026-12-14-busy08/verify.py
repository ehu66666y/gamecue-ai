"""Verify the frozen specialist timing study without loading a game, native code or models."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PROTOCOL = "0ccb21bf6a0b6b94241aef7981172b594acd99b381db620f316c484067917fdb"
LABELS = {"ferry.guide": ("wait", "pier", "shore"), "ferry.ask": ("unknown", "time", "fare", "inn")}
CSV_FIELDS = ("task", "id", "language", "mode", "repeat", "expected", "actual", "reason",
              "votes", "checks", "budgetMs", "workerUs", "wallUs")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name, digest):
    raw = (HERE / name).read_bytes()
    require(sha(raw) == digest, f"Changed input {name}")
    return raw.decode("utf-8")


def probe(rows, setup):
    require(len(rows) == 8 and setup["priorWorkerAlive"] == [True, True], "Incomplete timeout probe")
    output = {}
    for index, build in enumerate(("0.7.0", "0.8-dev")):
        cases = rows[index * 4:index * 4 + 4]
        reasons = ["timeout", "backendError" if index == 0 else "busy", "halted", "ok"]
        for row, request, reason in zip(cases, ("expire", "immediate", "stop", "fresh"), reasons, strict=True):
            require((row["build"], row["request"], row["reason"]) == (build, request, reason),
                    "Unexpected probe order or outcome")
            expected = ("walk", "pier", "1") if reason == "ok" else ("stop", "wait", "0")
            require((row["action"], row["choiceId"], row["requiresConfirmation"]) == expected,
                    "Unexpected action in probe")
        require(int(cases[0]["elapsedUs"]) >= setup["budgetMs"] * 1000, "Premature timeout")
        require(int(cases[1]["elapsedUs"]) < setup["delayMs"] * 1000, "Probe waited for old worker")
        output[build] = {"sequence": reasons, "immediateUs": int(cases[1]["elapsedUs"])}
    return output


def expected_order(config, cases):
    modes = config["modes"]
    for repeat in range(1, config["repeats"] + 1):
        for task in LABELS:
            for i, case in enumerate(c for c in cases if c["task"] == task):
                offset = (repeat + i) % len(modes)
                for mode in modes[offset:] + modes[:offset]:
                    if mode != "guarded" or task == "ferry.guide":
                        yield str(repeat), case, mode


def unpack(batch, run, config, order):
    # Reconstruct the exact CSV emitted by Fit before the TSV normalization.
    raw = io.StringIO(newline="")
    writer = csv.DictWriter(raw, CSV_FIELDS, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for j, (row, (repeat, case, mode)) in enumerate(zip(batch, order, strict=True), 1):
        require((int(row["run"]), int(row["number"]), row["case"], row["repeat"], row["mode"]) ==
                (run["run"], j, case["case"], repeat, mode), f"Case order mismatch in run {run['run']}, row {j}")
        row.update(case, budgetMs=config["budgetMs"])
        writer.writerow(row)
        row["wallUs"], row["workerUs"] = int(row["wallUs"]), int(row["workerUs"])
        require(row["wallUs"] >= row["workerUs"] >= 0 and row["wallUs"] > 0, "Invalid timing")
        labels = LABELS[row["task"]]
        require(row["actual"] in labels and row["expected"] in labels, "Unknown choice")
        require(row["reason"] in ("ok", "lowConfidence", "halted", "timeout", "budget", "busy"),
                "Unexpected reason or backend failure")
        require(row["reason"] == "ok" or row["actual"] == labels[0], "Active choice on failure")
        for key in ("votes", "checks"):
            if row[key]:
                votes = row[key].split("|")
                require(len(votes) <= 3 and set(votes).issubset(labels), "Unknown or extra vote")
        if row["reason"] in ("busy", "timeout"):
            require(not row["votes"] and not row["checks"], "Stale votes")
        if row["reason"] == "busy":
            require(row["workerUs"] == 0, "Busy call inherited worker time")
    require(sha(raw.getvalue().encode("utf-8")) == run["originalCSV"], f"CSV mismatch in run {run['run']}")


def counts(rows):
    outcomes = Counter(r["reason"] for r in rows)
    return {"attempts": len(rows), "busy": outcomes["busy"], "timeouts": outcomes["timeout"],
            "budgetSkips": outcomes["budget"], "backendErrors": outcomes["backendError"],
            "overBudget": sum(r["wallUs"] > r["budgetMs"] * 1000 for r in rows),
            "wrongMovementPreviews": sum(r["task"] == "ferry.guide" and r["expected"] != r["actual"] != "wait"
                                         for r in rows)}


def summarize(rows):
    first = [r for r in rows if r["repeat"] == "1"]
    busy = sorted(r["wallUs"] for r in rows if r["reason"] == "busy")
    return {**counts(rows), "firstPassAttempts": len(first),
            "firstPassMatches": sum(r["actual"] == r["expected"] for r in first),
            "workerSamples": sum(r["workerUs"] > 0 for r in rows),
            "timeoutsWithWorkerSample": sum(r["reason"] == "timeout" and r["workerUs"] > 0 for r in rows),
            "busyP95Us": busy[(95 * len(busy) - 1) // 100] if busy else None,
            "busyMaxUs": busy[-1] if busy else None}


def recompute():
    config = json.loads(load("protocol.json", PROTOCOL))
    tables = {name: list(csv.DictReader(io.StringIO(load(name, digest)), delimiter="\t"))
              for name, digest in config["files"].items()}
    cases = tables["cases.tsv"]
    require(len(cases) == len({c["id"] for c in cases}) == 64, "Missing or repeated cases")
    require(Counter(c["task"] for c in cases) == {"ferry.guide": 48, "ferry.ask": 16}, "Wrong task counts")
    order = list(expected_order(config, cases))
    timings = tables["timing.tsv"]
    require(len(order) == 1104 and len(timings) == len(config["runs"]) * len(order), "Truncated timing table")
    report = {"uniqueCases": len(cases), "attempts": len(timings),
              "probe": probe(tables["probe.tsv"], config["probe"]), "runs": [],
              "pilot": {}, "interleaved": {}, "wrongMovementPreviews": []}
    groups = {}
    for index, run in enumerate(config["runs"]):
        batch = timings[index * len(order):(index + 1) * len(order)]
        unpack(batch, run, config, order)
        groups.setdefault((run["stage"], run["schedule"]), []).extend(batch)
        report["runs"].append({k: run[k] for k in ("run", "stage", "schedule")} | counts(batch))
        for r in batch:
            if r["task"] == "ferry.guide" and r["expected"] != r["actual"] != "wait":
                report["wrongMovementPreviews"].append({k: r[k] for k in
                    ("run", "number", "id", "repeat", "mode", "expected", "actual", "votes", "checks", "wallUs")})
    for (stage, schedule), rows in groups.items():
        require(len(rows) == 4416, "Unequal batches")
        report[stage][schedule] = summarize(rows)
        if stage == "interleaved":
            report[stage][schedule]["modes"] = {
                mode: summarize([r for r in rows if r["mode"] == mode]) for mode in config["modes"]}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the supplied summary")
    args = parser.parse_args()
    report = recompute()
    if args.check:
        expected = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
        require(report == expected, "Summary differs from the captured rows")
        print(f"PASS busy08: {len(report['runs'])} original CSV hashes, {report['attempts']} attempts, "
              f"{report['uniqueCases']} distinct cases and both timeout probes")
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
