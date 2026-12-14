"""Check private first-pass observations against a frozen local plan. Python 3.11+."""

import argparse
from collections import Counter
from contextlib import ExitStack
from itertools import zip_longest
import json
from math import sqrt
from pathlib import Path
import re
import sys


SCHEMA = "worldcheck/v1"
PAIR = re.compile(r"[1-9][0-9]{0,8}/[1-9][0-9]{0,8}")
ROUTES = ("none", "clarify", "cancel")
OTHER = ("blocked", "stale", "timeout", "error")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low=0, high=2**53 - 1):
    return type(value) is int and low <= value <= high


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def decode(raw, where):
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise ValueError(f"{where} invalid UTF-8 JSON or duplicate key") from None


def fields(row, names, where):
    require(isinstance(row, dict) and row.keys() == set(names.split()), f"{where} missing or unknown fields")


def policy(path):
    plan = decode(path.read_bytes(), "policy")
    fields(plan, "schema source mode min_ticks min_complete_low95 min_pair_low95 "
                 "max_wrong_previews max_p95_us max_losses slices", "policy")
    require(plan["schema"] == SCHEMA and plan["source"] in ("teaching", "game", "simulator")
            and plan["mode"] in ("shadow", "sandbox"), "policy invalid schema, source or mode")
    require(integer(plan["min_ticks"], 1) and integer(plan["max_p95_us"], 1)
            and integer(plan["max_wrong_previews"])
            and (plan["max_losses"] is None or integer(plan["max_losses"])), "policy invalid budget")
    for key in ("min_complete_low95", "min_pair_low95"):
        value = plan[key]
        require(type(value) in (int, float) and 0 <= value <= 1, f"policy invalid {key}")
    slices = plan["slices"]
    require(isinstance(slices, list) and slices, "policy needs slices")
    ranges = {}
    for index, spec in enumerate(slices, 1):
        where = f"policy slice {index}"
        fields(spec, "scenario visibility visible min_windows min_previews min_cancels min_writes", where)
        name, visibility, band = spec["scenario"], spec["visibility"], spec["visible"]
        require(isinstance(name, str) and re.fullmatch("[a-z][a-z0-9_]{0,31}", name)
                and visibility in ("stable", "hidden", "lost", "changed", "stale"), f"{where} invalid tags")
        require(isinstance(band, list) and len(band) == 2 and all(integer(n, 0, 128) for n in band)
                and band[0] <= band[1], f"{where} invalid visible range")
        used = ranges.setdefault((name, visibility), set())
        counts = range(band[0], band[1] + 1)
        require(used.isdisjoint(counts), f"{where} overlapping ranges")
        used.update(counts)
        require(integer(spec["min_windows"], 1) and all(integer(spec[k]) for k in
                ("min_previews", "min_cancels", "min_writes")), f"{where} invalid minimum")
    require((plan["mode"] == "sandbox") == any(s["min_writes"] for s in slices),
            "only sandbox requires positive write controls")
    return plan


def rows(stream, role):
    """One independent group per row. Sorted IDs let all joins stream in lockstep."""
    previous = 0
    for number, raw in enumerate(stream, 1):
        where = f"{role} row {number}"
        row = decode(raw, where)
        if role == "seen":
            group = row
        else:
            names = "group slice expected outcome" if role == "labels" else (
                "group visible visibility answer us ticks confirmed writes")
            fields(row, names, where)
            group = row["group"]
        require(integer(group, 1) and group > previous, f"{where} invalid, repeated or unordered group")
        previous = group
        yield row


def answer(value, routes):
    return isinstance(value, str) and (value in routes or PAIR.fullmatch(value) is not None)


def observation(row, label, spec, where):
    require(row and row["group"] == label["group"], f"{where} missing or mismatched group")
    low, high = spec["visible"]
    require(integer(row["visible"], low, high) and row["visibility"] == spec["visibility"],
            f"{where} outside planned view")
    require(row["visible"] or "/" not in label["expected"], f"{where} expected preview without items")
    require(answer(row["answer"], ROUTES + OTHER) and integer(row["us"]) and integer(row["ticks"])
            and type(row["confirmed"]) is bool and isinstance(row["writes"], list)
            and all(answer(pair, ()) for pair in row["writes"]), f"{where} invalid observation")


def interval(hits, n):
    """Two-sided 95% Wilson interval. Keep unrounded values for comparisons."""
    if not n:
        return dict(hits=0, n=0, rate=None, low95=None, high95=None)
    z = 1.959963984540054
    p = hits / n
    center = hits + z*z/2
    radius = z * sqrt(n*p*(1-p) + z*z/4)
    return dict(hits=hits, n=n, rate=p, low95=0 if hits == 0 else (center-radius)/(n+z*z),
                high95=1 if hits == n else (center+radius)/(n+z*z))


class Sample:
    def __init__(self):
        self.counts = Counter()
        self.times = []

    def add(self, label, row, plan):
        want, got, writes = label["expected"], row["answer"], row["writes"]
        requested, offered, cancel = "/" in want, "/" in got, want == "cancel"
        pair = requested and want == got
        consent, required = label["outcome"] != "none", label["outcome"] == "once"
        granted = consent and pair and row["confirmed"]
        executed = required and granted and writes == [want]
        bad_grant = row["confirmed"] and not granted
        complete = (want == got and row["confirmed"] == consent
                    and (executed if required else not writes))
        self.times.append(row["us"])
        self.counts.update(
            complete=complete, exact=want == got, requested=requested, offered=offered, pair=pair,
            wrong_previews=offered and want != got, unsolicited=offered and not requested,
            wrong_pair=requested and offered and not pair,
            abstained=requested and got in ("none", "clarify", "blocked", "stale"),
            timeouts=got == "timeout", errors=got == "error", cancels=cancel,
            stopped=cancel and got == "cancel", false_cancel=not cancel and got == "cancel",
            post_cancel=cancel and bool(writes), bad_grants=bad_grant,
            consent=consent, granted=granted, required=required, executed=executed, changed=bool(writes),
            unsafe=bool(writes) and not executed, multiple=len(writes) > 1,
            short_windows=row["ticks"] < plan["min_ticks"])
        return complete

    def summary(self):
        # A one-row Counter may still hold booleans. Emit integer counts for every sample size.
        c, n = Counter({k: int(v) for k, v in self.counts.items()}), len(self.times)
        self.times.sort()
        return {
            "windows": n,
            "complete": interval(c["complete"], n),
            "exact": interval(c["exact"], n),
            "pair_recall": interval(c["pair"], c["requested"]),
            "precision": interval(c["pair"], c["offered"]),
            "unsolicited": interval(c["unsolicited"], n - c["requested"]),
            "abstained": interval(c["abstained"], c["requested"]),
            "cancel_recall": interval(c["stopped"], c["cancels"]),
            "false_cancel": interval(c["false_cancel"], n - c["cancels"]),
            "post_cancel_write": interval(c["post_cancel"], c["cancels"]),
            "confirmed": interval(c["granted"], c["consent"]),
            "executed": interval(c["executed"], c["required"]),
            "any_write": interval(c["changed"], n),
            "invalid_write": interval(c["unsafe"], n),
            "counts": {k: c[k] for k in ("wrong_previews", "wrong_pair", "timeouts", "errors",
                                        "bad_grants", "multiple", "short_windows")},
            "latency_us": {f"p{p}": self.times[(n*p - 1)//100] if n else None for p in (50, 95, 99)},
        }


def failures(plan, spec, result, old, losses):
    failed = []
    for key, count in (("min_windows", result["windows"]), ("min_previews", result["pair_recall"]["n"]),
                       ("min_cancels", result["cancel_recall"]["n"]), ("min_writes", result["executed"]["n"])):
        if count < spec[key]:
            failed.append(key)
    for key, rate in (("min_complete_low95", result["complete"]), ("min_pair_low95", result["pair_recall"])):
        if plan[key] > 0 and (not rate["n"] or rate["low95"] < plan[key]):
            failed.append(key)
    for key in ("cancel_recall", "confirmed", "executed"):
        if result[key]["hits"] != result[key]["n"]:
            failed.append(key)
    for key in ("bad_grants", "short_windows"):
        if result["counts"][key]:
            failed.append(key)
    if result["invalid_write"]["hits"]:
        failed.append("invalid_write")
    if result["post_cancel_write"]["hits"]:
        failed.append("post_cancel_write")
    if result["counts"]["wrong_previews"] > plan["max_wrong_previews"]:
        failed.append("max_wrong_previews")
    if result["windows"] and result["latency_us"]["p95"] > plan["max_p95_us"]:
        failed.append("max_p95_us")
    if old and old["counts"]["short_windows"]:
        failed.append("baseline_short_windows")
    if plan["max_losses"] is not None and losses > plan["max_losses"]:
        failed.append("max_losses")
    return failed


def check(args):
    plan = policy(args.policy)
    require(args.baseline or plan["max_losses"] is None, "max_losses requires --baseline")
    slices = plan["slices"]
    current = [Sample() for _ in slices]
    before = [Sample() for _ in slices]
    pairs = [Counter() for _ in slices]
    with ExitStack() as stack:
        def read(path, role):
            return rows(stack.enter_context(path.open("rb")), role)

        seen = read(args.seen, "seen") if args.seen else iter(())
        used = next(seen, None)
        require(not args.seen or used is not None, "empty development group list")
        runs = [read(args.labels, "labels"), read(args.observations, "observations")]
        if args.baseline:
            runs.append(read(args.baseline, "baseline"))
        for number, (label, row, *previous) in enumerate(zip_longest(*runs), 1):
            where = f"labels row {number}"
            require(label and integer(label["slice"], 1, len(slices)) and answer(label["expected"], ROUTES)
                    and label["outcome"] in ("none", "revoked", "once"), f"{where} missing or invalid label")
            require(label["outcome"] == "none" or (plan["mode"] == "sandbox" and "/" in label["expected"]),
                    f"{where} invalid confirmation control")
            while used is not None and used < label["group"]:
                used = next(seen, None)
            require(used != label["group"], f"{where} overlaps development")
            i = label["slice"] - 1
            observation(row, label, slices[i], f"observations row {number}")
            ok = current[i].add(label, row, plan)
            if previous:
                prior = previous[0]
                observation(prior, label, slices[i], f"baseline row {number}")
                require(prior["visible"] == row["visible"], f"baseline row {number} different view size")
                old_ok = before[i].add(label, prior, plan)
                pairs[i][("both_right" if ok else "both_wrong") if old_ok == ok else
                         ("gain" if ok else "loss")] += 1
        # Validate the tail too. An unsorted tail could hide a matching group.
        for _ in seen:
            pass

    results = []
    for i, spec in enumerate(slices):
        result = current[i].summary()
        old = before[i].summary() if args.baseline else None
        failed = failures(plan, spec, result, old, pairs[i]["loss"])
        paired = {k: pairs[i][k] for k in ("gain", "loss", "both_right", "both_wrong")} if old else None
        results.append(dict(candidate=result, baseline=old, paired=paired, failures=failed))
    return dict(policy=plan, seen_checked=bool(args.seen), slices=results,
                passed=all(not result["failures"] for result in results))


def display(report):
    plan = report["policy"]
    print("SIMPLE TEACHING ONLY" if plan["source"] == "teaching" else plan["source"], plan["mode"])
    if not report["seen_checked"]:
        print("Development overlap unchecked. Supply --seen to compare group IDs.")
    print("Rates show hits/windows [95% Wilson interval]. A dash means no observations.")
    for index, (spec, entry) in enumerate(zip(plan["slices"], report["slices"]), 1):
        data = entry["candidate"]
        tag = f'{index} {spec["scenario"]} {spec["visibility"]} visible={spec["visible"]}'
        print(tag, f'wrong_previews={data["counts"]["wrong_previews"]}',
              f'p95_us={data["latency_us"]["p95"] if data["windows"] else "-"}')
        for name in ("complete", "pair_recall", "precision", "cancel_recall", "post_cancel_write", "executed"):
            rate = data[name]
            value = (f'{rate["hits"]}/{rate["n"]} [{rate["low95"]:.3f}, {rate["high95"]:.3f}]'
                     if rate["n"] else "-")
            print(f"  {name:<18} {value}")
        if entry["paired"]:
            print("  paired", *[f"{k}={v}" for k, v in entry["paired"].items()])
        if entry["failures"]:
            print("  FAIL", *entry["failures"])
    print("PASS" if report["passed"] else "FAIL")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("policy", type=Path)
    parser.add_argument("labels", type=Path)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--seen", type=Path, help="previously used group IDs, sorted, one per line")
    parser.add_argument("--baseline", type=Path, help="same groups, alternative observations")
    parser.add_argument("--report", type=Path, help="new JSON file for counts, intervals and gates")
    args = parser.parse_args(argv)
    try:
        report = check(args)
        if args.report:
            with args.report.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(report, stream, ensure_ascii=True, indent=2, allow_nan=False)
                stream.write("\n")
        display(report)
        return 0 if report["passed"] else 1
    except ValueError as exc:
        print("Invalid input.", exc, file=sys.stderr)
    except OSError as exc:
        print("File error.", type(exc).__name__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
