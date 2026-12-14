"""Score sealed Transfer J and verify the public glossary contrast offline."""
import argparse
from collections import Counter
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import tempfile
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PINNED = HERE/"predictions"
SEAL = "0a3d3e1334458552222b737d846bea0d2ff53ec12690d2d29f8011221cd0b6b9"
ARMS = ("default", "intent", "guard", "declared")
sys.dont_write_bytecode = True
spec = spec_from_file_location("transfer_i", HERE.parents[1]/"intent/holdout/score.py")
I = module_from_spec(spec)
spec.loader.exec_module(I)
H = I.H
check, N, HOSTS = H.check, H.N, H.HOSTS


def verify_sources(seal, lock, adapter):
    H.checked(HERE/"project.py", adapter["adapterSha256"])
    sources = json.loads(H.checked(HERE/"inputs.json", seal["source"]))
    check(H.digest(H.canonical(sources)) == lock["sourceDigest"], "source manifest")
    for name, expected in sources.items():
        if name.startswith(("generated/", "reference/generated/")) or name in ("generated.cs", "generated.gd"):
            continue
        if name == "intent/checker":
            path = HERE.parents[1]/"routing/checks/lanes/proof.py"
        else:
            path = (HERE.parents[1] if name.startswith(("intent/", "reference/")) else ROOT)/name
        check(H.digest(path.read_text("utf8").encode()) == expected, f"changed source {name}")
    sys.path.insert(0, str(HERE))
    import project
    scratch = ROOT/".artifacts/coop09-ref-score"
    scratch.mkdir(parents=True, exist_ok=True)
    previous = tempfile.tempdir
    try:
        tempfile.tempdir = str(scratch)
        check(project.observe.fingerprints() == sources, "generated code or input set changed")
    finally:
        tempfile.tempdir = previous
    return project


def terms(item):
    return [item["label"], *item["names"]]


def compile_words(words):
    """Independent fixture check. Longest alternative first, non-overlapping ASCII word edges."""
    def word(c):
        return c == "_" or (c.isascii() and c.isalnum())
    ordered = sorted(set(words), key=lambda s: (-len(s), s))
    return re.compile("|".join(("(?<![a-z0-9_])" if word(s[0]) else "") + re.escape(s)
                              + ("(?![a-z0-9_])" if word(s[-1]) else "") for s in ordered))


def validate_projection(project, original, prepared, masked, plain, public, adapter):
    """Recheck the adapter and vocabulary independently of the recorded answers."""
    words, patterns = {}, {}
    empty_tags, duplicates, tails = 0, [], []
    for source, scene in zip(original, prepared, strict=True):
        for before, item in zip(source["items"], scene["items"], strict=True):
            expected = dict(before)
            if "tags" not in expected:
                expected["tags"] = []
                empty_tags += 1
            if len(before["names"]) > 16:
                aliases = [x for x in before["names"] if x != before["label"]]
                duplicates.extend([before["label"]] * (len(before["names"])-len(aliases)))
                tails.extend(aliases[16:])
                expected["names"] = aliases[:16]
            check(expected == item, "observation adaptation")
        vocab = sorted({s for t in scene["items"] for s in terms(t)})
        words[scene["id"]] = vocab
        patterns[scene["id"]] = compile_words(map(project.normalize, vocab))
    evidence = adapter["observationAdapter"]
    check((empty_tags, len(duplicates), len(tails), len(masked)) ==
          (evidence["emptyTags"], evidence["duplicateLabelsRemoved"], evidence["excessAliasesOmitted"],
           evidence["unchangedMarks"]), "adapter counts")
    unadapted = project.capture.payload(original, masked, True)
    old = {w["id"]: w for w in unadapted["worlds"]}
    visible = {}
    frames = {}
    for a, b in zip(plain["worlds"], public["worlds"], strict=True):
        wid = a["id"]
        scene = wid.split("_", 1)[-1] if wid not in words else wid
        check(b == {**a, "public_nouns": words[scene]}, "public information changed")
        frames[wid] = a
        visible[wid] = {project.normalize(s) for t in a["items"] for s in terms(t)}
    check(plain["turns"] == public["turns"] == unadapted["turns"], "turn order")
    absent = {}
    for tick, (wid, _, text, _) in enumerate(plain["turns"], 1):
        check(project.mark(old[wid], text) == project.mark(frames[wid], text), f"mark drift at {tick}")
        matches = patterns[masked[(tick-1) % N][0]].findall(project.normalize(text))
        missing = [s for s in matches if s not in visible[wid]]
        if missing:
            absent[tick] = missing
    return absent, {"unchangedMarks": len(plain["turns"]), "duplicateLabels": duplicates,
                    "unusedTail": tails, "publicStringCounts": {k: len(v) for k, v in words.items()}}


def read_problem(model):
    seal = json.loads(H.checked(HERE/"seal.json", SEAL))
    lock = json.loads(H.checked(HERE/"lock.json", seal["lock"]))
    adapter = json.loads(H.checked(HERE/"adapter.json", seal["adaptation"]))
    check(adapter["initialLock"] == seal["lock"] and adapter["firstAttempt"]["frozen"] == seal["freeze"]
          and adapter["firstAttempt"]["predictions"] == 0 and seal["attempt"] == 2, "attempt record")
    H.checked(HERE/"PROTOCOL.md", lock["protocolDigest"])
    if model:
        check(len(H.checked(model, lock["modelDigest"])) == lock["bytes"], "model length")
    project = verify_sources(seal, lock, adapter)
    data, judge = lock["data"], lock["judge"]
    author = H.manifest(HERE/"questions", data["SHA256SUMS"], data.keys()-{"SHA256SUMS"}, data)
    second = H.manifest(HERE/"reviewer", judge["SHA256SUMS"], judge.keys()-{"SHA256SUMS"}, judge)
    original, masked, cases, audit = [json.loads(author[k+".json"]) for k in ("worlds", "masked", "cases", "audit")]
    review = json.loads(second["judgments.json"])
    check(audit["index_base"] == 0 and audit["worlds_sha256"] == data["worlds.json"], "audit binding")
    check(len(cases) == len(review) == N and [x[:4] for x in cases] == masked, "ordered labels")
    check(all(len(x) == 5 and x[3] in ("clear", "disputed") and x[4] for x in review), "reviewer format")
    prepared = project.project(original, masked)
    plain, public = project.observe.inputs(prepared, masked)
    for name, payload in (("inputDigest", plain), ("publicDigest", public)):
        check(H.digest(H.canonical(payload)) == adapter[name], f"projection mismatch {name}")
    absent, projection_audit = validate_projection(project, original, prepared, masked, plain, public, adapter)
    # The SDK includes the display label automatically. Restore it only for the alias audit.
    effective = [{**scene, "items": [{**item, "names": list(dict.fromkeys(terms(item)))}
                                     for item in scene["items"]]} for scene in prepared]
    audited = I.audit_rows(effective, cases, audit, review)
    check(audited == I.audit_rows(original, cases, audit, review), "changed key interpretation")
    notes, projections, evidence = audited
    evidence["projection"] = projection_audit
    return seal, lock, adapter, project, plain, cases, review, notes, projections, evidence, absent


def logs(folder, seal, lock, adapter, project, plain):
    raw = (folder/"capture.json").read_bytes()
    if folder == PINNED:
        check(H.digest(raw) == seal["capture"], "prediction seal")
    record = json.loads(raw)
    check(datetime.fromisoformat(lock["created"]) <= datetime.fromisoformat(record["started"]) <=
          datetime.fromisoformat(record["sealed"]), "capture order")
    check(record["source"] == "j" and record["sourceDigest"] == lock["sourceDigest"] and
          record["modelDigest"] == lock["modelDigest"], "policy or model changed")
    check(record["primary"] == N and record["total"] == H.TOTAL and
          all(record[k] == adapter[k] for k in ("inputDigest", "publicDigest")), "wrong projected inputs")
    check(set(record["runs"]) == {f"{h}-{a}.csv" for h in HOSTS for a in ARMS}, "need all 12 runs")
    inventory = {w["id"]: {t["id"]: t["verbs"] for t in w["items"]} for w in plain["worlds"]}
    runs = {}
    scope = project.observe.scope
    for host in HOSTS:
        for arm in ARMS:
            file = f"{host}-{arm}.csv"
            entry = record["runs"][file]
            driver = scope.driver(host, True) if arm in ("guard", "declared") else scope.BASE_DRIVER(host, arm == "intent")
            check(entry["driver"] == H.digest(driver.encode()), f"driver {file}")
            contents = H.checked(folder/file, entry["sha256"])
            runs[host, arm] = H.read_log(contents, entry, inventory, plain["turns"], file)
    integrity = {"sealedCapture": folder == PINNED, "captureSHA256": H.digest(raw), "sealSHA256": SEAL,
                 "seal": seal, "adapter": adapter, "protocolSHA256": lock["protocolDigest"], "capture": record,
                 "authorManifest": lock["data"]["SHA256SUMS"], "reviewerManifest": lock["judge"]["SHA256SUMS"]}
    return runs, integrity


def visible_counts(trace, projections, author):
    groups = {}
    for (i, removed, condition, detail), answer in zip(projections, trace[N:], strict=True):
        if condition != "explicit_visible":
            continue
        key = "rejectedOmitted" if detail["rejected"] == removed else "otherOmitted"
        row = groups.setdefault(key, Counter(n=0, exact=0, wrongPreview=0))
        row.update(n=1, exact=int(answer[:3] == author[i-1]),
                   wrongPreview=int(answer[0] == "preview" and answer[:3] != author[i-1]))
    return groups


def contrast(guard, declared, absent, projections, cases):
    """Check every field on every tick, including unchanged and non-preview outcomes."""
    held = ("clarify", "", "", "check_reference", "0", "0")
    changes, unexpected, rule_mismatches = [], [], []
    for tick, (before, after) in enumerate(zip(guard, declared, strict=True), 1):
        missing = absent.get(tick, [])
        expected = held if before[0] == "preview" and missing else before
        if expected != after:
            rule_mismatches.append(tick)
        if before == after:
            continue
        if before[0] != "preview" or after != held:
            unexpected.append(tick)
        i, removed, condition, detail = ((tick, "", "original", {}) if tick <= N else projections[tick-N-1])
        wanted = tuple(cases[i-1][4:7])
        if condition.startswith("missing_"):
            effect = "substitution"
        elif condition == "explicit_visible":
            effect = "correctVisible" if before[:3] == wanted else "wrongVisible"
        else:
            effect = "other"
        changes.append({"tick": tick, "row": i, "condition": condition, "effect": effect, "removed": removed,
                        "removedRejected": detail.get("rejected") == removed, "missingTerms": missing,
                        "requested": wanted, "guard": before, "declared": after})
    return {"n": len(guard), "unchanged": len(guard)-len(changes), "demotionOnly": not unexpected,
            "forbiddenChangeTicks": unexpected, "wordRuleMismatchTicks": rule_mismatches,
            "absentTermsByGuardRoute": Counter(guard[t-1][0] for t in absent),
            "effects": Counter(x["effect"] for x in changes), "changes": changes}


def endpoint_deltas(runs, projections):
    result = {}
    for arm in ARMS:
        answers = {h: runs[h, arm][0] for h in HOSTS}
        diffs = []
        for tick, group in enumerate(zip(*answers.values(), strict=True), 1):
            fields = {key: dict(zip(HOSTS, values)) for key, values in zip(H.FIELDS, zip(*group))
                      if len(set(values)) != 1}
            if fields:
                diffs.append({"tick": tick, "row": (tick-1) % N + 1, "fields": fields,
                              "removed": projections[tick-N-1][1] if tick > N else ""})
        result[arm] = {"n": H.TOTAL, "differences": diffs}
    return result


def store_once(table, key, host, value):
    """Only share results that are exactly equal, including reason-based counts."""
    if key in table and table[key] != value:
        key = f"{host}-{key}"
    table[key] = value
    return key


def analyze(folder, problem):
    seal, lock, adapter, project, plain, cases, review, notes, projections, evidence, absent = problem
    runs, integrity = logs(folder, seal, lock, adapter, project, plain)
    author, reviewer = [tuple(x[4:7]) for x in cases], [tuple(x[:3]) for x in review]
    report = {"format": "gamecue.transferJ.scores.1", "gates": lock["gates"], "integrity": integrity,
              "keyAgreement": H.agreement(cases, notes, review, author, reviewer), "audit": evidence,
              "hosts": {}, "scorecards": {}, "comparisons": {}, "publicContrast": {},
              "endpointDifferences": endpoint_deltas(runs, projections)}
    ledgers = {}
    for host in HOSTS:
        traces = {arm: runs[host, arm][0] for arm in ARMS}
        group = report["hosts"][host] = {"arms": {}, "comparisons": []}
        cards = {}
        for arm, answers in traces.items():
            elapsed = runs[host, arm][1]
            card = cards[arm] = I.scorecard(cases, notes, review, projections, author, reviewer, answers)
            card["withdrawals"]["explicitVisible"] = visible_counts(answers, projections, author)
            digest = card.pop("answersSHA256")
            key = store_once(report["scorecards"], arm, host, card)
            group["arms"][arm] = {"scorecard": key, "microseconds": elapsed, "answersSHA256": digest,
                                  **H.gates(lock["gates"], card["author"], card["withdrawals"], elapsed)}
        for old, new in combinations(ARMS, 2):
            result = I.comparisons(traces[old], traces[new], cards[old], cards[new], author, reviewer, projections)
            name = store_once(report["comparisons"], f"{new}_vs_{old}", host, result)
            group["comparisons"].append(name)
        test = contrast(traces["guard"], traces["declared"], absent, projections, cases)
        group["contrast"] = store_once(report["publicContrast"], "declared_vs_guard", host, test)
        ledgers[host] = I.miss_ledger(cases, review, projections, traces)
    if folder == PINNED:
        check(len(set(ledgers.values())) == 1, "different miss ledgers require separate host tables")
        check(all(x["demotionOnly"] and not x["wordRuleMismatchTicks"] for x in report["publicContrast"].values()),
              "public vocabulary invariant")
    return report, ledgers[HOSTS[0]]


def chart(report):
    """Each square represents an observed preview changed to clarification."""
    hosts = report["hosts"]
    check(len(report["publicContrast"]) == 1, "different public effects")
    contrast_data = report["publicContrast"]["declared_vs_guard"]
    effects = contrast_data["effects"]
    check(sum(effects.values()) == effects["substitution"]+effects["correctVisible"], "unexpected effect")
    guard, declared = [report["scorecards"][key]["withdrawals"] for key in ("guard", "declared")]
    def substitutions(card):
        return len(card["explicitSubstitutions"])

    def visible(card):
        return card["conditions"]["explicit_visible"]["exact"]

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="872" height="414" viewBox="0 0 872 414" '
           'role="img" aria-labelledby="t d">',
           '<title id="t">Transfer J public glossary effects per host</title>',
           '<desc id="d">The glossary blocked wrong substitutions and also blocked correct repairs. '
           'The lower chart compares P95 of the original calls to the 1000 microsecond ceiling.</desc>',
           '<rect width="872" height="414" fill="#fcfbf7"/>']
    ink, gray, green, ochre = "#192d39", "#506271", "#00685c", "#97411c"

    def text(x, y, value, color=ink, size=14, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Segoe UI,Arial,sans-serif" '
                   f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def line(x, y, end, bottom, stroke, width=1):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{end}" y2="{bottom}" stroke="{stroke}" stroke-width="{width}"/>')

    count = sum(effects.values())
    text(24, 35, f"Transfer J   /   {count} previews became clarifications", ink, 22, 600)
    text(848, 34, "Per host", gray, anchor="end")
    text(24, 69, "One square per changed preview", gray)
    for x, label in ((546, "Checks"), (692, "Guard"), (848, "Declared")):
        text(x, 69, label, gray, weight=600, anchor="end")
    for y, caption, key, color, n, metric in (
        (100, "Requested target gone", "substitution", green, 112, substitutions),
        (142, "Requested target visible", "correctVisible", ochre, 560, visible),
    ):
        text(24, y+5, caption)
        text(264, y+5, effects[key], color, 17, 600, "end")
        for j in range(effects[key]):
            svg.append(f'<rect x="{281+21*j}" y="{y-7}" width="14" height="14" fill="{color}"/>')
        text(546, y+5, n, gray, anchor="end")
        suffix = " wrong" if n == 112 else " correct"
        for x, card in ((692, guard), (848, declared)):
            text(x, y+5, str(metric(card))+suffix, ink, 15, 600, "end")
    line(24, 175, 848, 175, "#b5bebe")
    text(24, 207, "Original calls   /   P95 in µs", ink, 18, 600)
    text(692, 207, "Guard", gray, weight=600, anchor="end")
    text(848, 207, "Declared", green, weight=600, anchor="end")
    limit = report["gates"]["p95Micros"]
    for tick in (0, 250, 500, 750, 1000):
        x = 175 + tick*0.38
        line(x, 239, x, 369, "#d6dadb")
        text(x, 231, tick if tick != limit else "1,000 limit", ochre if tick == limit else gray,
             13, anchor="middle")
    for y, host, label in ((260, "dotnet", ".NET 10"), (303, "unity", "Unity Mono"), (346, "godot", "Godot 4.8")):
        text(24, y+5, label)
        for arm, dy, col, color in (("guard", -6, 692, gray), ("declared", 6, 848, green)):
            value = hosts[host]["arms"][arm]["microseconds"]["original"]["p95"]
            check(value <= 1150, "chart scale")
            line(175, y+dy, 175+value*0.38, y+dy, color, 8)
            text(col, y+5, f"{value:g}", color if value <= limit else ochre, 16, 600, "end")
    line(175+limit*0.38, 239, 175+limit*0.38, 369, ochre, 2)
    text(24, 394, "All five lost previews were corrections. The timing sample includes the first cold call.", gray)
    return ("\n".join(svg)+"\n</svg>\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate pinned JSON, CSV and SVG")
    mode.add_argument("--check", action="store_true", help="verify pinned artifacts and any supplied replay")
    parser.add_argument("--capture", type=Path, metavar="DIR", help="score a projected J rerun, JSON to stdout")
    parser.add_argument("--model", type=Path, metavar="FILE", help="verify regenerated model bytes too")
    args = parser.parse_args()
    if args.capture and args.write:
        parser.error("--capture is read-only")
    problem = read_problem(args.model)
    if args.capture:
        trial, _ = analyze(args.capture.resolve(), problem)
        if not args.check:
            sys.stdout.buffer.write(H.formatted(trial))
            return
    summary, ledger = analyze(PINNED, problem)
    for file, data in (("summary.json", H.formatted(summary)), ("misses.csv", ledger), ("comparison.svg", chart(summary))):
        if args.write:
            (HERE/file).write_bytes(data)
        else:
            check((HERE/file).read_bytes() == data, f"stale output {file}")
    if args.capture:
        for host in HOSTS:
            for arm in ARMS:
                check(trial["hosts"][host]["arms"][arm]["answersSHA256"] ==
                      summary["hosts"][host]["arms"][arm]["answersSHA256"], f"changed behavior {host}-{arm}")
    passed = sum(x["arms"]["declared"]["passed"] for x in summary["hosts"].values())
    print(f"J evidence {'written' if args.write else 'verified'} | declared passed all gates on {passed}/3 hosts")


if __name__ == "__main__":
    main()
