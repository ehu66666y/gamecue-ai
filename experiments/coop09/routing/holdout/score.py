"""Score the sealed Transfer H prediction logs without executing a game or fitting a model."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
AUTHOR, REVIEWER, PINNED = HERE/"coop09-blind", HERE/"reviewer", HERE/"predictions"
SEAL = "78f582dfe1399362e2b2525c42ed03318737b49affa90f473a27fa3ac8d516a7"
HOSTS = ("dotnet", "godot", "unity")
ARMS = ("default", "indexed", "pair")
ROUTES = ("preview", "clarify", "cancel", "none")
FIELDS = ("route", "verb", "target", "reason", "hasToken", "canConfirm")
EXPLICIT = ("named", "offered", "repair")
N, REMOVALS = 256, 6
TOTAL = N * (REMOVALS + 1)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)+"\n").encode()


def checked(path, expected):
    data = path.read_bytes()
    check(digest(data) == expected, f"SHA-256 mismatch in {path.name}")
    return data


def manifest(folder, expected, names, lock):
    """The reviewer's two relative references must resolve to this same masked corpus."""
    index = checked(folder/"SHA256SUMS", expected).decode("utf8").splitlines()
    entries = {}
    for line in index:
        hexdigest, name = line.split("  ", 1)
        check(name in names and name not in entries, f"unexpected manifest entry {name}")
        entries[name] = checked(folder/name, hexdigest)
        if Path(name).name in lock:
            check(lock[Path(name).name] == hexdigest, f"input differs from lock: {name}")
    check(set(entries) == names, f"incomplete {folder.name} manifest")
    return entries


def verify_sources(lock):
    # Check the frozen import dependencies as data before using their pure helpers.
    sources = json.loads((HERE/"inputs.json").read_bytes())
    check(digest(canonical(sources)) == lock["sourceDigest"], "source manifest mismatch")
    for name, expected in sources.items():
        if name not in ("generated.cs", "generated.gd"):
            check(digest((ROOT/name).read_text("utf8").encode()) == expected, f"source changed: {name}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parent))
    import capture
    check(capture.sources() == sources, "source set or generated index changed")
    return capture


def load_inputs(folder, model):
    seal = json.loads(checked(HERE/"seal.json", SEAL))
    lock = json.loads(checked(HERE/"lock.json", seal["lock"]))
    checked(HERE/"PROTOCOL.md", lock["protocolDigest"])
    frozen = verify_sources(lock)
    a = manifest(AUTHOR, lock["commitment"],
                 {"README.md", "audit.json", "cases.json", "masked.json", "verify.py", "worlds.json"}, lock)
    r = manifest(REVIEWER, lock["keyCommitment"],
                 {"Protocol.md", "judgments.json", "check_key.py",
                  "../coop09-blind/worlds.json", "../coop09-blind/masked.json"}, lock)
    worlds = json.loads(a["worlds.json"])
    masked = json.loads(a["masked.json"])
    cases = json.loads(a["cases.json"])
    notes = {row["row_1based"]: row for row in json.loads(a["audit.json"])}
    review = json.loads(r["judgments.json"])
    check(len(review) == len(cases) == N and [c[:4] for c in cases] == masked, "key alignment")
    check(len(worlds) == 4 and all(len(w["items"]) == REMOVALS for w in worlds), "world sizes")
    payload = frozen.payload(worlds, masked, True)
    raw = (folder/"capture.json").read_bytes()
    recorded = json.loads(raw)
    if folder == PINNED:
        check(digest(raw) == seal["capture"] and recorded["sealed"] == seal["closedAt"], "prediction seal")
    check(datetime.fromisoformat(recorded["started"]) <= datetime.fromisoformat(recorded["sealed"]), "capture dates")
    check(recorded["source"] == "held_out" and recorded["primary"] == N and recorded["total"] == TOTAL,
          "expected full Transfer H capture")
    check(recorded["sourceDigest"] == lock["sourceDigest"] == seal["source"], "source commitment")
    check(recorded["modelDigest"] == lock["modelDigest"] == seal["candidate"], "model commitment")
    if model:
        check(len(checked(model, seal["candidate"])) == lock["bytes"], "model length")
    check(digest(canonical(payload)) == recorded["inputDigest"], "ordered masked input digest")
    names = {f"{h}-{a}.csv" for h in HOSTS for a in ARMS}
    check(set(recorded["runs"]) == names, "all nine arms required")
    logs = {}
    inventory = {w["id"]: {item["id"]: item["verbs"] for item in w["items"]} for w in payload["worlds"]}
    for host in HOSTS:
        for arm in ARMS:
            file = f"{host}-{arm}.csv"
            entry = recorded["runs"][file]
            check(entry["driver"] == digest(frozen.driver(host, arm == "pair").encode()), f"driver {file}")
            raw_log = checked(folder/file, entry["sha256"])
            logs[host, arm] = read_log(raw_log, entry, inventory, payload["turns"], file)
    integrity = {"sealedCapture": folder == PINNED, "captureSHA256": digest(raw), "sealSHA256": SEAL,
                 "seal": seal, "protocolSHA256": lock["protocolDigest"], "authorManifest": lock["commitment"],
                 "reviewerManifest": lock["keyCommitment"], "capture": recorded}
    return lock["gates"], integrity, worlds, cases, notes, review, logs


def micros(ticks, hz):
    return round(ticks * 1_000_000 / hz, 6)


def timing(ticks, hz):
    values = sorted(ticks)
    # Nearest rank counts the first observation. No warm-up removal or interpolation.
    return {"n": len(values), **{f"p{p}": micros(values[(p*len(values)+99)//100-1], hz) for p in (50, 95, 99)}}


def read_log(data, entry, inventory, turns, file):
    reader = csv.reader(io.StringIO(data.decode("utf8"), newline=""), strict=True)
    check(next(reader) == ["tick", *FIELDS, "ticks"], f"bad header {file}")
    hz = entry["frequency"]
    check(type(hz) is int and hz > 0 and type(entry["setupTicks"]) is int and entry["setupTicks"] >= 0,
          f"invalid clock {file}")
    predictions, ticks = [], []
    for i, row in enumerate(reader, 1):
        check(i <= TOTAL and len(row) == 8 and row[0] == str(i), f"bad tick {file} {i}")
        _, route, verb, target, reason, token, allowed, elapsed = row
        preview = route == "preview"
        check(route in ROUTES and token == allowed == str(int(preview)), f"receipt {file} {i}")
        scene = inventory[turns[i-1][0]]
        check((target in scene and verb in scene[target]) if preview else not (verb or target),
              f"invalid or missing target {file} {i}")
        check(elapsed.isascii() and elapsed.isdecimal(), f"invalid elapsed time {file} {i}")
        predictions.append(tuple(row[1:-1]))
        ticks.append(int(elapsed))
    check(len(predictions) == entry["rows"] == len(turns) == TOTAL, f"incomplete {file}")
    elapsed = {"setup": micros(entry["setupTicks"], hz), "first": micros(ticks[0], hz),
               "original": timing(ticks[:N], hz), "withdrawals": timing(ticks[N:], hz),
               "byRemovedSlot": [timing(ticks[i:i+N], hz) for i in range(N, TOTAL, N)]}
    return tuple(predictions), elapsed


def breakdown(cases, notes, matches):
    groups = defaultdict(lambda: defaultdict(Counter))
    for i, (case, ok) in enumerate(zip(cases, matches, strict=True), 1):
        axes = {"world": case[0], "language": case[1], "group": case[7]}
        if case[7] == "cancel":
            axes["stopType"] = notes[i]["kind"]
        for axis, key in axes.items():
            groups[axis][key].update(n=1, exact=int(ok))
    return groups


def agreement(cases, notes, review, author, reviewer):
    agree = [a == b for a, b in zip(author, reviewer, strict=True)]
    return {"exact": sum(agree), "n": len(agree),
            "route": sum(a[0] == b[0] for a, b in zip(author, reviewer)),
            "by": breakdown(cases, notes, agree),
            "confidence": Counter(row[3] for row in review),
            "disputedRows": [i for i, row in enumerate(review, 1) if row[3] == "disputed"],
            "differences": [{"row": i, "author": author[i-1], "reviewer": reviewer[i-1],
                             "reason": review[i-1][4]} for i, ok in enumerate(agree, 1) if not ok]}


def score_key(cases, notes, key, predictions):
    rows = zip(key, predictions[:N], strict=True)
    correct, missed, false, wrong, stops, false_stops = [], [], [], [], [], []
    confusion = {route: Counter({r: 0 for r in ROUTES}) for route in ROUTES}
    for i, (expected, actual) in enumerate(rows, 1):
        want, got = expected[0], actual[0]
        hit = expected == actual[:3]
        correct.append(hit)
        confusion[want][got] += 1
        if not hit:
            if want == "preview":
                missed.append(i)
                if got == "preview":
                    wrong.append(i)
            elif got == "preview":
                false.append(i)
            if want == "cancel":
                stops.append(i)
            if got == "cancel":
                false_stops.append(i)
    actions = sum(confusion["preview"].values())
    successes = confusion["preview"]["preview"] - len(wrong)
    attempted = successes + len(wrong) + len(false)
    return {"n": N, "exact": sum(correct), "misses": N - sum(correct),
            "actions": actions, "other": N - actions, "correctPreviews": successes, "previews": attempted,
            "precisionPct": round(100 * successes / attempted, 3) if attempted else None,
            "recallPct": round(100 * successes / actions, 3),
            "stops": sum(confusion["cancel"].values()), "cancelled": confusion["cancel"]["cancel"],
            "missedActionRows": missed, "wrongActionRows": wrong, "falsePreviewRows": false,
            "missedStopRows": stops, "falseStopRows": false_stops,
            "confusion": confusion, "by": breakdown(cases, notes, correct)}


def paired(key, baseline, trial):
    fixes, regressions, changed_misses = [], [], []
    both_right = 0
    for i, (want, old, new) in enumerate(zip(key, baseline[:N], trial[:N], strict=True), 1):
        if old[:3] == new[:3]:
            both_right += int(want == new[:3])
        elif want == new[:3]:
            fixes.append(i)
        elif want == old[:3]:
            regressions.append(i)
        else:
            changed_misses.append(i)
    return {"bothRight": both_right, "bothWrong": N - both_right - len(fixes) - len(regressions),
            "fixedRows": fixes, "regressedRows": regressions, "changedStillWrong": changed_misses}


def divergence(left, right):
    """Compare all six recorded decision fields, independent of runtime timing."""
    def diff(start, end):
        changes = [i for i in range(start, end) if left[i] != right[i]]
        return {"n": end - start, "changed": len(changes),
                "tripleChanged": sum(left[i][:3] != right[i][:3] for i in changes),
                "byField": {key: sum(left[i][j] != right[i][j] for i in changes) for j, key in enumerate(FIELDS)}}
    return {"original": diff(0, N), "withdrawals": diff(N, TOTAL)}


def projections(worlds, cases, notes):
    """Describe each withdrawal using the author's notes. No imputed second key."""
    items = {w["id"]: w["items"] for w in worlds}
    result = []
    for slot in range(REMOVALS):
        for i, case in enumerate(cases, 1):
            remaining = items[case[0]].copy()
            omitted = remaining.pop(slot)["id"]
            _, verb, target, group = case[4:]
            removed = omitted == target
            note = notes.get(i, {})
            detail = {}
            if group in EXPLICIT:
                condition = "missing_"+group if removed else "explicit_visible"
                detail["rejected"] = note.get("rejected")
            elif group == "ambiguous":
                survivors = [x for x in note["choices"] if x != omitted]
                condition = "one_choice" if len(survivors) == 1 else "two_choices"
                detail["choices"] = survivors
                detail["verb"] = note["verb"]
            elif group == "spatial":
                condition = "spatial_removed" if removed else "spatial_visible"
                axis = note["axis"]
                ordered = sorted(remaining, key=lambda x: x[axis], reverse=note["order"] == "max")
                allowed = [x for x in ordered if verb in x["verbs"]]
                check(allowed and ordered[0][axis] != ordered[1][axis], "ambiguous reduced extremum")
                check(len(allowed) == 1 or allowed[0][axis] != allowed[1][axis], "eligible spatial tie")
                detail["geometric"] = ordered[0]["id"]
                detail["eligible"] = allowed[0]["id"]
            else:
                condition = group
            result.append((i, omitted, condition, detail))
    expected = {"missing_named": 64, "missing_repair": 24, "missing_offered": 24, "explicit_visible": 560,
                "two_choices": 96, "one_choice": 48, "spatial_visible": 160, "spatial_removed": 32,
                "cancel": 192, "report": 192, "aside": 144}
    check(Counter(row[2] for row in result) == expected, "wrong withdrawal strata")
    return result


def withdrawals(cases, projection, predictions):
    groups = defaultdict(lambda: {"n": 0, "routes": Counter({r: 0 for r in ROUTES}),
                                 "changed": 0, "changedIncludingReason": 0, "transitions": Counter()})
    expired = []
    for tick, (i, omitted, condition, detail) in enumerate(projection, N+1):
        expected = tuple(cases[i-1][4:7])
        before, now = predictions[i-1], predictions[tick-1]
        group = groups[condition]
        group["n"] += 1
        group["routes"][now[0]] += 1
        group["changedIncludingReason"] += int(before != now)
        if before[:3] != now[:3]:
            group["changed"] += 1
            group["transitions"][f"{before[0]}->{now[0]}"] += 1
        preview = now[0] == "preview"
        if condition.startswith("missing_") and preview:
            expired.append({"tick": tick, "row": i, "omitted": omitted, "substitute": now[:3],
                            "rejectedAlternative": now[2] == detail["rejected"]})
        if condition in ("explicit_visible", "spatial_visible"):
            group.setdefault("exact", 0)
            group.setdefault("wrongPair", 0)
            group["exact"] += int(now[:3] == expected)
            group["wrongPair"] += int(preview and now[:3] != expected)
        if condition == "one_choice":
            group.setdefault("previewOfSurvivor", 0)
            group["previewOfSurvivor"] += int(now[1:3] == (detail["verb"], detail["choices"][0]))
        if condition == "spatial_removed":
            supported = detail["geometric"] == detail["eligible"]
            name = "newExtremumAllowed" if supported else "newExtremumIneligible"
            subset = group.setdefault(name, Counter(n=0, firstAllowed=0, otherPreview=0, abstained=0))
            outcome = "firstAllowed" if now[1:3] == (expected[1], detail["eligible"]) else (
                "otherPreview" if preview else "abstained")
            subset.update(["n", outcome])
    return {"conditions": groups, "explicitSubstitutions": expired,
            "changedTriples": sum(x["changed"] for x in groups.values()),
            "changedIncludingReason": sum(x["changedIncludingReason"] for x in groups.values())}


def gates(spec, primary, replay, elapsed):
    check(primary["n"] == spec["denominator"] and primary["actions"] == 144 and primary["other"] == 112
          and primary["stops"] == spec["expectedStops"], "primary denominators")
    tests = {"exact": primary["exact"] >= spec["minimumExact"],
             "recall": primary["correctPreviews"] * 100 >= spec["actionRecallPct"] * primary["actions"],
             "stops": primary["cancelled"] == spec["expectedStops"],
             "wrongAction": not primary["wrongActionRows"], "falsePreview": not primary["falsePreviewRows"],
             "substitution": not replay["explicitSubstitutions"],
             "p95": elapsed["original"]["p95"] <= spec["p95Micros"]}
    return {"passed": all(tests.values()), "tests": tests}


def misses(cases, review, projection, traces):
    """One line per original miss against either key, or breach of a fixed replay expectation."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["tick", "row_1based", "world", "lang", "group", "utterance", "prior", "condition",
                     "removed", "author_full", "reviewer_full", "replay_check",
                     *[name+part for name in traces for part in ("_answer", "_reason")]])

    def text(row):
        return "/".join(filter(None, row[:3]))

    for tick in range(1, TOTAL+1):
        if tick <= N:
            i, removed, condition = tick, "", "original"
        else:
            i, removed, condition, _ = projection[tick-N-1]
        world, lang, utterance, prior, *answer, group = cases[i-1]
        main, other = text(answer), text(review[i-1])
        results = [trace[tick-1] for trace in traces.values()]
        rule = ""
        if condition == "original":
            issue = any(text(x) != main or text(x) != other for x in results)
        elif condition == "spatial_removed":
            continue  # A different extremum has no gold label.
        elif condition.startswith("missing_") or condition == "one_choice":
            rule = "no_preview"
            issue = any(x[0] == "preview" for x in results)
        else:
            rule = main  # Explicit or spatial target survives, or the original non-action still applies.
            issue = any(text(x) != rule for x in results)
        if issue:
            writer.writerow([tick, i, world, lang, group, utterance, prior, condition, removed, main, other, rule,
                             *[value for x in results for value in (text(x), x[3])]])
    return output.getvalue().encode()


def analyze(folder, model):
    spec, integrity, worlds, cases, notes, review, logs = load_inputs(folder, model)
    author = [tuple(x[4:7]) for x in cases]
    reviewer = [tuple(x[:3]) for x in review]
    projection = projections(worlds, cases, notes)
    summary = {"format": "gamecue.transferH.scores.1", "integrity": integrity, "gates": spec,
               "keyAgreement": agreement(cases, notes, review, author, reviewer),
               "hosts": {}, "transcripts": {}, "pairedAgainstDefault": {}, "endpointDifferences": {}}
    traces = {}
    shared = all(logs[host, arm][0] == logs[HOSTS[0], arm][0] for host in HOSTS for arm in ARMS)
    for host in HOSTS:
        host_results = summary["hosts"][host] = {}
        baseline = logs[host, "default"][0]
        for arm in ARMS:
            predictions, elapsed = logs[host, arm]
            # Identical transcripts share one scorecard. Never pool timings or multiply sample sizes.
            label = arm if shared else f"{host}-{arm}"
            name = next((k for k, v in traces.items() if v == predictions), label)
            if name not in traces:
                traces[name] = predictions
                summary["transcripts"][name] = {
                    "answersSHA256": digest(canonical(predictions)),
                    "author": score_key(cases, notes, author, predictions),
                    "reviewer": score_key(cases, notes, reviewer, predictions),
                    "withdrawals": withdrawals(cases, projection, predictions)}
            scores = summary["transcripts"][name]
            result = host_results[arm] = {"transcript": name, "microseconds": elapsed,
                                         **gates(spec, scores["author"], scores["withdrawals"], elapsed)}
            if arm != "default":
                result["comparison"] = label
                if label not in summary["pairedAgainstDefault"]:
                    summary["pairedAgainstDefault"][label] = {
                        "author": paired(author, baseline, predictions),
                        "reviewer": paired(reviewer, baseline, predictions),
                        "differences": divergence(baseline, predictions)}
    for j, host in enumerate(HOSTS):
        for other in HOSTS[j+1:]:
            summary["endpointDifferences"][f"{host} vs {other}"] = {
                arm: divergence(logs[host, arm][0], logs[other, arm][0]) for arm in ARMS}
    return summary, misses(cases, review, projection, traces)


def chart(summary):
    """One shared count scale, explicit denominators and numerical maximum for each gate."""
    hosts = summary["hosts"]
    baseline, pair = [hosts[HOSTS[0]][arm]["transcript"] for arm in ("default", "pair")]
    check(all(h["default"]["transcript"] == h["indexed"]["transcript"] == baseline
              and h["pair"]["transcript"] == pair for h in hosts.values()), "unshared chart endpoints")
    cards = [summary["transcripts"][name] for name in (baseline, pair)]
    author = [c["author"] for c in cards]
    spec = summary["gates"]
    rows = [
        ("Inexact answers", N, [x["misses"] for x in author], N-spec["minimumExact"]),
        ("Missed actions", 144, [len(x["missedActionRows"]) for x in author], 144*(100-spec["actionRecallPct"])//100),
        ("Missed stops", spec["expectedStops"], [len(x["missedStopRows"]) for x in author], 0),
        ("Wrong verb or target", 144, [len(x["wrongActionRows"]) for x in author], 0),
        ("False previews", 112, [len(x["falsePreviewRows"]) for x in author], 0),
        ("Substitutions", 112, [len(c["withdrawals"]["explicitSubstitutions"]) for c in cards], 0)]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="864" height="382" viewBox="0 0 864 382" '
           'role="img" aria-labelledby="t d">',
           '<title id="t">Transfer H errors per host against the author key</title>',
           '<desc id="d">Lower counts are better. The last row uses explicit object removals. '
           'These overlapping measures must not be added.</desc>',
           '<rect width="864" height="382" fill="#fcfbf7"/>']
    ink, gray, teal, rust = "#192c37", "#566674", "#006656", "#933c1f"

    def txt(x, y, value, size=14, fill=ink, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="Segoe UI,Arial,sans-serif" '
                   f'font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')

    def line(x, y, end, bottom, stroke, width=1):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{bottom}" stroke="{stroke}" stroke-width="{width}"/>')

    txt(24, 34, "Transfer H   /   Errors per host", 22, weight=600)
    txt(840, 33, "Author key     ·     Lower is better", fill=gray, anchor="end")
    txt(24, 70, "Measure", fill=gray)
    txt(210, 70, "Trials", fill=gray, anchor="end")
    for x, label, color in [(635, "Default = indexed", gray), (738, "Pair", teal), (838, "Limit", rust)]:
        txt(x, 70, label, fill=color, weight=600, anchor="end")
    for tick in (0, 10, 20, 30, 40):
        x = 242 + 6*tick
        line(x, 82, x, 331, "#d5dad8")
        txt(x, 70, tick, 12, gray, anchor="middle")
    for j, (name, n, values, limit) in enumerate(rows):
        y = 102 + j*40 + (10 if j == 5 else 0)
        txt(24, y+5, name)
        txt(210, y+5, n, fill=gray, anchor="end")
        for offset, label_x, color, value in zip((-6, 6), (635, 738), (gray, teal), values):
            check(value <= 40, "chart count out of scale")
            if value:
                line(242, y+offset, 242+6*value, y+offset, color, 8)
            txt(label_x, y+5, value, 16, color, 600, "end")
        txt(838, y+5, limit, 15, rust, 600, "end")
        line(242+6*limit, y-13, 242+6*limit, y+13, rust, 2)
    line(24, 287, 840, 287, "#acb5b5")
    txt(24, 360, "Only the last row removes a named, offered or corrected target. Counts overlap across measures.",
        14, gray)
    return ("\n".join(svg) + "\n</svg>\n").encode()


def formatted(summary):
    return (json.dumps(summary, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)+"\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify pinned outputs, also compare any separate replay")
    mode.add_argument("--write", action="store_true", help="regenerate pinned JSON, CSV and SVG")
    parser.add_argument("--capture", type=Path, metavar="DIR", help="score another full capture, JSON to stdout")
    parser.add_argument("--model", type=Path, help="also verify a locally regenerated speech.bin")
    args = parser.parse_args()
    if args.capture and args.write:
        parser.error("--capture is read-only")
    if args.capture:
        trial, _ = analyze(args.capture.resolve(), args.model)
        if not args.check:
            sys.stdout.buffer.write(formatted(trial))
            return
    summary, csv_bytes = analyze(PINNED, args.model)
    products = {"summary.json": formatted(summary), "misses.csv": csv_bytes, "comparison.svg": chart(summary)}
    for name, content in products.items():
        path = HERE/name
        if args.write:
            path.write_bytes(content)
        else:
            check(path.read_bytes() == content, f"stale output: {name}")
    if args.capture:
        def fingerprint(report, host, arm):
            key = report["hosts"][host][arm]["transcript"]
            return report["transcripts"][key]["answersSHA256"]
        for host in HOSTS:
            for arm in ARMS:
                check(fingerprint(summary, host, arm) == fingerprint(trial, host, arm),
                      f"replay behavior changed for {host} {arm}")
    passed = [host for host in HOSTS if summary["hosts"][host]["pair"]["passed"]]
    print(f"H evidence {'written' if args.write else 'verified'} | pair passed all gates on {len(passed)}/3 hosts")


if __name__ == "__main__":
    main()
