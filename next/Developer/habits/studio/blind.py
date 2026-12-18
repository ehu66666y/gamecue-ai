"""Prospective studio study. Only capture can launch the pinned offline story worker."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import queue
from statistics import median
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare as prep
from prepare import HERE, LOCAL, REMOTE, require, worker
from train import digest, encode, save, teach, totals

PREDICTIONS = HERE / "predictions.json"
SCORES = HERE / "scores.json"
ERRORS = ("io", "invalid", "timeout")
ORDERS = ("forward", "reversed")


def header(freeze, ids, system, traces, rehearsal=False):
    return dict(format="studio-rehearsal" if rehearsal else "studio-blind-1",
                freeze=freeze, commitments=ids, system=system, hosts=traces,
                worker=worker.PIN, manifest=worker.WORKER_MANIFEST, model=worker.MODEL)


def compact(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode("ascii")


def record(path, cues, meta, launch):
    """Reserve the only output before any call. A truncated file is evidence of an interrupted run."""
    heads = prep.models()
    local = []
    for i, arm, order, head, cue in prep.local_cases(cues, heads):
        now = time.perf_counter_ns()
        scores = teach.scores(head, cue)
        elapsed = time.perf_counter_ns() - now
        local.append([i, arm, order, scores, elapsed])
    scores, wires = prep.replay(cues)
    require([row[3] for row in local] == list(scores.values()) and
            meta["hosts"] == prep.attest(scores, wires, meta["system"]), "Preflight drift")
    job = 0
    with path.open("xb") as fp:
        fp.write(b'{"meta":' + compact(meta) + b',\n"local":' + compact(local) + b',\n"slots":[\n')
        fp.flush()
        with ExitStack() as stack:
            ask = None
            for slot, ((i, arm, order), wire) in enumerate(wires.items()):
                serial = elapsed = reply = None
                if wire is not None:
                    if ask is None:
                        ask = stack.enter_context(launch())
                    job += 1
                    serial = job
                    now = time.perf_counter_ns()
                    try:
                        reply = ask(serial, meta["system"], wire)
                    except (ValueError, OSError, queue.Empty) as error:
                        elapsed = time.perf_counter_ns() - now
                        reply = ("timeout" if isinstance(error, queue.Empty) else
                                 "io" if isinstance(error, OSError) else "invalid")
                        ask = None
                    else:
                        elapsed = time.perf_counter_ns() - now
                row = [i, arm, order, serial, wire, reply, elapsed]
                fp.write((b",\n" if slot else b"") + compact(row))
                fp.flush()
                if reply in ERRORS:
                    stack.close()  # Never replay that request. The next one gets a fresh worker.
                if (slot+1) % 60 == 0:
                    print(slot+1, "slots,", job, "worker attempts", flush=True)
        fp.write(b"\n]}\n")
    print("Prediction SHA-256", digest(path.read_bytes()))


def duration(ns):
    require(type(ns) is int and 0 < ns < 10**15, "Invalid nanosecond duration")
    return ns


def decode(cues, prediction, freeze, ids, rehearsal=False):
    require(set(prediction) == {"meta", "local", "slots"}, "Capture shape")
    scores, wires = prep.replay(cues)
    system = prediction["meta"]["system"]
    expected = header(freeze, ids, system, prep.attest(scores, wires, system), rehearsal)
    require(prediction["meta"] == expected, "Changed inputs, model, hosts or freeze")
    choices, times = {}, {}
    for row, (case, score) in zip(prediction["local"], scores.items(), strict=True):
        require(type(row) is list and len(row) == 5 and compact(row[:4]) == compact([*case, score]),
                "Local score or order changed")
        choices[case] = next(iter(score), "still")
        times[case] = duration(row[4])
    job = 0
    for row, (case, wire) in zip(prediction["slots"], wires.items(), strict=True):
        require(type(row) is list and len(row) == 7 and compact(row[:3]) == compact(case) and
                row[4] == wire, "Order, prompt or skip mismatch")
        serial, _, reply, ns = row[3:]
        if wire is None:
            require(serial is None and reply is None and ns is None, "Skipped call has a response or time")
            choices[case] = "still"
            times[case] = None
            continue
        job += 1
        require(type(serial) is int and serial == job, "Missing or repeated worker attempt")
        times[case] = duration(ns)
        outcomes = ["still", *json.loads(wire)["choices"]]
        possible = {f'{{"choice":{i}}}': name for i, name in enumerate(outcomes)}
        require(reply in ERRORS or reply in possible, "Invalid response")
        choices[case] = possible.get(reply, "unavailable")
    return choices, times


def latency(values, unit, scale):
    if not values:
        return None
    values = sorted(values)
    return dict(n=len(values), unit=unit, median=round(median(values)/scale, 3),
                p95=round(values[(95 * len(values) - 1) // 100]/scale, 3))


def by_order(cues, targets, values):
    pairs = []
    for i in range(0, len(cues), 12):
        for j in (i, i+2):
            pairs.append(dict(ids=[c["id"] for c in cues[j:j+2]], expected=targets[j:j+2],
                              observed=values[j:j+2]))
    return dict(**totals(values, targets),
                correctActive=sum(y != "still" and y == v for y, v in zip(targets, values)),
                correctStill=sum(y == "still" and y == v for y, v in zip(targets, values)),
                pairMatches=sum(p["expected"] == p["observed"] for p in pairs),
                pairs=pairs)


def summarize(cues, keys, choices, times):
    targets = [r["intent"] for r in keys]
    result = dict(beats=len(cues), intents=dict(Counter(targets)), orders=list(ORDERS),
                  workerAttempts=sum(t is not None for (_, arm, _), t in times.items() if arm in REMOTE),
                  workerSkips=sum(t is None for t in times.values()), arms={})
    for arm in (*LOCAL, *REMOTE):
        orders = [[choices[i, arm, order] for i in range(len(cues))] for order in (0, 1)]
        pairs = list(zip(*orders))
        changed = [c["id"] for c, pair in zip(cues, pairs)
                   if "unavailable" not in pair and pair[0] != pair[1]]
        missing = [c["id"] for c, pair in zip(cues, pairs) if "unavailable" in pair]
        values = {case: ns for case, ns in times.items() if case[1] == arm and ns is not None}
        result["arms"][arm] = report = dict(changed=changed, incomparable=missing)
        if arm in LOCAL:
            report.update(workerAttempts=0, localScoreTime=latency(values.values(), "us", 1000))
        else:
            success = [ns for case, ns in values.items() if choices[case] != "unavailable"]
            report.update(workerAttempts=len(values), skips=2*len(cues)-len(values),
                          failures=len(values)-len(success),
                          workerAttemptTime=latency(values.values(), "ms", 10**6),
                          workerReplyTime=latency(success, "ms", 10**6))
        for j, values in enumerate(orders):
            summary = report[ORDERS[j]] = by_order(cues, targets, values)
            if arm in REMOTE:
                summary["skips"] = sum(times[i, arm, j] is None for i in range(len(cues)))
                summary["workerAttempts"] = len(cues)-summary["skips"]
            if arm == "veto":
                denied = [i for i, v in enumerate(values) if v == "still" and times[i, arm, j] is not None]
                summary["vetoed"] = dict(
                    preventedUnwanted=sum(targets[i] == "still" for i in denied),
                    lostCorrect=sum(choices[i, "studio", j] == targets[i] for i in denied),
                    wrongAlternativeToMiss=sum(targets[i] not in ("still", choices[i, "studio", j])
                                                for i in denied))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "capture", "score", "verify"))
    for flag in ("dotnet", "engine", "editor", "worker", "kit", "scratch"):
        parser.add_argument("--" + flag, type=Path)
    args = parser.parse_args()
    freeze = prep.check_freeze()
    reveal = args.mode in ("score", "verify")
    cues, ids, keys = prep.study(HERE, reveal)
    if args.mode == "validate":
        print("Validated 60 unseen beats and commitments before prediction")
    elif args.mode == "capture":
        require(all(v is not None for k, v in vars(args).items() if k != "mode"),
                "Supply --kit --dotnet --editor --engine --worker --scratch")
        require(not PREDICTIONS.exists() and not SCORES.exists(), "Previous evidence exists")
        system, traces = prep.hosts(args, cues)
        require(prep.study(HERE) == (cues, ids, None) and prep.check_freeze() == freeze,
                "Inputs changed during host checks")
        meta = header(freeze, ids, system, traces)
        record(PREDICTIONS, cues, meta, lambda: worker.launch(args.worker.resolve(strict=True)))
        require(prep.study(HERE) == (cues, ids, None), "Answer material changed during capture")
        decode(cues, teach.rows(PREDICTIONS), freeze, ids)
    else:
        choices, times = decode(cues, teach.rows(PREDICTIONS), freeze, ids)
        report = dict(predictionsSha256=digest(PREDICTIONS.read_bytes()), **summarize(cues, keys, choices, times))
        if args.mode == "score":
            save(SCORES, encode(report))
        require(SCORES.read_bytes() == encode(report), "Offline reconstruction differs")
        print("Worker attempts", report["workerAttempts"], "skips", report["workerSkips"])
        for name, arm in report["arms"].items():
            print(name, [(order, arm[order]["match"], "of 60") for order in ORDERS],
                  "order changes", len(arm["changed"]), "incomparable", len(arm["incomparable"]))


if __name__ == "__main__":
    main()
