"""Replay disclosed puppet-show development contrasts, not blind test data."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from dialogue_cases import contrasts as build
from history import inconsistent, match
from reversals import run

# Pin the expanded inputs and expected answers together, before any replay.
FIXTURE_DIGEST = "50368ae5eed72b3507acdbdf50bbc44c56ff8822169e43671044d36ff00f49a8"


def contrasts():
    scenes, rows = build()
    raw = (json.dumps({"worlds": scenes, "rows": rows}, ensure_ascii=False,
                      separators=(",", ":"), sort_keys=True) + "\n").encode()
    if sha256(raw).hexdigest() != FIXTURE_DIGEST:
        raise ValueError("Changed dialogue corpus or expectations")
    if len({tuple(r[:5]) for r in rows}) != len(rows):
        raise ValueError("Duplicate dialogue")
    return scenes, rows


def review(args, scenes, rows):
    # Use the same verified developer bundle imported by reversals.run.
    import trials

    result = trials.load(args.record / (args.host + ".json"))
    modes = ("passive", "all", "lost_ack") if args.actions else ("all",)
    trials.validate(result, args.host,
                    {"worlds": scenes, "cases": [r[:5] for r in rows]}, modes)
    problems = []
    scores = {mode: Counter() for mode in modes}
    for i, trip in enumerate(result["rows"]):
        mode = modes[i // len(rows)]
        index = i % len(rows)
        case = rows[index]
        world, lang, text, offer, lead, want, verb, target, tag = case
        counts = scores[mode]
        counts[want] += 1
        counts["correct"] += match(trip, case)
        preview = trip["route"] == "preview"
        error = []
        if not match(trip, case):
            if preview:
                error.append("wrongPair" if want == "preview" else "falsePreview")
            else:
                error.append("missedRequest" if want == "preview" else
                             "missedCancel" if want == "cancel" else "failedHold")
        prior = ("spread", "silk") if lead else ("", "")
        if trip["reserved"] != bool(lead) or (trip["priorVerb"], trip["priorTarget"]) != prior:
            error.append("wrongPrior")
        if inconsistent(trip, preview, mode != "passive" and preview, mode):
            error.append("gate")
        if trip["writes"] and (trip["writtenVerb"], trip["writtenTarget"]) != (verb, target):
            error.append("wrongWrite")
        if trip["reason"] == "timeout":
            error.append("timeout")
        counts.update(error)
        if error:
            problems.append(dict(row=index, mode=mode, flags=error, case=case, observed=trip))
    for mode, counts in scores.items():
        print(args.host, mode, dict(counts))
    trials.save(args.record / (args.host + "-mismatches.json"), {
        "developmentOnly": True, "fixtures": FIXTURE_DIGEST, "scores": scores, "failures": problems,
    })
    return len(problems)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=("dotnet", "godot", "unity"), default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--record", type=Path, required=True)
    cli.add_argument("--actions", action="store_true")
    cli.set_defaults(require_safe=True)
    args = cli.parse_args()
    scenes, rows = contrasts()
    try:
        run(args, scenes, rows)
    except SystemExit:
        # Keep the canonical failure and add a joined, per-case diagnostic.
        review(args, scenes, rows)
        raise
    if review(args, scenes, rows):
        raise SystemExit("Unexpected result or incorrect initial proposal")


if __name__ == "__main__":
    main()
