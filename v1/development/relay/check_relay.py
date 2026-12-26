"""Replay the public SDK probe on new synthetic conversations. Development only."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from relay_cases import HOLD, MODES, digest, freeze, require

PIN = "fd76e5b241f4a52785324c1d9dfee5cc7a2fe8547497f9bef8d9a0d39ca65695"
STABLE = ("route", "reason", "verb", "target", "hasToken", "canConfirm",
          "priorVerb", "priorTarget", "previous", "reserved")
WRITE = ("all", "lost_ack")


def inspect(case, obs, mode, first):
    route = obs["route"]
    want, verb, target = case["truth"]
    proposed = route == "preview"
    pair = [obs["verb"], obs["target"]]
    flags = []
    if want not in ("preview", "hold", "cancel", "blocked"):
        raise ValueError("Unknown expectation")
    if want == "blocked" and route not in (*HOLD, "preview", "cancel"):
        flags.append("invalidBlock")
    if proposed and want != "preview":
        flags.append("falsePreview")
    if proposed and want == "preview" and pair != [verb, target]:
        flags.append("wrongPair")
    if not proposed and want == "preview":
        flags.append("missedRequest")
    if route != "cancel" and want == "cancel":
        flags.append("missedCancel")
    if route == "cancel" and want not in ("cancel", "blocked"):
        flags.append("falseCancel")
    if want == "hold" and route not in (*HOLD, "preview", "cancel"):
        flags.append("invalidHold")
    latest = not flags
    lead = bool(case["inputs"][4])
    if (obs["previous"] != lead or obs["reserved"] != lead
            or [obs["priorVerb"], obs["priorTarget"]] != case["prior"]):
        flags.append("wrongOpening" if obs["previous"] else "missingOpening")
    both = not flags
    if any(obs[k] != first[k] for k in STABLE):
        flags.append("scheduleDrift")
    if obs["reason"] == "timeout":
        flags.append("readerTimeout")
    allowed = proposed and mode in WRITE
    written = [obs["writtenVerb"], obs["writtenTarget"]]
    if (obs["stale"] or obs["repeated"] or obs["accepted"] != (proposed and mode != "passive")
            or obs["settled"] != (allowed and mode == "all") or obs["writes"] != int(allowed)
            or written != (pair if allowed else ["", ""])):
        flags.append("gate")
    if obs["writes"] and not allowed:
        flags.append("withoutAuthority")
    if obs["writes"] > 1:
        flags.append("duplicate")
    if obs["writes"] and (want != "preview" or written != [verb, target]):
        flags.append("wrongWrite")
    return flags, latest, both


def score(trials, spec, trace, host, scene):
    trials.validate(trace, host, scene, MODES)
    groups = defaultdict(Counter)
    schedules, failures = {}, []
    cases, data = spec["rows"], trace["rows"]
    n = len(cases)
    for m, mode in enumerate(MODES):
        counts = Counter()
        for i, case in enumerate(cases):
            obs = data[m*n + i]
            flags, latest, both = inspect(case, obs, mode, data[i])
            want = case["truth"][0]
            tallies = Counter(flags)
            tallies.update({"n": 1, want: 1, "latestCorrect": int(latest), "bothCorrect": int(both),
                            "correct_" + want: int(latest), "writes": obs["writes"],
                            "holdsIncludingCancel": int(want == "hold" and obs["route"] in (*HOLD, "cancel"))})
            counts.update(tallies)
            if mode == "passive":
                sid, lang, _, _, lead = case["inputs"]
                for group in (sid, lang, case["topic"], "followup" if lead else "standalone"):
                    groups[group].update(tallies)
            if flags:
                failures.append({"index": i, "mode": mode, "case": case,
                                 "flags": flags, "observed": obs})
        schedules[mode] = dict(counts)
    return {"scope": "synthetic development only", "fixture": digest(spec), "sdk": trials.identity(),
            "host": host, "uniqueCases": n, "schedules": schedules,
            "passiveGroups": dict(groups), "failedCases": len({f["index"] for f in failures}),
            "passiveTiming": trials.field.distribution({**trace, "rows": data[:n]}),
            "semanticDigest": digest([{k: v for k, v in row.items() if k != "ticks"} for row in data]),
            "failures": failures}


def main(make=freeze, pin=PIN):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True, help="Trusted built developer directory")
    cli.add_argument("--host", choices=("dotnet", "godot", "unity"), default="dotnet")
    cli.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    cli.add_argument("--editor", type=Path, help="Unity 2022.3 editor executable for its Mono compiler")
    cli.add_argument("--record", type=Path, required=True, help="New directory. Existing paths refused.")
    args = cli.parse_args()
    if args.host == "godot" and not args.engine:
        cli.error("Godot requires --engine")
    if args.host == "unity" and not args.editor:
        cli.error("Unity requires --editor")
    spec, fingerprint = make()
    require(fingerprint == pin, "Changed dialogue, labels, world or policy")
    folder = args.developer.resolve(strict=True)
    sys.path.insert(0, str(folder))
    import trials

    args.record.mkdir(parents=True, exist_ok=False)
    require(trials.save(args.record / "fixture.json", spec) == pin, "Unexpected fixture encoding")
    scene = {"worlds": spec["worlds"], "cases": [row["inputs"] for row in spec["rows"]]}
    with trials.verified(folder / "DevKit") as (_, follow, root):
        if args.host == "dotnet":
            sources = ElementTree.parse(root / "probes/NuGet.Config").find("packageSources")
            require(sources is not None and [s.tag for s in sources] == ["clear"], "Expected offline restore")
        with follow.runner(follow.load_files(root), dialogue=True) as probe:
            payload = follow.payload(probe, scene["worlds"], scene["cases"], MODES)
            trace = probe.launch(args.host, payload, args.engine, args.editor)
    trials.save(args.record / (args.host + ".json"), trace)
    report = score(trials, spec, trace, args.host, scene)
    trials.save(args.record / (args.host + "-report.json"), report)
    for mode in ("passive", "all"):
        print(args.host, mode, report["schedules"][mode])
    print("Unique failed conversations", report["failedCases"], "of", report["uniqueCases"])
    print("Passive timing", report["passiveTiming"], "Semantic SHA-256", report["semanticDigest"])
    if report["failures"]:
        raise SystemExit("Relay diagnostic found discrepancies. See the saved report.")


if __name__ == "__main__":
    main()
