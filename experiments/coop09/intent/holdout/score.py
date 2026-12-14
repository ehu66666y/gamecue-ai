"""Offline scoring of Transfer I. No inference, fitting, engine startup or label changes."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
import io
import json
import math
from pathlib import Path
import re
import sys
import tempfile
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PINNED = HERE/"predictions"
SEAL = "5d062eede16f56369dfb69179cbe6c3bc859fad19c9a244eed7f28e19eb6e83a"
ARMS = ("default", "indexed", "pair", "intent")
sys.dont_write_bytecode = True
# Use the H definitions of exact match, timing, eligibility, gates and paired comparisons.
spec = spec_from_file_location("transfer_h", HERE.parents[1]/"routing/holdout/score.py")
H = module_from_spec(spec)
spec.loader.exec_module(H)
check, N, HOSTS = H.check, H.N, H.HOSTS


def verify_policy(seal, lock):
    sources = json.loads(H.checked(HERE/"inputs.json", seal["source"]))
    check(H.digest(H.canonical(sources)) == lock["sourceDigest"], "canonical source digest")
    for name, expected in sources.items():
        if name in ("generated.cs", "generated.gd") or name.startswith("generated/"):
            continue
        path = ROOT/name
        if name.startswith("intent/"):
            path = HERE.parents[1]/("routing/checks/lanes/proof.py" if name == "intent/checker" else name)
        check(H.digest(path.read_text("utf8").encode()) == expected, f"changed source {name}")
    # Reproduce all generated source hashes in an isolated temporary tree, without compiling.
    sys.path.insert(0, str(HERE.parent))
    import materialize
    scratch = ROOT/".artifacts/coop09-intent-score"
    scratch.mkdir(parents=True, exist_ok=True)
    old = tempfile.tempdir
    try:
        tempfile.tempdir = str(scratch)
        check(materialize.fingerprints() == sources, "generated policies or source set changed")
    finally:
        tempfile.tempdir = old
    return materialize.capture


def read_problem(model):
    seal = json.loads(H.checked(HERE/"seal.json", SEAL))
    lock = json.loads(H.checked(HERE/"lock.json", seal["lock"]))
    H.checked(HERE/"PROTOCOL.md", lock["protocolDigest"])
    frozen = verify_policy(seal, lock)
    if model:
        check(len(H.checked(model, lock["modelDigest"])) == lock["bytes"], "model length")
    data, judge = lock["data"], lock["judge"]
    author = H.manifest(HERE/"questions", data["SHA256SUMS"], data.keys()-{"SHA256SUMS"}, data)
    second = H.manifest(HERE/"reviewer", judge["SHA256SUMS"], judge.keys()-{"SHA256SUMS"}, judge)
    worlds, masked, cases, audit = [json.loads(author[k+".json"]) for k in ("worlds", "masked", "cases", "audit")]
    review = json.loads(second["judgments.json"])
    check(audit["index_base"] == 0 and audit["worlds_sha256"] == data["worlds.json"], "audit binding")
    check(len(cases) == len(review) == N and [c[:4] for c in cases] == masked, "key alignment")
    check(all(len(row) == 8 and all(type(x) is str for x in row) for row in cases), "author shape")
    check(all(len(row) == 5 and all(type(x) is str for x in row) and
              row[3] in ("clear", "disputed") and row[4] for row in review), "reviewer shape")
    notes, projections, evidence = audit_rows(worlds, cases, audit, review)
    payload = frozen.payload(worlds, masked, True)
    return seal, lock, frozen, payload, cases, review, notes, projections, evidence


def mentions(text, name):
    term = name.casefold()
    if term.isascii():
        return bool(re.search(r"(?<![a-z0-9])"+re.escape(term)+r"(?![a-z0-9])", text.casefold()))
    return term in text.casefold()


def audit_rows(worlds, cases, audit, review):
    """Map the I zero-based audit to one-based report rows. Rank only eligible items."""
    scenes = {w["id"]: w for w in worlds}
    check(len(scenes) == 4 and set(audit["geometry"]) == scenes.keys(), "scene IDs")
    legal = set()
    for wid, scene in scenes.items():
        geo = audit["geometry"][wid]
        check(len(scene["items"]) == len({x["id"] for x in scene["items"]}) == 6, "object IDs")
        for item in scene["items"]:
            x, y = geo["points"][item["id"]]
            d = math.hypot(x, y)
            check((item["horizontal"], item["distance"], item["player_distance"], item["alignment"]) ==
                  (x, round(d, 3), round(math.dist(geo["player"], (x, y)), 3), round(y/d, 4)), "scene geometry")
            legal.update((wid, v, item["id"]) for v in item["verbs"])
    for group in ("spatial", "repair", "ambiguous"):
        check(set(audit[group]) == {str(j) for j, c in enumerate(cases) if c[7] == group}, f"audit {group}")
    for field, group in (("action_then_cancel", "cancel"), ("incidental_overlap", "aside")):
        check(len(set(audit[field])) == 8 and all(0 <= i < N and cases[i][7] == group for i in audit[field]),
              f"audit {field}")

    notes, seen, filtered = {}, set(), []
    for j, case in enumerate(cases):
        wid, _, text, offer, route, verb, target, group = case
        items = scenes[wid]["items"]
        check(not offer or offer in scenes[wid]["verbs"], f"unknown prior {j}")
        check(route == {"ambiguous": "clarify", "cancel": "cancel", "report": "none",
                        "aside": "none"}.get(group, "preview"), f"route {j}")
        for label in (case[4:7], review[j][:3]):
            valid = (wid, *label[1:]) in legal if label[0] == "preview" else label[1:] == ["", ""]
            check(label[0] in H.ROUTES and valid, f"key eligibility {j}")
        note = notes[j+1] = {}
        if route == "preview":
            seen.add((wid, verb, target))
            check(not offer or offer == verb, f"offer {j}")
        if group in (*H.EXPLICIT, "ambiguous", "spatial"):
            frequency = Counter(x.casefold() for item in items for x in item["names"])
            named = {t["id"] for t in items for x in t["names"]
                     if frequency[x.casefold()] == 1 and mentions(text, x)}
            expected = {target} if group in H.EXPLICIT else set()
            if group == "repair":
                expected.add(audit["repair"][str(j)])
            check(named == expected, f"unique name references {j}")
        if group == "cancel":
            note["kind"] = "sameTurn" if j in audit["action_then_cancel"] else "other"
        elif group == "repair":
            old = audit["repair"][str(j)]
            check(old != target and (wid, verb, old) in legal, f"rejected target {j}")
            note["rejected"] = old
        elif group == "ambiguous":
            action, alias, choices = audit["ambiguous"][str(j)]
            valid = [t["id"] for t in items if action in t["verbs"] and (not alias or alias in t["names"])]
            check((not alias or mentions(text, alias)) and (not offer or action == offer)
                  and choices == valid and len(set(choices)) >= 2, f"competing choices {j}")
            note.update(choices=choices, verb=action)
        elif group == "spatial":
            axis, order, second, margin, count = audit["spatial"][str(j)]
            check(axis in ("distance", "player_distance", "alignment", "horizontal") and
                  order in ("min", "max"), f"axis {j}")
            ranked = sorted(items, key=lambda t: t[axis], reverse=order == "max")
            allowed = [t for t in ranked if verb in t["verbs"]]
            check(count == len(allowed) >= 2 and [t["id"] for t in allowed[:2]] == [target, second] and
                  0 < margin == round(abs(allowed[0][axis]-allowed[1][axis]), 4), f"extrema {j}")
            if ranked[0]["id"] != target:
                filtered.append(j+1)
            note.update(axis=axis, reverse=order == "max", second=second)
    check(legal == seen, "incomplete permission coverage")

    projections = []
    for slot in range(H.REMOVALS):
        for i, case in enumerate(cases, 1):
            wid, _, text, _, _, verb, target, condition = case
            items = scenes[wid]["items"].copy()
            missing = items.pop(slot)
            omitted = missing["id"]
            detail = notes[i].copy()
            if condition in H.EXPLICIT:
                condition = "missing_"+condition if omitted == target else "explicit_visible"
                detail.setdefault("rejected", None)
                if omitted == target:
                    detail["aliases"] = {item["id"]: overlapping_names(text, missing, item) for item in items}
            elif condition == "ambiguous":
                left = [x for x in detail["choices"] if x != omitted]
                detail["choices"] = left
                condition = "one_choice" if len(left) == 1 else f"choices_{len(left)}"
            elif condition == "spatial":
                axis = detail["axis"]
                ordered = sorted(items, key=lambda t: t[axis], reverse=detail["reverse"])
                allowed = [t for t in ordered if verb in t["verbs"]]
                check(len(allowed) == 1 or allowed[0][axis] != allowed[1][axis], "reduced spatial tie")
                check(allowed[0]["id"] == (detail["second"] if omitted == target else target), "reduced rank")
                detail.update(geometric=ordered[0]["id"], eligible=allowed[0]["id"])
                condition = "spatial_removed" if omitted == target else "spatial_visible"
            projections.append((i, omitted, condition, detail))
    evidence = {"filteredExtremumRows": filtered, "eligiblePairs": len(legal),
                "initialChoiceCounts": Counter(len(x["choices"]) for x in notes.values() if "choices" in x),
                "discontinuousPhrases": [int(k)+1 for k in audit["discontinuous_phrases"]],
                "incidentalOverlap": [j+1 for j in audit["incidental_overlap"]]}
    return notes, projections, evidence


def overlapping_names(text, missing, alternative):
    """Descriptive diagnostic only. Shared short alias inside a longer name actually uttered."""
    shorter = {x.casefold() for x in alternative["names"]}
    full = [x for x in missing["names"] if mentions(text, x)]
    return sorted({x for x in full if x.casefold() in shorter and any(
        len(y) > len(x) and mentions(y, x) for y in full)})


def logs(folder, seal, lock, frozen, payload):
    raw = (folder/"capture.json").read_bytes()
    record = json.loads(raw)
    if folder == PINNED:
        check(H.digest(raw) == seal["capture"], "original capture digest")
    check(datetime.fromisoformat(lock["created"]) <= datetime.fromisoformat(record["started"]) <=
          datetime.fromisoformat(record["sealed"]), "capture order")
    check(record["source"] == "i" and record["sourceDigest"] == lock["sourceDigest"] and
          record["modelDigest"] == lock["modelDigest"], "policy or model changed")
    check(record["primary"] == N and record["total"] == H.TOTAL and
          H.digest(H.canonical(payload)) == record["inputDigest"], "ordered masked replays")
    check(set(record["runs"]) == {f"{h}-{a}.csv" for h in HOSTS for a in ARMS}, "need all 12 runs")
    inventory = {w["id"]: {t["id"]: t["verbs"] for t in w["items"]} for w in payload["worlds"]}
    runs = {}
    for host in HOSTS:
        for arm in ARMS:
            file = f"{host}-{arm}.csv"
            entry = record["runs"][file]
            driver = frozen.driver(host, arm in ("pair", "intent"))
            check(entry["driver"] == H.digest(driver.encode()), f"driver {file}")
            contents = H.checked(folder/file, entry["sha256"])
            runs[host, arm] = H.read_log(contents, entry, inventory, payload["turns"], file)
    integrity = {"sealedCapture": folder == PINNED, "captureSHA256": H.digest(raw), "sealSHA256": SEAL,
                 "seal": seal, "protocolSHA256": lock["protocolDigest"], "capture": record,
                 "authorManifest": lock["data"]["SHA256SUMS"], "reviewerManifest": lock["judge"]["SHA256SUMS"]}
    return runs, integrity


def scorecard(cases, notes, review, projections, author, reviewer, answers):
    result = {"answersSHA256": H.digest(H.canonical(answers)),
              "author": H.score_key(cases, notes, author, answers),
              "reviewer": H.score_key(cases, notes, reviewer, answers),
              "withdrawals": H.withdrawals(cases, projections, answers)}
    clear = [(label, found[:3]) for label, found, row in zip(reviewer, answers, review) if row[3] == "clear"]
    result["reviewerClear"] = {
        "n": len(clear), "exact": sum(x == y for x, y in clear),
        "actions": sum(x[0] == "preview" for x, _ in clear),
        "previews": sum(y[0] == "preview" for _, y in clear),
        "correctPreviews": sum(x == y and y[0] == "preview" for x, y in clear),
        "falsePreviews": sum(x[0] != "preview" == y[0] for x, y in clear),
        "cancelled": sum(x[0] == y[0] == "cancel" for x, y in clear),
        "stops": sum(x[0] == "cancel" for x, _ in clear)}
    replay = result["withdrawals"]
    for issue in replay["explicitSubstitutions"]:
        detail = projections[issue["tick"]-N-1][3]
        issue["sharedAliases"] = detail["aliases"][issue["substitute"][2]]
    replay["substitutionsWithSharedAlias"] = sum(bool(x["sharedAliases"]) for x in replay["explicitSubstitutions"])
    return result


def comparisons(older, newer, old_card, new_card, author, reviewer, projections):
    before = {x["row"] for x in old_card["withdrawals"]["explicitSubstitutions"]}
    after = {x["row"] for x in new_card["withdrawals"]["explicitSubstitutions"]}
    return {"author": H.paired(author, older, newer), "reviewer": H.paired(reviewer, older, newer),
            "differences": H.divergence(older, newer),
            "substitutionRows": {"resolved": sorted(before-after), "new": sorted(after-before),
                                 "persisted": sorted(before & after)},
            "withdrawalTripleChanges": Counter(condition for (_, _, condition, _), x, y in
                                                zip(projections, older[N:], newer[N:], strict=True)
                                                if x[:3] != y[:3])}


def miss_ledger(cases, review, projections, traces):
    """Only fixed expectations have misses. Unlabeled movements stay in the withdrawal scorecards."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["tick", "row_1based", "world", "lang", "group", "utterance", "prior", "condition",
                     "removed", "author_full", "reviewer_full", "replay_check",
                     *[name+part for name in traces for part in ("_answer", "_reason", "_shared_alias")]])

    def answer(row):
        return "/".join(filter(None, row[:3]))

    for tick in range(1, H.TOTAL+1):
        i, removed, condition, detail = ((tick, "", "original", {}) if tick <= N else projections[tick-N-1])
        if condition in ("one_choice", "spatial_removed"):
            continue
        wid, lang, text, prior, *author, group = cases[i-1]
        primary, other = answer(author), answer(review[i-1])
        rows = [trace[tick-1] for trace in traces.values()]
        rule = primary if tick > N else ""
        if condition.startswith("missing_"):
            rule = "no_preview"
            failed = any(r[0] == "preview" for r in rows)
        else:
            failed = any(answer(r) != primary or (tick <= N and answer(r) != other) for r in rows)
        if failed:
            aliases = detail.get("aliases", {})
            writer.writerow([tick, i, wid, lang, group, text, prior, condition, removed, primary, other, rule,
                             *[v for r in rows for v in (answer(r), r[3], "|".join(aliases.get(r[2], [])))]])
    return output.getvalue().encode()


def analyze(folder, problem):
    seal, lock, frozen, payload, cases, review, notes, projections, evidence = problem
    runs, integrity = logs(folder, seal, lock, frozen, payload)
    author, reviewer = [tuple(x[4:7]) for x in cases], [tuple(x[:3]) for x in review]
    agreement = H.agreement(cases, notes, review, author, reviewer)
    agreement["disputed"] = [{"row": i, "judgment": review[i-1]} for i in agreement["disputedRows"]]
    clear = [a == b for a, b, row in zip(author, reviewer, review) if row[3] == "clear"]
    agreement["clearOnly"] = {"n": len(clear), "exact": sum(clear)}
    report = {"format": "gamecue.transferI.scores.1", "gates": lock["gates"], "integrity": integrity,
              "keyAgreement": agreement, "audit": evidence, "hosts": {}, "transcripts": {},
              "comparisons": {}, "endpointDifferences": {}}
    traces, cards = {}, report["transcripts"]
    shared = all(runs[host, arm][0] == runs[HOSTS[0], arm][0] for host in HOSTS for arm in ARMS)
    for host in HOSTS:
        group = report["hosts"][host] = {}
        for arm in ARMS:
            answers, elapsed = runs[host, arm]
            label = arm if shared else f"{host}-{arm}"
            name = next((k for k, v in traces.items() if answers == v), label)
            if name not in traces:
                traces[name] = answers
                cards[name] = scorecard(cases, notes, review, projections, author, reviewer, answers)
            card = cards[name]
            group[arm] = {"transcript": name, "microseconds": elapsed,
                          **H.gates(lock["gates"], card["author"], card["withdrawals"], elapsed)}
        for older, newer in (("default", "indexed"), ("default", "pair"), ("default", "intent"), ("pair", "intent")):
            name = f"{newer}_vs_{older}"
            if not shared:
                name = f"{host}-{name}"
            if name not in report["comparisons"]:
                first, last = [group[a]["transcript"] for a in (older, newer)]
                report["comparisons"][name] = comparisons(traces[first], traces[last], cards[first], cards[last],
                                                          author, reviewer, projections)
    for j, host in enumerate(HOSTS):
        for other in HOSTS[j+1:]:
            report["endpointDifferences"][f"{host} vs {other}"] = {
                a: H.divergence(runs[host, a][0], runs[other, a][0]) for a in ARMS}
    return report, miss_ledger(cases, review, projections, traces)


def chart(summary):
    """Original errors and explicit withdrawals use distinct denominators."""
    cards, gates = summary["transcripts"], summary["gates"]
    check(set(cards) == {"default", "pair", "intent"} and
          all(x["indexed"]["transcript"] == "default" for x in summary["hosts"].values()), "chart endpoints")
    series = [cards[name] for name in ("default", "pair", "intent")]
    first = [x["author"] for x in series]
    specs = [
        ("Inexact answers", N, [x["misses"] for x in first], N-gates["minimumExact"]),
        ("Missed actions", 144, [len(x["missedActionRows"]) for x in first], 144*(100-gates["actionRecallPct"])//100),
        ("Missed stops", 32, [len(x["missedStopRows"]) for x in first], 0),
        ("Premature stops", 224, [len(x["falseStopRows"]) for x in first], None),
        ("False previews", 112, [len(x["falsePreviewRows"]) for x in first], 0),
        ("Substitutions", 112, [len(x["withdrawals"]["explicitSubstitutions"]) for x in series], 0)]
    ink, rule = "#1e2d39", "#963920"
    colors = ["#566575", "#815616", "#006958"]
    columns = [617, 700, 780]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="888" height="430" viewBox="0 0 888 430" '
           'role="img" aria-labelledby="t d">',
           '<title id="t">Transfer I errors per host against the author key</title>',
           '<desc id="d">Fewer errors are better. Only substitutions use object removals. '
           'The limit is the maximum allowed count. Premature stops have no separate gate.</desc>',
           '<rect width="888" height="430" fill="#fcfbf7"/>']

    def text(x, y, value, fill=ink, size=14, weight=400, anchor="end"):
        svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="Segoe UI,Arial,sans-serif" '
                   f'font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')

    def line(x, y, x2, y2, stroke, width=1):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"/>')

    text(24, 34, "Transfer I   /   Errors per host", size=22, weight=600, anchor="start")
    text(864, 32, "Author key     ·     Lower is better", colors[0])
    text(24, 68, "Measure", anchor="start")
    text(207, 68, "Trials")
    for x, label, color in zip(columns, ("Default = indexed", "Pair", "Intent"), colors):
        text(x, 68, label, color, weight=600)
    text(864, 68, "Limit", rule, weight=600)
    for tick in range(0, 51, 10):
        x = 232 + tick*5
        line(x, 82, x, 369, "#d6dadb")
        text(x, 68, tick, colors[0], 12, anchor="middle")
    for j, (title, trials, values, limit) in enumerate(specs):
        y = 103 + j*46 + (13 if j == 5 else 0)
        text(24, y+5, title, anchor="start")
        text(207, y+5, trials, colors[0])
        for offset, x, color, value in zip((-9, 0, 9), columns, colors, values):
            check(value <= 50, "chart scale exceeded")
            if value:
                line(232, y+offset, 232+value*5, y+offset, color, 6)
            text(x, y+5, value, color, 16, 600)
        if limit is not None:
            line(232+5*limit, y-15, 232+5*limit, y+15, rule, 2)
        text(864, y+5, limit if limit is not None else "–", rule, 15, 600)
    line(24, 316, 864, 316, "#abb4b9")
    text(24, 394, "Only substitutions use a removed explicit target. The rows overlap. All policies chose the correct",
         colors[0], anchor="start")
    text(24, 414, "verb and target whenever they previewed a requested action in the full scene.", colors[0], anchor="start")
    return ("\n".join(svg)+"\n</svg>\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate pinned JSON, CSV and SVG")
    mode.add_argument("--check", action="store_true", help="verify pinned artifacts and any supplied replay")
    parser.add_argument("--capture", type=Path, metavar="DIR", help="score a full rerun, JSON to stdout")
    parser.add_argument("--model", type=Path, metavar="FILE", help="verify a regenerated speech.bin too")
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
    files = {"summary.json": H.formatted(summary), "misses.csv": ledger, "comparison.svg": chart(summary)}
    for name, data in files.items():
        if args.write:
            (HERE/name).write_bytes(data)
        else:
            check((HERE/name).read_bytes() == data, f"stale output {name}")
    if args.capture:
        for host in HOSTS:
            for arm in ARMS:
                def fingerprint(report):
                    card = report["hosts"][host][arm]["transcript"]
                    return report["transcripts"][card]["answersSHA256"]
                check(fingerprint(summary) == fingerprint(trial), f"changed behavior {host}-{arm}")
    passed = sum(x["intent"]["passed"] for x in summary["hosts"].values())
    print(f"I evidence {'written' if args.write else 'verified'} | intent passed all gates on {passed}/3 hosts")


if __name__ == "__main__":
    main()
