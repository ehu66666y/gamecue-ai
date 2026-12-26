"""Replay pinned assignment pairs on a trusted built developer kit. Development only."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assignment_cases import MODES, PIN, freeze, require
from check_relay import score as relay_score


def paired_results(rows, failures):
    """A silent or trigger-happy reader cannot pass either half alone."""
    failed = {f["index"] for f in failures if f["mode"] == "passive"}
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row["pair"]].append(i)
    totals = defaultdict(lambda: dict(pairs=0, passed=0, requestFailed=0, foilFailed=0))
    misses = []
    for name, indices in groups.items():
        request, foil = indices
        case = rows[request]
        require([case["side"], rows[foil]["side"]] == ["request", "foil"], name)
        ok = request not in failed and foil not in failed
        if not ok:
            misses.append(name)
        for label in ["overall", case["topic"], *case["inputs"][:2]]:
            tally = totals[label]
            tally["pairs"] += 1
            tally["passed"] += int(ok)
            tally["requestFailed"] += int(request in failed)
            tally["foilFailed"] += int(foil in failed)
    return {"groups": dict(totals), "failedPairs": misses}


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=("dotnet", "godot", "unity"), default="dotnet")
    cli.add_argument("--engine", type=Path, help="Trusted local Godot 4.8 console executable")
    cli.add_argument("--editor", type=Path, help="Unity 2022.3 editor for the Mono compiler")
    cli.add_argument("--record", type=Path, required=True, help="New directory for this run")
    args = cli.parse_args()
    if args.host == "godot" and not args.engine:
        cli.error("Godot requires --engine")
    if args.host == "unity" and not args.editor:
        cli.error("Unity requires --editor")
    spec, fingerprint = freeze()
    require(fingerprint == PIN, "Changed assignment fixture: " + fingerprint)
    scene = {"worlds": spec["worlds"], "cases": [r["inputs"] for r in spec["rows"]]}
    folder = args.developer.resolve(strict=True)
    sys.path.insert(0, str(folder))
    import trials

    args.record.mkdir(parents=True, exist_ok=False)
    require(trials.save(args.record / "fixture.json", spec) == PIN, "Unexpected fixture encoding")
    with trials.verified(folder / "DevKit") as (_, follow, root):
        if args.host == "dotnet":
            sources = ElementTree.parse(root / "probes/NuGet.Config").find("packageSources")
            require(sources is not None and [s.tag for s in sources] == ["clear"], "Expected offline restore")
        with follow.runner(follow.load_files(root), dialogue=True) as probe:
            payload = follow.payload(probe, scene["worlds"], scene["cases"], MODES)
            trace = probe.launch(args.host, payload, args.engine, args.editor)
    trials.save(args.record / (args.host + ".json"), trace)
    report = relay_score(trials, spec, trace, args.host, scene)
    # Relay's scorer writes its own dataset ID. Save only the checked assignment ID.
    report["fixture"] = fingerprint
    report["passivePairs"] = paired_results(spec["rows"], report["failures"])
    trials.save(args.record / (args.host + "-report.json"), report)
    print(args.host, "passive pairs", report["passivePairs"]["groups"]["overall"])
    for mode in ("passive", "all"):
        print(args.host, mode, report["schedules"][mode])
    print("Semantic SHA-256", report["semanticDigest"])
    if report["failures"]:
        raise SystemExit("Assignment diagnostic found discrepancies. See the saved report.")


if __name__ == "__main__":
    main()
