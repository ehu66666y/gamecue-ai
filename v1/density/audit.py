"""Rebuild a public visibility test and regrade the saved raw rows without launching engines."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import driver
from population import ARCHIVE, PINS, REPEATS, SIZES, percentiles, require


def same(actual, expected, label):
    # Normalize integer JSON keys before comparing. Do not let Python equate False and 0.
    canonical = json.loads(json.dumps(expected, allow_nan=False))
    require(check.digest(actual) == check.digest(canonical), label + " mismatch")


def selection(document, maps):
    same(document["maps"], maps, "selection")
    samples = document["filter"]
    require(set(samples) == {str(n) for n in SIZES}, "missing filter density")
    for n, group in samples.items():
        values = group["nanoseconds"]
        require(len(values) == len(maps) * REPEATS and
                all(type(v) is int and v >= 0 for v in values), "filter samples")
        same(group["us"], percentiles([v / 1000 for v in values]), "filter percentiles " + n)


def regrade(host, saved, plan, columns, reference):
    vectors = saved["rows"]
    raw = [dict(zip(columns, values, strict=True), tick=ix) for ix, values in enumerate(vectors, 1)]
    for name in ("frequency", "setupTicks", "warmTicks"):
        require(type(saved[name]) is int and saved[name] >= 0, "invalid timing metadata")
    require(saved["warmTicks"] == 0, "unexpected warm-up")
    trace = dict(rows=raw, frequency=saved["frequency"], setupTicks=saved["setupTicks"],
                 warmTicks=saved["warmTicks"])
    result = check.summarize(trace, plan, columns, reference)
    same(saved, result, host + " regrade")
    check.compact(host, result)
    return result


def audit(report_path, kit, fixtures):
    frames, turns, plan, conditions = fixtures
    document = json.loads(report_path.read_bytes())
    require(document["format"] == "gamecue.visibility.v1" and document["completed"] is True,
            "incomplete run")
    same(document["scripts"], check.scripts(), "assessment code")
    same(document["archiveSHA256"], PINS, "archive")
    require(document["frames"] == len(frames), "frame count")
    same(document["plan"], plan, "row order or expectation")
    same(document["planSHA256"], check.digest(plan), "plan digest")
    selection(document["selection"], conditions["maps"])
    files, hashes = driver.snapshot(kit)
    same(document["kit"], hashes, "kit")
    with driver.driver(files) as (follow, runner, probes):
        same(document["probes"], probes, "probe")
        same(document["columns"], follow.COLUMNS, "row schema")
        payload = driver.payload(follow, runner, frames, turns, plan)
        same(document["payloadSHA256"], check.digest(payload), "stripped input digest")
    hosts = document["requested"]
    require(hosts in (["dotnet"], ["dotnet", "unity"], ["dotnet", "godot"],
                      ["dotnet", "godot", "unity"]) and list(document["hosts"]) == hosts, "host order")
    print("Auditing", report_path.name)
    passed, reference = True, None
    for name in hosts:
        result = regrade(name, document["hosts"][name], plan, follow.COLUMNS, reference)
        if reference is None:
            reference = result["rows"]
        passed &= result["passed"]
    same(document["passed"], passed, "overall result")
    print("Evidence consistent. Strict QA", "PASS" if passed else "FAIL")
    return document


def compare(first, second):
    for key in ("planSHA256", "payloadSHA256", "probes", "columns", "requested"):
        same(first[key], second[key], key)
    same_build = first["kit"] == second["kit"]
    changed = {}
    for name in first["requested"]:
        left, right = first["hosts"][name]["rows"], second["hosts"][name]["rows"]
        diffs = [ix for ix, (a, b) in enumerate(zip(left, right, strict=True), 1) if a[:-1] != b[:-1]]
        changed[name] = diffs
        print(name, "non-timing differences", len(diffs), "first row numbers", diffs[:10])
    require(not same_build or not any(changed.values()), "identical kit returned different decisions")
    return changed


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, required=True, help="original Developer directory")
    cli.add_argument("--report", type=Path, required=True)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--against", type=Path, help="also verify and compare another complete report")
    cli.add_argument("--other-kit", type=Path, help="Developer tree for the other report if different")
    args = cli.parse_args()
    require(args.against or not args.other_kit, "provide --against to use another kit")
    # All transient files belong beside the evidence. No launcher is invoked.
    tempfile.tempdir = str(args.report.resolve(strict=True).parent)
    fixtures = check.build(args.archive, timed=False)
    current = audit(args.report, args.kit, fixtures)
    if args.against:
        other = audit(args.against, args.other_kit or args.kit, fixtures)
        compare(current, other)


if __name__ == "__main__":
    main()
