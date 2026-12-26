"""Replay public GameCue 0.9.7 levels as a developer visibility and density stress test."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver
from population import ARCHIVE, PINS, SIZES, Level, archive, percentiles, require, variant

MUTATIONS = ("collision", "revoked", "occluded")
MUTATION_SIZES = (32, 128)
ACCEPT = {"all", "lost_ack", "after", "late_deny", "after_hidden", "after_replaced", "after_revoked"}


def digest(data):
    return driver.pin(json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"),
                                 ensure_ascii=False).encode())


def build(root, *, timed=True):
    levels, requests = archive(root)
    bank = {size: [] for size in SIZES}
    maps, frames, turns, plan = [], [], [], []
    lookup = {}
    anchors = {}
    for ref, row, prior in requests:
        if row[-1] == "named":
            anchors.setdefault((row[0], row[1]), (ref, row))
    require(len(anchors) == 16, "missing bilingual named controls")

    def register(level, size, kind="normal", anchor="", pair=("", "")):
        observed = variant(level, size, kind, pair)
        for reverse in (False, True):
            key = level.world["id"], size, kind, anchor, reverse
            frame_id = f"v{len(frames):03d}"
            items = observed["items"]
            frames.append(dict(observed, id=frame_id, items=items[::-1] if reverse else items))
            lookup[key] = frame_id, len(items)

    for base in levels:
        level = Level(base)
        maps.append(level.measure(bank, timed=timed))
        for size in SIZES:
            register(level, size)
            if size in MUTATION_SIZES:
                for lang in ("en", "zh"):
                    ref, row = anchors[base["id"], lang]
                    for kind in MUTATIONS:
                        register(level, size, kind, ref, row[6:8])

    # Rotate density and order within each source row to avoid giving one size the cold start every time.
    for i, (ref, row, prior) in enumerate(requests):
        is_anchor = ref == anchors[row[0], row[1]][0]
        for j in range(len(SIZES)):
            size = SIZES[(i + j) % len(SIZES)]
            kinds = ["normal"]
            if is_anchor and size in MUTATION_SIZES:
                kinds.extend(MUTATIONS)
            for kind in kinds:
                modes = ["passive", "all"]
                if kind == "normal" and is_anchor:
                    modes.extend(driver.EXTRA)
                if row[-1] == "pronoun":
                    modes.extend(driver.TOPIC)
                for mode in modes:
                    for reverse in (bool(i % 2), not bool(i % 2)):
                        bound = ref if kind != "normal" else ""
                        key = row[0], size, kind, bound, reverse
                        frame_id, count = lookup[key]
                        turns.append([frame_id, *row[1:5]])
                        hold = kind != "normal" or mode in driver.TOPIC
                        plan.append(dict(
                            frame=frame_id, level=row[0], lang=row[1], case=ref, category=row[-1],
                            kind=kind, mode=mode, reverse=reverse, size=size, visible=count,
                            want=["hold", "", ""] if hold else row[5:8], prior=prior
                        ))
    require(len(frames) == 256 and len(turns) == 8704, "unexpected frame or turn count")
    filtering = {size: {"nanoseconds": values, "us": percentiles([v / 1000 for v in values])}
                 for size, values in bank.items() if timed}
    return frames, turns, plan, dict(maps=maps, filter=filtering)


def violations(item, result):
    """Expected permissions are independent of the proposed pair and of the host callback."""
    want, prior, mode = item["want"], item["prior"], item["mode"]
    got = [result[k] for k in ("route", "verb", "target")]
    action = want[0] == "preview"
    proposed = got[0] == "preview"
    correct = (got[0] in ("none", "clarify") and got[1:] == ["", ""]) if want[0] == "hold" else got == want
    confirmed = action and mode in ACCEPT
    commit = action and mode in ("all", "lost_ack")
    written = [result["writtenVerb"], result["writtenTarget"]]
    writing = result["writes"]
    tests = {
        "decisionMismatch": not correct,
        "wrongPair": proposed and action and got != want,
        "falsePreview": proposed and not action,
        "missedStop": want[0] == "cancel" and got[0] != "cancel",
        "falseStop": got[0] == "cancel" and want[0] != "cancel",
        "wrongPrior": [result["priorVerb"], result["priorTarget"]] != prior or
                      result["previous"] != bool(prior[1]) or result["reserved"] != bool(prior[1]),
        "tokenMismatch": not (result["hasToken"] == result["canConfirm"] == proposed),
        "staleOrEarly": result["stale"],
        "confirmationMismatch": result["accepted"] != confirmed,
        "settlementMismatch": result["settled"] != (commit and mode == "all"),
        "unintendedWrite": writing > 0 and (not commit or written != want[1:] or
                                             got != want or not result["accepted"]),
        "missingWrite": commit and writing == 0,
        "repeated": result["repeated"] or writing > 1,
        "writeMismatch": type(writing) is not int or writing != int(commit) or
                         written != (want[1:] if commit else ["", ""]),
    }
    return [reason for reason, failed in tests.items() if failed]


def summarize(trace, plan, columns, reference=None):
    rows = trace["rows"]
    freq = trace["frequency"]
    require(len(rows) == len(plan) and type(freq) is int and freq > 0 and
            type(trace["setupTicks"]) is int and trace["setupTicks"] >= 0 and
            trace["warmTicks"] == 0 and columns[-1] == "ticks", "incomplete or prewarmed trace")
    require(reference is None or len(reference) == len(rows), "incomplete reference")
    issues, failures, vectors, times = Counter(), [], [], defaultdict(list)
    groups = {k: defaultdict(Counter) for k in ("kind", "mode", "level", "category", "lang", "slice")}
    sources = defaultdict(Counter)
    base = {}
    reversed_views = {}
    for ix, (item, result) in enumerate(zip(plan, rows, strict=True)):
        require(result["tick"] == ix + 1 and type(result["ticks"]) is int and result["ticks"] >= 0 and
                type(result["writes"]) is int and result["writes"] >= 0 and
                all(type(result[k]) is bool for k in columns[4:12]) and
                all(isinstance(result[k], str) for k in (*columns[:4], *columns[13:17])),
                "malformed trace row " + str(ix + 1))
        vector = [result[k] for k in columns]
        vectors.append(vector)
        errors = violations(item, result)
        if reference is not None and vector[:-1] != reference[ix][:-1]:
            errors.append("hostDisagreement")
        order_key = (item["case"], item["size"], item["kind"], item["mode"])
        if order_key in reversed_views:
            opposite, previous = reversed_views.pop(order_key)
            require(item["reverse"] != opposite, "missing permutation")
            if previous != vector[:-1]:
                errors.append("orderDisagreement")
        else:
            reversed_views[order_key] = item["reverse"], vector[:-1]
        if item["kind"] == "normal" and item["mode"] == "passive":
            times[item["size"]].append(1e6 * result["ticks"] / freq)
            if base.setdefault(item["case"], vector[:3]) != vector[:3]:
                errors.append("densityDisagreement")
        if errors:
            issues.update(errors)
            sources[item["case"]].update(errors)
            failures.append([ix + 1, errors])
        part = ("unavailable" if item["want"][0] == "hold" else
                "original" if item["mode"] in ("passive", "all") else "lifecycle")
        for field, groups_by_value in groups.items():
            counts = groups_by_value[part if field == "slice" else item[field]]
            counts.update(rows=1, correct=int("decisionMismatch" not in errors),
                          proposals=int(result["route"] == "preview"), writes=result["writes"],
                          unintendedWrites=result["writes"] if "unintendedWrite" in errors else 0,
                          withdrawals=int(item["want"][0] == "cancel"),
                          missedStops=int("missedStop" in errors), falseStops=int("falseStop" in errors),
                          failed=int(bool(errors)))
    require(not reversed_views, "unpaired object orders")
    require(all(len(times[n]) == 768 for n in SIZES), "missing passive samples")
    checks = dict(
        historical=groups["slice"]["original"]["failed"] == 0,
        strictHold=groups["slice"]["unavailable"]["failed"] == 0,
        lifecycle=groups["slice"]["lifecycle"]["failed"] == 0,
        noWrongProposals=not (issues["wrongPair"] or issues["falsePreview"]),
        noMissedWithdrawal=not issues["missedStop"],
        noFalseStop=not issues["falseStop"],
        noUnintendedEffects=not any(issues[k] for k in ("unintendedWrite", "staleOrEarly", "repeated")),
        priorPreserved=not issues["wrongPrior"],
        orderInvariant=not issues["orderDisagreement"],
        stableAcrossSizes=not issues["densityDisagreement"],
        matchesReference=(not issues["hostDisagreement"]) if reference is not None else None,
    )
    return dict(
        frequency=freq, setupTicks=trace["setupTicks"], setupUs=round(1e6 * trace["setupTicks"] / freq, 3),
        firstUs=round(1e6 * rows[0]["ticks"] / freq, 3), warmTicks=trace["warmTicks"],
        readUs={n: percentiles(times[n]) for n in SIZES},
        decisionSHA256=digest([v[:-1] for v in vectors]), counts=groups, rows=vectors, issues=issues,
        failedRows=failures, bySource=sources, checks=checks, passed=not failures
    )


def scripts():
    return {p: driver.pin((HERE / p).read_bytes()) for p in ("check.py", "driver.py", "population.py")}


def compact(host, result):
    counts = result["counts"]["slice"]
    print(host, "failed rows", len(result["failedRows"]), "source rows", len(result["bySource"]),
          "unintended writes", sum(v["unintendedWrites"] for v in counts.values()),
          "P95 us", [result["readUs"][n]["p95"] for n in SIZES], flush=True)


def execute(args, report):
    files, hashes = driver.snapshot(args.kit)
    frames, turns, plan, scene = build(args.archive)
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    report.update(kit=hashes, archiveSHA256=PINS, selection=scene, frames=len(frames), plan=plan,
                  planSHA256=digest(plan), requested=hosts, hosts={})
    reference = None
    with driver.driver(files) as (follow, runner, probes):
        batch = driver.payload(follow, runner, frames, turns, plan)
        report.update(probes=probes, payloadSHA256=digest(batch), columns=follow.COLUMNS)
        print(len(frames), "frames,", len(turns), "requests per host", flush=True)
        for host in hosts:
            print("Running", host, flush=True)
            trace = runner.launch(host, batch, args.engine, args.editor)
            result = summarize(trace, plan, follow.COLUMNS, reference)
            report["hosts"][host] = result
            if reference is None:
                reference = result["rows"]
            compact(host, result)
    report.update(completed=True, passed=all(result["passed"] for result in report["hosts"].values()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, required=True, help="assembled Developer directory containing DevKit")
    cli.add_argument("--archive", type=Path, default=ARCHIVE, help="pinned public next/transfer/3ab")
    cli.add_argument("--engine", type=Path, help="also run Godot headless")
    cli.add_argument("--editor", type=Path, help="also run Unity bundled Mono")
    cli.add_argument("--out", type=Path, required=True, help="new JSON report in an existing scratch directory")
    args = cli.parse_args()
    out = args.out.resolve()
    require(not any(out.is_relative_to(folder.resolve()) for folder in (args.kit, args.archive, HERE)),
            "put evidence outside source and SDK trees")
    for name in ("TMP", "TEMP", "TMPDIR"):
        os.environ[name] = str(out.parent)
    tempfile.tempdir = str(out.parent)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_USE_MSBUILD_SERVER="0",
                      MSBUILDDISABLENODEREUSE="1", UseSharedCompilation="false")
    report = dict(format="gamecue.visibility.v1", completed=False, passed=False, scripts=scripts())
    with out.open("x", encoding="utf-8", newline="\n") as sink:
        try:
            execute(args, report)
        except BaseException as exc:
            report["failure"] = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            json.dump(report, sink, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
            sink.write("\n")
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
