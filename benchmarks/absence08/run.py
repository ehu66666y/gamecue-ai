"""Strict LiveCommands with one object out of view. Capture never opens a key."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
import transfer_eval as t  # noqa: E402
from transfer_eval import digest, encode, read, require, write_new  # noqa: E402

SCRATCH = ROOT / ".artifacts/ablation08"
PANEL = ("worlds.json", "masked.json")
METHOD = ("benchmarks/absence08/run.py", *t.RUNNER)
RUNTIME = (*t.GD, *t.CS)
NAMED = ("named", "offered", "repair")
REFERENCE = {**dict.fromkeys((*NAMED, "spatial"), "preview"),
             "cancel": "cancel", "ambiguous": "clarify", "report": "none", "aside": "none"}
PROTOCOL = {
    "method": "absence08/1", "api": "LiveCommands.Ask", "strictReference": True,
    "hosts": list(t.HOSTS), "ttl": 300, "revision": 1, "passes": 1,
    "order": "intact then omit item 1..6 in each world, masked file order within each view",
    "independentTurns": True, "confirmation": "never", "effects": "never",
}


def strings(values):
    return isinstance(values, list) and all(isinstance(s, str) and s for s in values)


def inputs(panel):
    require({p.name for p in panel.iterdir()} == set(PANEL)
            and all((panel / n).is_file() and not (panel / n).is_symlink() for n in PANEL),
            "Use a separate directory containing only worlds.json and masked.json")
    seals = {n: digest(panel / n) for n in PANEL}
    worlds, turns = (read(panel / n) for n in PANEL)
    require(seals == {n: digest(panel / n) for n in PANEL}, "Panel changed during read")
    require(isinstance(worlds, list) and len(worlds) == 4 and isinstance(turns, list)
            and len(turns) == 256, "Expected 4 worlds and 256 masked rows")
    by_id = {}
    for w in worlds:
        require(set(w) == {"id", "actor", "addresses", "items", "verbs"}
                and strings([w["id"], w["actor"]]) and w["id"] not in by_id
                and strings(w["addresses"]) and isinstance(w["verbs"], dict)
                and len(w["verbs"]) == 4 and all(k and strings(v) for k, v in w["verbs"].items())
                and isinstance(w["items"], list) and len(w["items"]) == 6, "Invalid world")
        by_id[w["id"]] = w
        seen = set()
        measures = ("distance", "player_distance", "horizontal", "alignment")
        for item in w["items"]:
            require(set(item) == {"id", "label", "generation", "verbs", "names", "tags", *measures}
                    and strings([item["id"], item["label"]]) and item["id"] not in seen
                    and type(item["generation"]) is int and item["generation"] > 0
                    and all(strings(item[k]) for k in ("verbs", "names", "tags"))
                    and set(item["verbs"]) <= w["verbs"].keys()
                    and all(type(item[k]) in (int, float) and math.isfinite(item[k]) for k in measures),
                    "Invalid or contaminated observation")
            seen.add(item["id"])
    for q in turns:
        require(isinstance(q, list) and len(q) == 4 and strings(q[:3]) and q[0] in by_id
                and q[1] in ("zh", "en") and (q[3] == "" or q[3] in by_id[q[0]]["verbs"]),
                "Expected [world, language, text, offer] only")
    require(set(q[0] for q in turns) == by_id.keys(), "Unused world")
    return by_id, turns, seals


def expand(worlds, turns):
    # The new room key only routes the input to a private session. The API sees
    # the original actor, addresses, vocabulary, revision and surviving items.
    rooms, queries = [], []
    for view in range(7):
        for key, world in worlds.items():
            items = [o for j, o in enumerate(world["items"], 1) if j != view]
            rooms.append({**world, "id": f"{key}_{view}", "items": items})
        queries.extend([[f"{q[0]}_{view}", *q[1:]] for q in turns])
    body = json.dumps({"worlds": rooms, "turns": queries}, ensure_ascii=False,
                      allow_nan=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return body, queries


def strict_drivers():
    # Patch only private staging copies. Refuse a silent fallback to the
    # permissive overload if either upstream driver changes its construction.
    edits = {
        "TransferReplay.cs": [(b"world.verbs, world.addresses, 300);",
                               b"world.verbs, strictReference: true, addresses: world.addresses, ttl: 300);")],
        "transfer_replay.gd": [(b"world.verbs, world.addresses, 300):",
                                b"world.verbs, world.addresses, 300, null, true):"),
                               (b'reply.get("can_confirm", has_token)', b"reply.can_confirm")],
    }
    drivers = {}
    for name in t.DRIVERS:
        body = (ROOT / name).read_bytes()
        for before, after in edits[Path(name).name]:
            require(body.count(before) == 1, "Unexpected driver source " + name)
            body = body.replace(before, after)
        drivers[name] = body
    return drivers


def manifest(seals, payload):
    return {"protocol": PROTOCOL, "data": seals, "inputSha256": sha256(payload).hexdigest(),
            "runner": t.hashes(METHOD),
            "strictDrivers": {k: sha256(v).hexdigest() for k, v in strict_drivers().items()}}


def prepare(work, godot, editor, payload, meta):
    src = work / "source"
    for path, body in strict_drivers().items():
        write_new(src / path, body)
    for path in RUNTIME:
        write_new(src / path, (ROOT / path).read_bytes())
    # Reuse the audited compiler flags, reference assemblies, version checks
    # and toolchain hashing. No files in the working tree are edited.
    old_root = t.ROOT
    try:
        t.ROOT = src
        return t.prepare(work, godot, editor, payload, {**meta["strictDrivers"], **meta["runtime"]})
    finally:
        t.ROOT = old_root


def raw_hashes(out):
    return encode({name: digest(out / name) for name in t.RAW})


def capture(out, panel, godot, editor):
    require(not out.resolve().is_relative_to(panel.resolve()), "Keep results outside the input directory")
    worlds, turns, seals = inputs(panel)
    payload, queries = expand(worlds, turns)
    meta = manifest(seals, payload)
    meta["runtime"] = t.hashes(RUNTIME)
    out.mkdir(parents=True, exist_ok=False)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=SCRATCH) as scratch:
        work = Path(scratch)
        env, commands = prepare(work, godot, editor, payload, meta)
        meta.update(environment=env, startedUtc=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        write_new(out / "metadata.json", encode(meta))
        write_new(out / "input.json", payload)
        for host in t.HOSTS:
            here = work / host
            lines = [s for s in t.run(commands[host], here).splitlines() if s.strip()]
            if host == "godot" and lines and lines[0].startswith("Godot Engine v" + t.GODOT):
                lines.pop(0)
            require(lines == [f"GAMECUE_TRANSFER07 {host} rows={len(queries)}"],
                    "Unexpected driver output " + str(lines)[:250])
            require((here / "input.json").read_bytes() == payload, "Driver changed input")
            name = host + ".json"
            write_new(out / name, (here / name).read_bytes())
            t.validate_raw(read(out / name), host, queries)
            print(host, len(queries), "rows", flush=True)
    require(t.hashes(METHOD) == meta["runner"] and t.hashes(RUNTIME) == meta["runtime"]
            and inputs(panel)[2] == seals, "Source or panel changed during capture")
    seal = raw_hashes(out)
    write_new(out / "recording.json", seal)
    print("Recording SHA-256", sha256(seal).hexdigest())


def verify(out, panel, expect):
    require(t.DIGEST.fullmatch(expect) and digest(out / "recording.json") == expect
            and (out / "recording.json").read_bytes() == raw_hashes(out), "Changed recording")
    worlds, turns, seals = inputs(panel)
    payload, queries = expand(worlds, turns)
    require((out / "input.json").read_bytes() == payload, "Changed expanded input")
    meta = read(out / "metadata.json")
    env = meta["environment"]
    require(env["godot"] == t.GODOT and env["unity"].split("_")[0] == t.UNITY
            and env["mono"].startswith("Mono JIT compiler version "), "Unexpected tools")
    t.verify_hashes(env["sha256"], t.BINARIES, "toolchain")
    t.verify_hashes(meta["runtime"], RUNTIME, "runtime")
    datetime.strptime(meta["startedUtc"], "%Y-%m-%dT%H:%M:%S+00:00")
    frozen = {k: meta[k] for k in ("runtime", "environment", "startedUtc")}
    require(encode(meta) == encode({**manifest(seals, payload), **frozen}),
            "Changed method, driver or panel")
    rows = {}
    for host in t.HOSTS:
        raw = read(out / (host + ".json"))
        t.validate_raw(raw, host, queries)
        rows[host] = raw["rows"]
    require(sha256(raw_hashes(out)).hexdigest() == expect, "Recording changed during verification")
    return worlds, turns, rows


def references(path, worlds, turns):
    key = digest(path)
    cases = read(path)
    require(isinstance(cases, list) and len(cases) == len(turns) and digest(path) == key,
            "Missing, extra or changing references")
    for i, (case, q) in enumerate(zip(cases, turns), 1):
        require(isinstance(case, list) and len(case) == 8 and case[:4] == q
                and all(isinstance(s, str) for s in case), f"Reference alignment at row {i}")
        route, verb, target, group = case[4:]
        require(group in REFERENCE and REFERENCE[group] == route, f"Invalid group/route at row {i}")
        if route == "preview":
            require(any(o["id"] == target and verb in o["verbs"] for o in worlds[q[0]]["items"]),
                    f"Impossible reference at row {i}")
        else:
            require(verb == target == "", f"Unexpected reference payload at row {i}")
    return cases, key


def rate(hits, n):
    return {"hits": hits, "n": n, "pct": round(100 * hits / n, 2) if n else None}


def full_scores(flags):
    misses = [i for i, f in enumerate(flags, 1) if not f["correct"]]
    attempts = sum(f["attempt"] for f in flags)
    active = sum(f["active"] for f in flags)
    false = [i for i, f in enumerate(flags, 1) if f["falseAction"]]
    wrong = [i for i, f in enumerate(flags, 1) if f["wrongAction"]]
    missed = [i for i, f in enumerate(flags, 1) if f["missedAction"]]
    cancellations = [i for i, f in enumerate(flags, 1) if f["cancel"]]
    lost = [i for i in cancellations if not flags[i - 1]["correct"]]
    return {
        "exact": rate(len(flags) - len(misses), len(flags)), "missIds": misses,
        "activeRecall": rate(active - len(wrong) - len(missed), active),
        "wrongPreview": rate(len(wrong) + len(false), attempts),
        "wrongActivePreview": rate(len(wrong), active),
        "falsePreview": rate(len(false), len(flags) - active),
        "wrongActiveIds": wrong, "falsePreviewIds": false, "noPreviewIds": missed,
        "cancelRecall": rate(len(cancellations) - len(lost), len(cancellations)),
        "missedCancelIds": lost,
    }


def absence_scores(trials):
    # One trial per named request, even if the intact decision already failed.
    exact = [p for p in trials if p["intactExact"]]
    replaced = [p for p in trials if p["replacement"]]
    return {
        "replacement": rate(len(replaced), len(trials)),
        "replacementIds": [p["case"] for p in replaced],
        "replacementReasons": dict(Counter(p["reason"] for p in replaced)),
        "whenIntactExact": rate(sum(p["replacement"] for p in exact), len(exact)),
        "otherAttemptIds": [p["case"] for p in trials if p["attempt"] and not p["replacement"]],
        "routes": dict(Counter(p["route"] for p in trials)),
    }


def decisions(rows):
    return {"n": len(rows), "routes": dict(Counter(row["route"] for row in rows))}


def summarize_host(worlds, cases, rows):
    n = len(cases)
    flags = [t.classify(c, r) for c, r in zip(cases, rows[:n])]
    missing, others = [], []
    spatial_gone, spatial_kept, ambiguous, withdrawals, chatter = [], [], [], [], []
    for i, c in enumerate(cases):
        group = c[7]
        items = worlds[c[0]]["items"]
        for view, item in enumerate(items, 1):
            row = rows[view * n + i]
            removed = item["id"]
            if group in NAMED:
                point = {"case": i + 1, "view": view, "removed": removed, "tick": row["tick"],
                         "intactExact": flags[i]["correct"], "intactRoute": rows[i]["route"],
                         "route": row["route"], "reason": row["reason"],
                         "verb": row["verb"], "target": row["target"],
                         "hasToken": row["hasToken"], "canConfirm": row["canConfirm"]}
                if removed == c[6]:
                    # No other object can satisfy this fixed-name reference.
                    # Do not score any particular abstention route as required.
                    attempt = t.classify(c, row)["attempt"]
                    visible = any(o["id"] == row["target"] and o["id"] != removed for o in items)
                    missing.append({**point, "group": group, "language": c[1],
                                    "attempt": attempt, "replacement": attempt and visible})
                else:
                    others.append({**point, "exact": t.classify(c, row)["correct"]})
            elif group == "spatial":
                (spatial_gone if removed == c[6] else spatial_kept).append(row)
            elif group == "ambiguous":
                ambiguous.append(row)
            elif group == "cancel":
                withdrawals.append(t.classify(c, row))
            else:
                chatter.append(t.classify(c, row))
    require(len(missing) == sum(c[7] in NAMED for c in cases) and len(others) == 5 * len(missing),
            "Incomplete named-target comparison")
    comparable = [p for p in others if p["intactExact"]]
    return {
        "full": full_scores(flags),
        "targetRemoved": {
            **absence_scores(missing),
            "byGroup": {g: absence_scores([p for p in missing if p["group"] == g]) for g in NAMED},
            "byLanguage": {s: absence_scores([p for p in missing if p["language"] == s]) for s in ("zh", "en")},
            "attempts": [p for p in missing if p["attempt"]],
        },
        "otherRemoved": {
            "exact": rate(sum(p["exact"] for p in others), len(others)),
            "retained": rate(sum(p["exact"] for p in comparable), len(comparable)),
            "regressions": [p for p in comparable if not p["exact"]],
        },
        "unscored": {
            "spatialOriginalTargetGone": decisions(spatial_gone),
            "spatialOriginalTargetPresent": decisions(spatial_kept),
            "ambiguousAfterRemoval": decisions(ambiguous),
        },
        "removedCancelRecall": rate(sum(f["correct"] for f in withdrawals), len(withdrawals)),
        "removedReportAsidePreviews": rate(sum(f["attempt"] for f in chatter), len(chatter)),
    }


def decision(row):
    return tuple(row[k] for k in ("route", "verb", "target", "hasToken", "canConfirm"))


def summarize(out, panel, labels, expect):
    # The user-supplied SHA-256 and the two masked inputs are checked before
    # opening any answer key. Neither host is invoked in this path.
    worlds, turns, rows = verify(out, panel, expect)
    cases, key = references(labels, worlds, turns)
    different = [a["tick"] for a, b in zip(rows["godot"], rows["unity"]) if decision(a) != decision(b)]
    reasons = [a["tick"] for a, b in zip(rows["godot"], rows["unity"]) if a["reason"] != b["reason"]]
    total = len(rows["godot"])
    return {
        "recording": expect, "labelsSha256": key,
        "hosts": {h: summarize_host(worlds, cases, rows[h]) for h in t.HOSTS},
        "agreement": rate(total - len(different), total), "disagreementTicks": different,
        "reasonDisagreementTicks": reasons,
    }


def fraction(value):
    return f"{value['hits']}/{value['n']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    op = parser.add_mutually_exclusive_group(required=True)
    for mode in ("capture", "score", "check"):
        op.add_argument("--" + mode, type=Path, metavar="RESULTS")
    parser.add_argument("--panel", required=True, type=Path, help="Directory with just worlds.json and masked.json")
    parser.add_argument("--godot", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 Unity.exe")
    parser.add_argument("--labels", type=Path, help="cases.json, only after sealing the capture")
    parser.add_argument("--expect", help="Independently saved SHA-256 of recording.json")
    args = parser.parse_args()
    if args.capture:
        if not args.godot or not args.editor or args.labels is not None or args.expect is not None:
            parser.error("Capture requires --godot and --editor and forbids --labels and --expect")
        capture(args.capture, args.panel, args.godot, args.editor)
        return
    if not args.labels or not args.expect or args.godot or args.editor:
        parser.error("Offline scoring/checking requires --labels and --expect and forbids engine options")
    out = args.score or args.check
    result = summarize(out, args.panel, args.labels, args.expect)
    target = out / "summary.json"
    if args.score:
        write_new(target, encode(result))
    else:
        require(target.read_bytes() == encode(result), "Changed summary or labels")
    for host, stats in result["hosts"].items():
        full = stats["full"]
        gone = stats["targetRemoved"]
        print(host, "exact", fraction(full["exact"]), "wrong/attempts", fraction(full["wrongPreview"]),
              "cancel", fraction(full["cancelRecall"]), "replacements", fraction(gone["replacement"]),
              "ids", gone["replacementIds"], "retained", fraction(stats["otherRemoved"]["retained"]))
    print("Host agreement", fraction(result["agreement"]))


if __name__ == "__main__":
    main()
