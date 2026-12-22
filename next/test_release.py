"""Replay the released reader, including its permission and stale-state checks."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "release"
ORIGINAL = HERE / "transfer/3op"
sys.path.insert(0, str(HERE / "Developer"))
import trials

EXTRAS = ("amend", "edge", "choice", "pronoun", "axis")


def load(path):
    return json.loads(path.read_bytes())


def check(value, message):
    if not value:
        raise ValueError(message)


def inputs():
    # These are disclosed regression cases, including all earlier misses.
    # Keep their original order. Only the first five fields reach the host.
    blocks = {}
    for label in ("O", "P"):
        group = ORIGINAL / label
        worlds = load(group / "open/worlds.json")
        views = [{**world, "public_nouns": sorted({name for obj in world["items"]
                  for name in [obj["label"], *obj["names"]]})} for world in worlds]
        first = [[*row[:4], "", *row[4:]] for row in load(group / "sealed/cases.json")]
        blocks[label] = views, first + load(group / "sealed/answers.json")
    for label in EXTRAS:
        data = load(EVIDENCE / (label + ".json"))
        blocks[label] = data["worlds"], data["cases"]
    worlds, rows = [], []
    for i, (views, cases) in enumerate(blocks.values()):
        prefix = f"k{i}_"
        worlds.extend([{**v, "id": prefix + v["id"]} for v in views])
        rows.extend([[prefix + t[0], *t[1:]] for t in cases])
    return worlds, rows


def summarize(follow, cases, trace):
    """Require exact pairs and stops. A hold case allows any non-authorizing answer."""
    outputs = trace["rows"]
    schedule = list(follow.MODES)
    check(len(cases) == 1740 and len(outputs) == len(cases) * len(schedule), "incomplete matrix")
    counts = Counter()
    for pos, (case, row) in enumerate(zip(cases, outputs[:len(cases)], strict=True)):
        goal, actual = case[5:8], [row[k] for k in follow.COLUMNS[:3]]
        prefix = "known" if pos < 704 else "additional"
        if goal[0] == "hold":
            check(not row["hasToken"] and not row["canConfirm"] and actual[0] != "preview",
                  f"unexpected proposal {pos}")
            counts["hold"] += 1
            counts[prefix] += 1
        else:
            counts[prefix] += int(actual == goal)
        if goal[0] == "cancel":
            counts["withdrawals"] += 1
            check(actual == goal, f"missed stop {pos}")
        if actual[0] == "preview":
            counts["proposals"] += 1
            check(actual == goal, f"wrong proposal {pos}")
    check(counts["known"] == 676 and counts["additional"] == 1036, "unexplained score change")
    breakdown = follow.describe(trace, cases)
    for mode, result in breakdown.items():
        for key in ("gateErrors", "withoutAuthority", "duplicates", "stale", "unintended",
                    "wrongPair", "falsePreview"):
            check(result.get(key, 0) == 0, f"{mode} {key}")
        counts["writes"] += result["writes"]
    columns = follow.COLUMNS[:-1]
    records = [[row[k] for k in columns] for row in outputs]
    counts["rows"] = len(records)
    return {"counts": dict(counts), "outcomes": sha256(follow.encode(records)).hexdigest()}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, required=True, help="0.9.7 DevKit directory")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--audit-deadlines", action="store_true",
                     help="audit isolated .NET timeouts and require a complete fresh pass")
    args = cli.parse_args()
    if args.audit_deadlines:
        sys.path.insert(0, str(HERE))
        from ci_deadlines import complete_batch
        from verify import observe_lead
    receipt = load(EVIDENCE / "receipt.json")
    worlds, cases = inputs()
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    with trials.verified(args.kit) as (_, follow, folder):
        check(sha256(follow.encode([worlds, cases])).hexdigest() == receipt["fixtures"],
              "test cases changed")
        check(trials.field.KIT == receipt["kit"], "version changed")
        with follow.runner(follow.load_files(folder), dialogue=True) as probe:
            if args.audit_deadlines:
                observe_lead(probe)
            batch = follow.payload(probe, worlds, [t[:5] for t in cases])
            for host in hosts:
                if args.audit_deadlines and host == "dotnet":
                    trace = complete_batch(
                        lambda: probe.launch("dotnet", batch, args.engine, args.editor),
                        len(cases), len(follow.MODES))
                else:
                    trace = probe.launch(host, batch, args.engine, args.editor)
                observed = summarize(follow, cases, trace)
                print(host, observed, flush=True)
                check(observed == receipt["result"], "non-timing fields differ")


if __name__ == "__main__":
    main()
