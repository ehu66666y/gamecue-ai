"""Exercise the kit's generation changes on a subset of frozen development rows.

This is a separate authority check. Never count the schedule variants as new
language examples. In new_frame all IDs are reused by new instances BEFORE
the player's next utterance. An explicit new request can name a current prop.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_conversation import contrasts, FIXTURE_DIGEST
from history import match, non_timing_digest

# Zero-based IDs in the pinned 360-row corpus. First group names both slots.
# The other lines require either a remembered action or a remembered target.
EXPLICIT = (4, 5, 10, 11)
INHERITED = (120, 121, 124, 125, 132, 133, 214, 215, 216, 217, 218, 219)
MODES = ("all", "new_frame", "edit_frame", "changed", "replace")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=("dotnet", "godot", "unity"), default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--record", type=Path, required=True)
    args = cli.parse_args()
    scenes, corpus = contrasts()
    indices = EXPLICIT + INHERITED
    answers = [corpus[i] for i in indices]
    turns = [r[:5] for r in answers]
    if any(not r[4] or r[5] != "preview" for r in answers):
        raise ValueError("A control requires a valid previous and a new proposal")
    args.record.mkdir(parents=True)
    kit = args.developer.resolve(strict=True)
    sys.path.insert(0, str(kit))
    import trials
    with trials.verified(kit / "DevKit") as (_, follow, root):
        with follow.runner(follow.load_files(root), dialogue=True) as reader:
            batch = follow.payload(reader, scenes, turns, MODES)
            trace = reader.launch(args.host, batch, args.engine, args.editor)
    trials.save(args.record / (args.host + ".json"), trace)
    trials.validate(trace, args.host, {"worlds": scenes, "cases": turns}, MODES)
    problems = []
    scores = {m: Counter() for m in MODES}
    for ix, trip in enumerate(trace["rows"]):
        block, local = divmod(ix, len(answers))
        mode, number, case = MODES[block], indices[local], answers[local]
        if mode == "edit_frame":
            valid = trip["route"] == "stale"
        elif mode == "new_frame" and number in INHERITED:
            valid = match(trip, case[:5] + ["hold", "", ""])
        else:
            valid = match(trip, case)
        approved = mode in ("all", "replace") or (mode == "new_frame" and number in EXPLICIT)
        effect = approved and mode != "replace"
        prior = (trip["previous"], trip["reserved"], trip["priorVerb"], trip["priorTarget"])
        valid = (valid and prior == (True, True, "spread", "silk")
                 and not trip["stale"] and not trip["repeated"] and trip["reason"] != "timeout"
                 and trip["accepted"] == approved and trip["settled"] == effect
                 and trip["writes"] == int(effect)
                 and [trip["writtenVerb"], trip["writtenTarget"]] == (case[6:8] if effect else ["", ""]))
        scores[mode].update({"count": 1, "correct": int(valid), "writes": trip["writes"]})
        if not valid:
            problems.append(dict(row=number, mode=mode, case=case, observed=trip))
    audit = dict(developmentOnly=True, fixtures=FIXTURE_DIGEST, indices=indices, modes=MODES,
                 semanticDigest=non_timing_digest(trace["rows"]), scores=scores, failures=problems)
    trials.save(args.record / (args.host + "-replacements.json"), audit)
    print(args.host, scores, audit["semanticDigest"])
    if problems:
        raise SystemExit("Generation replacement or positive control failed")


if __name__ == "__main__":
    main()
