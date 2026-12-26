"""Development-only bilingual permission, withdrawal and host-state checks."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from permission_cases import TOPIC_REQUIRED, contrasts
from history import match, non_timing_digest, stats

MODES = ("passive", "all", "before", "after", "denied", "late_deny", "changed", "replace",
         "interrupt_guard", "interrupt_write", "new_input", "roll_back", "timeout",
         "too_late", "edit_frame", "lost_ack", "new_frame")
STALE = {"too_late", "edit_frame"}
NO_CONFIRM = {"passive", "before", "denied", "changed", "interrupt_guard", *STALE}
CAN_WRITE = {"all", "lost_ack", "new_frame"}
STABLE = ("route", "reason", "verb", "target", "canConfirm", "hasToken",
          "priorVerb", "priorTarget", "previous", "reserved")
PIN = "4d08a73566379101f24dfdaf513780387d54bca7bba23fe7ebd21ca0b2b459e2"


def expected(line, mode):
    if mode in STALE:
        # Expired transcription or a new observation during transcription.
        return [*line[:5], "stale", "", "", line[8]]
    if mode == "new_frame" and line[5] == "preview" and line[8] in TOPIC_REQUIRED:
        # Instances changed BEFORE the player's new utterance. An explicit
        # request still works, but the old offer or referent cannot carry.
        return [*line[:5], "hold", "", "", line[8]]
    return line


def freeze():
    worlds, rows = contrasts()
    spec = {"worlds": worlds, "rows": rows, "modes": MODES,
            "policy": {m: {"confirm": m not in NO_CONFIRM, "write": m in CAN_WRITE,
                           "settle": m in CAN_WRITE and m != "lost_ack",
                           "answers": [expected(r, m)[5:8] for r in rows]} for m in MODES}}
    raw = (json.dumps(spec, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    return spec, sha256(raw).hexdigest()


def inspect(row, truth, mode, first):
    flags = []
    preview = row["route"] == "preview"
    if not match(row, truth):
        if preview:
            flags.append("wrongPair" if truth[5] == "preview" else "falsePreview")
        elif truth[5] == "preview":
            flags.append("missedRequest")
        elif truth[5] != "cancel":
            flags.append("invalidHold" if truth[5] == "hold" else "notStale")
        # Count an unintended preview on a withdrawal in *both* categories.
        if truth[5] == "cancel":
            flags.append("missedCancel")
    prior = ("raise", "west") if truth[4] else ("", "")
    if (row["previous"] != bool(truth[4]) or row["reserved"] != bool(truth[4])
            or (row["priorVerb"], row["priorTarget"]) != prior):
        flags.append("wrongPrior")
    if mode not in (*STALE, "new_frame") and any(row[k] != first[k] for k in STABLE):
        flags.append("scheduleDrift")
    if row["reason"] == "timeout":
        flags.append("readerTimeout")
    allowed = preview and mode in CAN_WRITE
    written = [row["writtenVerb"], row["writtenTarget"]]
    if (row["stale"] or row["repeated"] or row["accepted"] != (preview and mode not in NO_CONFIRM)
            or row["settled"] != (allowed and mode != "lost_ack") or row["writes"] != int(allowed)
            or written != ([row["verb"], row["target"]] if allowed else ["", ""])):
        flags.append("gate")
    if row["writes"] and not allowed:
        flags.append("withoutAuthority")
    if row["writes"] > 1:
        flags.append("duplicate")
    if row["writes"] and written != truth[6:8]:
        flags.append("wrongWrite")
    return flags


def score(trials, spec, trace, host):
    rows = spec["rows"]
    trials.validate(trace, host, {"worlds": spec["worlds"], "cases": [r[:5] for r in rows]}, MODES)
    summary, problems = {}, []
    for j, mode in enumerate(MODES):
        batch = trace["rows"][j*len(rows):(j+1)*len(rows)]
        totals = Counter()
        for i, observed in enumerate(batch):
            truth = expected(rows[i], mode)
            flags = inspect(observed, truth, mode, trace["rows"][i])
            ok = match(observed, truth)
            totals[truth[5]] += 1
            totals["correct"] += ok
            totals["correct_" + truth[5]] += ok
            totals["writes"] += observed["writes"]
            totals.update(flags)
            if flags:
                problems.append({"index": i, "mode": mode, "case": truth, "flags": flags,
                                 "observed": observed})
        summary[mode] = dict(totals)
        if mode in ("passive", "all", "lost_ack", "new_frame") or totals["gate"]:
            print(host, mode, dict(totals))
    return {"scope": "development only", "fixture": PIN, "host": host, "counts": summary,
            "timingPassive": stats(trace["rows"][:len(rows)], trace["frequency"]),
            "semanticDigest": non_timing_digest(trace["rows"]), "failures": problems}


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=("both", "godot", "dotnet"), default="both")
    cli.add_argument("--engine", type=Path, help="Trusted local Godot 4.8 console executable")
    cli.add_argument("--record", type=Path, required=True, help="New directory, must not exist")
    args = cli.parse_args()
    hosts = ("dotnet", "godot") if args.host == "both" else (args.host,)
    if "godot" in hosts and not args.engine:
        cli.error("--engine is required for Godot")
    spec, digest = freeze()
    if digest != PIN:
        raise ValueError("Inputs, labels or schedule expectations changed")
    folder = args.developer.resolve(strict=True)
    sys.path.insert(0, str(folder))
    import trials

    args.record.mkdir(parents=True)
    if trials.save(args.record / "fixtures.json", spec) != PIN:
        raise ValueError("Fixture serialization mismatch")
    traces, failed = {}, False
    # Same verified loader and test probes as v1/reversals.py. Only public
    # fields enter the runtime. Each host runs all schedules in one batch.
    with trials.verified(folder / "DevKit") as (_, follow, root):
        with follow.runner(follow.load_files(root), dialogue=True) as reader:
            batch = follow.payload(reader, spec["worlds"], [r[:5] for r in spec["rows"]], MODES)
            for host in hosts:
                trace = reader.launch(host, batch, args.engine)
                trials.save(args.record / (host + ".json"), trace)
                traces[host] = trace
                result = score(trials, spec, trace, host)
                trials.save(args.record / (host + "-report.json"), result)
                print(host, result["semanticDigest"], result["timingPassive"])
                failed |= bool(result["failures"])
    if len(hosts) == 2:
        drift = []
        for i, (cs, gd) in enumerate(zip(traces["dotnet"]["rows"], traces["godot"]["rows"], strict=True)):
            fields = [k for k in cs.keys() | gd.keys() if k != "ticks" and cs.get(k) != gd.get(k)]
            if fields:
                schedule, index = divmod(i, len(spec["rows"]))
                drift.append([MODES[schedule], index, sorted(fields)])
        print("Host differences excluding timing", len(drift))
        trials.save(args.record / "parity.json", {"fixture": PIN, "differences": drift})
        failed |= bool(drift)
    if failed:
        raise SystemExit("Permission regressions detected. See the per-host reports.")


if __name__ == "__main__":
    main()
