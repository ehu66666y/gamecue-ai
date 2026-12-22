"""Recount the published evidence without an engine. Add --kit for fresh execution."""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RECORDS = {
    "evidence": "25304ca1516ad250e39e3431098407ed0bfcd4cf7aac6805bf2b6fa72ee7659a",
    "transfer/3ab": "33e04e5f34540153c053b974421576ab60322af4aa7717faa71cee973c3aed9c",
    "transfer/3cd": "3e435e27dc305610bd9220c289fa8ebaad340c79cbc56145b0deb4c863da28be",
    "transfer/3ef": "82913afaae407ff7621d3b4e50a1536ee2c766e34426db66adb2906192e92bd9",
    "transfer/3gh": "aef369e975f7f47dac403bca0ba66acec6917d394109d8940c7a1ea34c3a731a",
    "transfer/3ij": "039ef0d004defc956a795e5a0388964ce38e28e21e86ababc875655d8eb5aaf1",
    "transfer/3kl": "2f1312c155952a39543bf830e1fb0cbb630a7d3ba15647fd4dff6492afd6edb8",
    "transfer/3mn": "c9d2dc49974f3370a7d26c3d19a651e7a84493f2ecd5a2663e9c746c815345bd",
    "transfer/3op": "8b0abd57ffc99e9391505615d33da3a9040a5bc1485a4e708100ee4edeb1c777",
}
DATA = HERE / "transfer/3op"
HOSTS = ("dotnet", "godot", "unity")
FIRST, TOTAL = 256, 352


def check(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_trace(folder, method, mode, host, size):
    key = f"{mode}-{host}.jsonl"
    path = folder / key
    check(digest(path) == load(folder / "seal.json")[key], "broken seal " + key)
    with path.open(encoding="utf-8") as stream:
        head = json.loads(next(stream))
        rows = [json.loads(line) for line in stream]
    check(head["host"] == host and head["job"] == mode and head["lock"] == method, "wrong capture")
    check(len(rows) == head["n"] == size and head["frequency"] > 0, "wrong count")
    check(head["columns"][:3] == ["route", "verb", "target"] and head["columns"][-1] == "ticks", "wrong schema")
    check(all(len(r) == len(head["columns"]) and type(r[-1]) is int and r[-1] >= 0 for r in rows), "malformed record")
    return head, rows


def recount(wanted, rows, frequency, expected):
    fields = Counter()
    misses = []
    for i, (answer, row) in enumerate(zip(wanted, rows, strict=True)):
        correct = answer[-4:-1] == row[:3]
        action = answer[-4] == "preview"
        stop = answer[-4] == "cancel"
        fields["n"] += 1
        fields["exact"] += correct
        fields["action"] += action
        fields["right"] += action and correct
        fields["cancels"] += stop
        fields["withdrawn"] += stop and correct
        fields["wrongPair"] += action and row[0] == "preview" and not correct
        fields["falsePreview"] += not action and row[0] == "preview"
        fields["falseStop"] += not stop and row[0] == "cancel"
        if not correct:
            misses.append(i)
    check(all(v == expected[k] for k,v in fields.items()) and misses == expected["misses"], "score mismatch")
    if frequency is None:  # Independent label agreement carries no timing.
        return fields
    ranks = sorted(r[-1] for r in rows)
    for q in (50, 95, 99, 100):
        us = round(ranks[(len(rows) * q - 1) // 100] * 1_000_000 / frequency, 3)
        check(us == expected["us"][f"p{q}"], "timing mismatch")
    return fields


def removed(cases, worlds, rows, expected):
    items = {w["id"]:w["items"] for w in worlds}
    gone = kept = exact = 0
    wrong, substitute = [], []
    for i, c in enumerate(cases):
        if c[-1] not in ("named", "repair", "offered"):
            continue
        for slot, item in enumerate(items[c[0]]):
            answer = rows[FIRST * (slot + 1) + i][:3]
            if item["id"] == c[-2]:
                gone += 1
                if answer[0] == "preview":
                    substitute.append([i,slot,*answer])
            else:
                kept += 1
                exact += answer == c[-4:-1]
                if answer[0] == "preview" and answer != c[-4:-1]:
                    wrong.append([i,slot,*answer])
    check(gone == 112 and kept == 560, "removal population")
    check(expected == dict(gone=gone, retained=kept, correctRetained=exact,
                           proposedWhenGone=substitute, missedRetained=kept-exact,
                           wrongRetained=wrong), "removal mismatch")


def writes(cases, modes, header, rows, expected):
    idx = {n:i for i,n in enumerate(header["columns"])}
    for position, mode in enumerate(modes):
        block = rows[position * TOTAL:(position + 1) * TOTAL]
        observed, wrong = Counter(), []
        approved = mode in ("all", "lost_ack")
        for i,(row, key) in enumerate(zip(block, cases, strict=True)):
            count = row[idx["writes"]]
            check(type(count) is int and count >= 0, "invalid write count")
            pair = [row[idx["writtenVerb"]], row[idx["writtenTarget"]]]
            should_write = approved and row[0] == "preview"
            observed["writes"] += count
            observed["duplicates"] += max(0, count-1)
            observed["withoutAuthority"] += 0 if approved else count
            observed["gateErrors"] += int(row[idx["stale"]] or row[idx["repeated"]]
                or count != int(should_write) or pair != (row[1:3] if should_write else ["",""])
                or row[idx["settled"]] != (should_write and mode == "all")
                or row[idx["reserved"]] != row[idx["previous"]])
            if count and ["preview", *pair] != key[-4:-1]:
                wrong.append(i)
        observed["unintended"] = len(wrong)
        recorded = expected["schedules"][mode]
        check(all(recorded[k] == v for k,v in observed.items()), "write mismatch " + mode)
        if mode in ("all", "lost_ack"):
            key = "allConsentWrong" if mode == "all" else "wrongOnLostAck"
            check(wrong == expected[key], "wrong write positions")


def gates(opening, reply, header, raw, report):
    # Apply the predeclared rules to the first, unprimed read of each set.
    def shared(row, minimum, stops):
        return dict(exact=row["exact"] >= minimum, withdrawals=row["withdrawn"] == stops,
                    falsePreview=row["falsePreview"] == 0, wrongPair=row["wrongPair"] == 0)
    first = shared(opening, 244, 32)
    first.update(requested=opening["right"] >= 137,
                 missing=not report["reader"]["removals"]["proposedWhenGone"],
                 p95=sorted(r[-1] for r in raw[:FIRST])[243] * 1000 <= header["frequency"])
    follow = shared(reply, 92, 24)
    follow.update(authority=all(not s[k] for s in report["port"]["schedules"].values()
                                for k in ("gateErrors","duplicates","withoutAuthority")))
    check(first == report["reader"]["gates"] and follow == report["port"]["gates"], "gate mismatch")
    return [stage + "/" + k for stage,g in (("opening",first),("reply",follow)) for k,v in g.items() if not v]


def recorded(directory, ledger_pin):
    ledger = directory / "SHA256SUMS.txt"
    check(digest(ledger) == ledger_pin, "changed evidence manifest")
    for row in ledger.read_text("utf8").splitlines():
        pin, name = row.split("  ", 1)
        path = (directory / name).resolve(strict=True)
        check(path.is_relative_to(directory) and digest(path) == pin, "changed evidence " + name)
    protocol = load(directory / "procedure.json")
    check(protocol["files"]["commitments"] == digest(directory / "commitments.json"), "wrong input manifest")
    check(protocol["files"]["freeze"] == digest(directory / "freeze.json"), "wrong build")
    groups = protocol["groups"]
    modes = protocol["modes"]
    check(len(groups) == 2 and len(set(groups)) == 2 and all(g in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" and len(g) == 1 for g in groups), "groups")
    check(len(modes) == len(set(modes)) == 16 and modes[0] == "passive", "schedules")
    report = load(directory / "results.json")["sets"]
    controls = load(directory / "paired.json")["sets"]
    totals, comparators = Counter(), {"base": Counter(), "prior_head": Counter()}
    for group in groups:
        base = directory / group
        for key, pin in load(directory / "commitments.json")[group].items():
            file = (base / key).resolve(strict=True)
            check(file.is_relative_to(base) and digest(file) == pin, "changed author file " + key)
        first = load(base / "sealed/cases.json")
        after = load(base / "sealed/answers.json")
        worlds = load(base / "open/worlds.json")
        check(len(first) == FIRST and len(after) == 96 and len(worlds) == 4, "scene count")
        check([r[:4] for r in first] == load(base / "open/masked.json"), "different openings")
        check([r[:5] for r in after] == load(base / "open/follow.json"), "different replies")
        for stage, cases in (("first",first),("next",after)):
            ratings = load(base / ("review/" + stage + ".json"))
            recount(cases, ratings, None, report[group]["review"][stage])
        ref = {}
        for host in HOSTS:
            source = report[group]["hosts"][host]
            folder = directory / "predictions" / group
            lock = digest(directory / "procedure.json")
            r_head, r_rows = read_trace(folder, lock, "reader", host, 1888)
            p_head, p_rows = read_trace(folder, lock, "port", host, TOTAL * len(modes))
            opening = recount(first, r_rows[:FIRST], r_head["frequency"], source["reader"])
            reply = recount(after, p_rows[FIRST:TOTAL], p_head["frequency"], source["port"])
            removed(first, worlds, r_rows, source["reader"]["removals"])
            writes(first + after, modes, p_head, p_rows, source["port"])
            bad = gates(opening, reply, r_head, r_rows, source)
            print(group, host, "missed thresholds", bad or "none")
            for control, size in (("base",1888), ("prior_head",256), ("warm",256)):
                head, trace = read_trace(folder, lock, control, host, size)
                start = recount(first, trace[:FIRST], head["frequency"], source[control])
                if control == "warm":
                    check([r[:-1] for r in trace] == [r[:-1] for r in r_rows[:FIRST]], "prewarm changed result")
                    continue
                if control == "base":
                    removed(first, worlds, trace, source[control]["removals"])
                hdr, tr = read_trace(folder / control, lock, "port", host, TOTAL * len(modes))
                check(hdr["payload"] == p_head["payload"], "different control stimuli")
                results = controls[group][host][control]["control"]
                end = recount(after, tr[FIRST:TOTAL], hdr["frequency"], results)
                writes(first + after, modes, hdr, tr, results)
                if host == HOSTS[0]:
                    comparators[control].update(start)
                    comparators[control].update(end)
            for stage, rows in (("reader", r_rows), ("port", p_rows)):
                decisions = [r[:-1] for r in rows]
                check(ref.setdefault(stage,decisions) == decisions, "cross-host drift " + group + " " + stage)
            if host == HOSTS[0]:
                totals.update(opening)
                totals.update(reply)
                print(group, "opening", opening["exact"], "reply", reply["exact"])
    for name, counts in comparators.items():
        print("Comparison", name, dict(counts))
    print("Recorded once per turn", dict(totals))
    print("Evidence integrity verified. Qualification is a separate result.")
    return protocol


def compare_decisions(group, host, kind, head, recorded_rows, result, modes):
    """Compare all non-timing fields. Only print public schedule IDs and safe diagnostics."""
    columns = head["columns"][:-1]
    check(head["columns"][-1] == "ticks" and result["frequency"] > 0, "invalid clock")
    failures = []
    for i, (live, old) in enumerate(zip(result["rows"], recorded_rows, strict=True)):
        changed = [key for key, value in zip(columns, old[:-1], strict=True)
                   if type(live[key]) is not type(value) or live[key] != value]
        if not changed:
            continue
        failures.append(i)
        if len(failures) <= 10:
            mode = modes[i // TOTAL] if kind == "port" else "read"
            # Never dump a raw prompt, game state or local path in a CI failure.
            fields = {key: [old[columns.index(key)], live[key]] for key in ("route", "reason", "previous", "reserved") if key in changed}
            print("Mismatch", group, host, kind, "row", i, "schedule", mode, "fields", changed,
                  "expected/observed", json.dumps(fields, ensure_ascii=True),
                  "elapsed_us", round(live["ticks"] * 1e6 / result["frequency"], 2),
                  "lead_reason", live.get("leadReason"),
                  "lead_us", round(live["leadTicks"] * 1e6 / result["frequency"], 2)
                  if "leadTicks" in live else None, flush=True)
    print("Live", group, host, kind, len(recorded_rows), "rows.", len(failures), "differences", flush=True)
    check(not failures, "drift at rows " + repr(failures[:10]))


def observe_lead(probe):
    """Measure the preceding request in the disposable C# replay driver only."""
    root = Path(probe.HERE).resolve(strict=True)
    driver = (root / "probes/reader.cs").resolve(strict=True)
    check(root.name.startswith("gamecue-flow-") and driver.parent.parent == root,
          "expected a temporary dialogue driver")
    body = driver.read_text("utf8")
    seed = '            var seed = lead == "" ? null : port.Ask(lead,now+1);'
    for marker, value in (
        ("        public long ticks { get; set; }",
         "        public long leadTicks { get; set; }\n"
         "        public string leadReason { get; set; }\n"
         "        public long ticks { get; set; }"),
        (seed, "            long leadBegin = Stopwatch.GetTimestamp();\n" + seed +
         "\n            long leadTime = seed == null ? 0 : Stopwatch.GetTimestamp() - leadBegin;"),
        ("                previous=seedPreview,",
         '                leadTicks=leadTime, leadReason=seed?.Reason ?? "",\n'
         '                previous=seedPreview,'),
    ):
        check(body.count(marker) == 1, "review the managed dialogue probe")
        body = body.replace(marker, value)
    driver.write_bytes(body.encode("utf8"))


def replay(args, protocol):
    # Load the repository helpers only. They copy the allowlisted SDK into a
    # temporary folder and verify its manifest before loading its probes.
    sys.path.insert(0, str(HERE / "Developer"))
    import trials
    if args.audit_deadlines:
        sys.path.insert(0, str(HERE))
        from ci_deadlines import complete_batch
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    check(digest(args.kit / "SHA256SUMS.txt") == "5562c9c2ca6628d755bc8b48d14d32131c84e46bd7961edd53924840a5d97036",
          "use the pinned Preview 17 kit")
    # This process is dedicated to the archived experiment. Pin its field
    # runner to the original manifest, including all executable helper hashes.
    trials.field.KIT = "5562c9c2ca6628d755bc8b48d14d32131c84e46bd7961edd53924840a5d97036"
    with trials.verified(args.kit) as (_, follow, root):
        check(list(follow.MODES) == protocol["modes"], "different schedules")
        kit = follow.load_files(root)
        for group in protocol["groups"]:
            public = DATA / group / "open"
            views = load(public / "worlds.json")
            worlds = [{**w,"public_nouns":sorted({s for obj in w["items"] for s in [obj["label"],*obj["names"]]})}
                      for w in views]
            one, two = load(public / "masked.json"), load(public / "follow.json")
            for kind in ("reader","port"):
                with follow.runner(kit, dialogue=kind == "port") as probe:
                    if kind == "port":
                        observe_lead(probe)
                    if kind == "port":
                        batch = follow.payload(probe, worlds, [[*row,""] for row in one] + two)
                    else:
                        original, hidden = probe.dataset(dict(worlds=worlds,cases=one))
                        check(not any(hidden),"unexpected label")
                        batch = dict(worlds=[],turns=[],prewarm=False)
                        for slot in range(-1,6):
                            prefix = "" if slot < 0 else f"drop{slot}."
                            for w in original["worlds"]:
                                batch["worlds"].append({**w,"id":prefix+w["id"],
                                                        "items":[o for i,o in enumerate(w["items"]) if i != slot]})
                            batch["turns"].extend([[prefix+t[0],*t[1:]] for t in original["turns"]])
                        batch["turns"].extend([t[:4] for t in two])
                    for host in hosts:
                        head, rows = read_trace(DATA / "predictions" / group, digest(DATA / "procedure.json"),
                                                kind, host, len(batch["turns"]))
                        check(sha256(follow.encode(batch)).hexdigest() == head["payload"], "input mismatch")
                        if args.audit_deadlines and kind == "port" and host == "dotnet":
                            result = complete_batch(
                                lambda: probe.launch("dotnet", batch, args.engine, args.editor),
                                TOTAL, len(protocol["modes"]))
                        else:
                            result = probe.launch(host, batch, args.engine, args.editor)
                        compare_decisions(group, host, kind, head, rows, result, protocol["modes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,help="also replay with this built DevKit directory")
    parser.add_argument("--engine",type=Path,help="include a local Godot console binary")
    parser.add_argument("--editor",type=Path,help="include Unity's managed toolchain")
    parser.add_argument("--audit-deadlines", action="store_true",
                        help="audit isolated .NET timeouts and require a complete fresh pass")
    options = parser.parse_args()
    if options.kit is None and (options.engine or options.editor):
        parser.error("pass --kit for live execution")
    for name, pin in RECORDS.items():
        print("Recount", name)
        current = recorded(HERE / name, pin)
        if HERE / name == DATA:
            plan = current
    if options.kit is not None:
        replay(options,plan)
