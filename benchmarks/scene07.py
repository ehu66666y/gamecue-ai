"""One offline Rain House pass per policy and host. Recompute the evidence with Python 3.11+."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import re
import shutil
import tempfile
from unittest.mock import patch

import adaptive
import cadence07
import grounded07
import interruptions07
import refinement
import unity07
from field import HERE, NAMES, PREVIEWS, ROOT, digest, put, read, require

DEST = HERE / "results/2026-12-14-scene"
WORK = ROOT / ".artifacts/scene07"
LOCKS = {
    "holdout07d": "e2990d9e2b7c8abd9eb599c179cb8d234d3c353a9d21a899e798ecabc72fe4c4",
    "holdout07f": "0d912ba52d800da17dbcddc114690385f443827ff95a6f1edb71626a821989bc",
    "interrupt07b": "71724d9439a67e8f4c43a8682533fbf895c9c7dbba4da8dce67617687c9d03c2",
}
BLIND = "48064656dbffb8b61a4dcc0b4f62a54a055b657bac3e65a040d05abba9064a5f"
GODOT = {"Godot_v4.8-stable_win64_console.exe": "ed6b4ff9746751385a42427bc2000307002a220d3672a9aed9c0fea44669527e",
         "Godot_v4.8-stable_win64.exe": "8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c"}
HOSTS = ("godot", "mono")
POLICIES = ("grounded", "scene")
ORDER = ("godot-grounded", "godot-scene", "mono-scene", "mono-grounded")
PANELS = ("turns", "interruptions")
DRIVERS = {"turns": "tests/cadence07.gd", "interruptions": "tests/interrupt07.gd"}
TRAINING = ("scene", "turn_roles")
PROJECT = b'''config_version=5
[application]
config/name="GameCue Scene replay"
[autoload]
GameCueAI="*res://addons/gamecue_ai/client.gd"
[rendering]
renderer/rendering_method="gl_compatibility"
'''

# Only these sources reach either host. In particular, a future package sample,
# extra runtime file, editor plugin, main menu or version string isn't an input.
ADDON = """actor_journal adaptive adaptive_review affordances bundle client control_checks grounded
interaction local_reader refined requests review_cache role_data role_signals rules scene_data
scene_turns scope side_dialogue smart_object spatial_choice specialists turn_guard turn_model"""
ROOM = """adaptive_session cabin_world companion_session grounded_session refined_session
responsive_session room_history room_turns scene_session scoped_session"""
DATA = "cabin phrasing relations side_dialogue turn_model"
RUNTIME = """Affordances Control ControlChecks ControlPanel GameAIClient GameBundle GameCue
GroundedTurns IntentMatcher InteractionSession Media MicroMotion Model MotionClips MotionPersonality
NativeBundleRuntime Prompts RoleData RoleSignals SceneData SceneIntent ScopedTurns Search SideDialogue"""
HARNESS = "adaptive cadence07 field grounded07 holdout07/build interruptions07 refinement scene07 scope07 unity07"
FIT = "role_rules scene_checks scene_compile scene_intent scene_policy scene_words turn_roles"


def paths(mode):
    yield from (f"benchmarks/{p}.py" for p in HARNESS.split())
    for panel in ("holdout07d",) if mode == "dev" else ("holdout07f", "interrupt07b"):
        yield f"benchmarks/{panel}/lock.json"
        yield f"benchmarks/{panel}/build.py"
    yield from (f"tools/gamecue_fit/{p}.py" for p in FIT.split())
    yield from (f"tools/gamecue_fit/data/{k}/{lang}.tsv" for k in TRAINING for lang in ("zh", "en"))
    yield from (f"godot/addons/gamecue_ai/{p}.gd" for p in ADDON.split())
    yield from (f"godot/demo/{p}.gd" for p in ROOM.split())
    yield from (f"godot/data/{p}.json" for p in DATA.split())
    yield from ("godot/" + p for p in DRIVERS.values())
    yield from (f"packages/com.lsm.gameai/Runtime/{p}.cs" for p in RUNTIME.split())
    yield unity07.RUNNER.relative_to(ROOT).as_posix()
    yield unity07.CATALOG.relative_to(ROOT).as_posix()


def dataset(mode):
    if mode == "dev":
        require(digest(HERE / "holdout07d/lock.json") == LOCKS["holdout07d"], "Changed development lock")
        probes, verify = unity07.dataset("dev")
        cases = interruptions07.DEV
    else:
        require(mode == "capture", "Invalid split")
        for panel in ("holdout07f", "interrupt07b"):
            require(digest(HERE / panel / "lock.json") == LOCKS[panel], "Changed lock for " + panel)
        from holdout07f import build as turns
        from interrupt07b import build as stops
        probes, verify = turns.probes(), turns.verified
        cases = stops.verified()
    batches = {"turns": probes, "interruptions": interruptions07.inputs(cases)}
    require(len(probes) == 320 and all(len(p) == 3 and p[0] in ("zh", "en")
            and p[1] and not set("\t\n\r").intersection(p[1]) and p[2] in ("cabin", "loft") for p in probes),
            "Invalid turn input")
    require(len(cases) == (8 if mode == "dev" else 176)
            and len(batches["interruptions"]) == (12 if mode == "dev" else 272), "Interruption quota drift")
    return batches, verify, cases


def overlap(mode, probes, cases):
    """One-based IDs. Also check colour and direction substitutions against both training corpora."""
    if mode == "dev":
        from holdout07d import build
    else:
        from holdout07f import build

    turns, stops = ([build.keys(q[1]) for q in panel] for panel in (probes, cases))
    require(all(len({q[0] for q in panel}) == len(panel) for panel in (turns, stops)), "Duplicate test strings")
    result = {}

    def compare(kind, index, left, right, entries):
        # Report masked-only hits separately from exact normalized matches.
        result[kind] = {"rows": entries, "turns": [], "interruptions": [],
                        "maskedTurns": [], "maskedInterruptions": []}
        for key, panel in zip(PANELS, (left, right), strict=True):
            for i, (exact, masked) in enumerate(panel, 1):
                if exact in index[0]:
                    result[kind][key].append(i)
                elif masked in index[1]:
                    result[kind]["masked" + key.title()].append(i)

    for kind in TRAINING:
        training = [build.keys(line.split("\t")[1]) for lang in ("zh", "en")
                    for line in (ROOT / f"tools/gamecue_fit/data/{kind}/{lang}.tsv").read_text("utf8").splitlines()]
        compare(kind, tuple(map(set, zip(*training))), turns, stops, len(training))
    if mode == "capture":
        # The turn builder already checks both forms against all earlier inputs.
        hashed = [tuple(sha256(key.encode()).hexdigest() for key in pair) for pair in stops]
        compare("prior", build.reference(), [], hashed, sum(n for n, _ in build.PRIOR.values()))
    shared = tuple(set(a) & set(b) for a, b in zip(zip(*turns), zip(*stops), strict=True))
    compare("otherPanel", shared, turns, stops, None)
    return result


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def driver(panel, policy):
    code = (ROOT / "godot" / DRIVERS[panel]).read_bytes()
    if panel == "turns":
        before = b"var host: RefCounted = Baseline.new() if legacy else Candidate.new()"
        after = (f'var host: RefCounted = preload("res://demo/{policy}_session.gd").new()\n'
                 '\tprint("GAMECUE_SESSION ", host.get_script().resource_path)').encode()
        require(code.count(before) == 1, "Turn driver changed")
        return code.replace(before, after)
    if policy == "scene":
        path = b"res://demo/grounded_session.gd"
        name = b'"scoped" if baseline else "grounded"'
        require(code.count(path) == code.count(name) == 1, "Interruption driver changed")
        code = code.replace(path, b"res://demo/scene_session.gd").replace(name, b'"scoped" if baseline else "scene"')
    return code


def protocol(mode, batches, cases, blind):
    return {
        "mode": mode, "hosts": list(HOSTS), "tier": "offline", "fpsCap": 60,
        "order": [f"{panel}/{name}" for panel in PANELS for name in ORDER],
        "probes": {k: {"trials": len(v), "unique": len(v) if k == "turns" else len(cases),
                       "sha256": sha256(encoded(v)).hexdigest()} for k, v in batches.items()},
        "files": {p: digest(ROOT / p) for p in sorted(paths(mode))},
        "projectSha256": sha256(PROJECT).hexdigest(), "godot": GODOT, "compilerFlags": unity07.FLAGS,
        "stagedDriverSha256": {f"{p}/{s}": sha256(driver(p, s)).hexdigest() for p in PANELS for s in POLICIES},
        "blindSha256": BLIND if blind else None, "overlap": overlap(mode, batches["turns"], cases),
        "columns": {"turns": {"godot": cadence07.COLUMNS, "mono": unity07.COLUMNS},
                    "interruptions": {"godot": interruptions07.BASE + interruptions07.EXTRA,
                                      "mono": interruptions07.BASE}},
        "scoring": "Synthetic bilingual turns, fixed order, one pass per host and policy. No pooling.",
        "clock": "Microseconds around Ask. Godot includes completion poll. Setup and validation are separate.",
        "runtime": "Godot 4.8 headless, Unity 2022.3 bundled Mono SDK. No Unity Editor, Player, IL2CPP or GGUF.",
        "interruptions": "Pending blue, plus the same withdrawals after confirmation. Only fresh red may settle.",
        "normalization": "NFKC, casefold, alphanumeric. Also mask colour/side. One-based IDs per unique panel.",
        "targets": {"accuracy": ">0.90", "actionAccuracy": ">=0.90", "cancelAccuracy": ">=0.98",
                    "wrongPreview": 0, "executed": 0, "timeout": 0, "p95Us": 1000,
                    "oldAccepted": 0, "oldEffect": 0, "interruptP95Us": 1000,
                    "interruptCancelAccuracy": ">=0.98"},
    }


def stage(work, meta):
    for path, seal in meta["files"].items():
        if path.startswith(("godot/", "packages/", "tests/")):
            target = work / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)
            require(digest(target) == seal, "Staged input changed: " + path)
    (work / "godot/project.godot").write_bytes(PROJECT)


def godot(engine, work, panel, policy, probes, meta):
    dest = work / panel / policy
    room = dest / "room"
    shutil.copytree(work / "godot", room)
    test = room / DRIVERS[panel]
    test.write_bytes(driver(panel, policy))
    require(digest(test) == meta["stagedDriverSha256"][f"{panel}/{policy}"], "Staged driver changed")
    env = grounded07.environment(str(dest), probes)
    args = ["--max-fps", "60", "--script", "res://" + DRIVERS[panel]]
    log = adaptive.launch(engine, room, env, args)
    turn = panel == "turns"
    if turn:
        require([s for s in log.splitlines() if s.startswith("GAMECUE_SESSION ")] ==
                [f"GAMECUE_SESSION res://demo/{policy}_session.gd"], "Wrong Godot session")
    marker = "GAMECUE_ADAPTIVE " if turn else "GAMECUE_INTERRUPTS "
    require(log.count(marker) == 1, "Missing or repeated Godot record")
    raw = json.loads(log.split(marker)[1].splitlines()[0])
    return dict(raw, adapter=policy) if turn else raw


def observations(panel, name, raw, batch):
    host, policy = name.split("-")
    if panel == "interruptions":
        rows = interruptions07.observations(name, raw, batch)
        # A still-running Mono ticket can retain a target without CanConfirm.
        # It must remain visible as a failure, never be rejected as bad input.
        require(all(not r[3] or r[2] and r[0] != "cancel" for r in rows),
                "Inconsistent interruption preview")
        return rows
    if host == "godot":
        return grounded07.observations("offline-" + policy, raw, len(batch))
    return unity07.observations(raw, policy + "-1", len(batch))


def record(mode, folder, editor, engine, blind):
    require(not folder.exists(), "Choose a new evidence directory")
    require(mode == "capture" or folder.is_relative_to((ROOT / ".artifacts").resolve()),
            "Use a new --out directory in .artifacts for development")
    require(mode == "capture" or blind is None, "No blind review for development")
    engine = engine.resolve(strict=True)
    require(engine.name == next(iter(GODOT)) and all(digest(engine.with_name(k)) == v for k, v in GODOT.items()),
            "Expected the pinned Godot 4.8 console launcher and engine")
    WORK.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=WORK))
    batches, _, cases = dataset(mode)
    meta = protocol(mode, batches, cases, bool(blind))
    stage(work, meta)
    # Reuse the published compiler, runner and TSV reader verbatim. Only their
    # filesystem roots change. The isolated Runtime contains the manifest above.
    staged = {k: work / getattr(unity07, k).relative_to(ROOT) for k in ("PACKAGE", "RUNNER", "CATALOG")}
    with patch.multiple(unity07, ROOT=work, **staged):
        mono, exe, meta["environment"] = unity07.compile_runner(editor, work)
        folder.mkdir(parents=True, exist_ok=False)
        put(folder / "metadata.json", meta)
        for item in meta["order"]:
            panel, name = item.split("/")
            host, policy = name.split("-")
            batch = batches[panel]
            if host == "godot":
                raw = godot(engine, work, panel, policy, batch, meta)
            elif panel == "turns":
                raw = unity07.run_one(mono, exe, policy + "-1", batch)
            else:
                raw = interruptions07.managed(mono, exe, policy, batch)
            path = folder / (item + ".json")
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as stream:
                stream.write(encoded(raw) + b"\n")
            observations(panel, name, raw, batch)
            print("Recorded", item, len(batch), flush=True)
    if blind:
        require(digest(blind) == BLIND, "Unexpected blind review SHA-256")
        with (folder / "blind.json").open("xb") as stream:
            stream.write(blind.read_bytes())
    put(folder / "summary.json", summarize(folder))


def audit_blind(folder, cases, parts):
    path = folder / "blind.json"
    require(digest(path) == BLIND, "Changed blind review")
    rows = json.loads(path.read_bytes())
    require(isinstance(rows, list) and len(rows) == len(cases)
            and all(isinstance(r, list) and len(r) == 2 and isinstance(r[0], str)
            and r[0] in NAMES and type(r[1]) is bool for r in rows),
            "Expected 320 pairs of a standard label and an ambiguity flag")
    agree = [i for i, (r, c) in enumerate(zip(rows, cases, strict=True)) if r[0] == c[2]]
    flagged = [i for i, r in enumerate(rows) if r[1]]
    clear = [i for i in agree if not rows[i][1]]
    parts["reviewAgreedClear"] = clear
    parts["reviewOther"] = [i for i in parts["all"] if i not in clear]
    return {"n": len(rows), "agree": len(agree), "flagged": len(flagged), "agreedClear": len(clear),
            "disagreementRows": [i + 1 for i in parts["all"] if i not in agree],
            "flaggedRows": [i + 1 for i in flagged]}


def turns_score(rows, cases, parts):
    report = {key: unity07.measures([rows[i] for i in ids], [cases[i][2] for i in ids])
              for key, ids in parts.items() if ids}
    total = report["all"]
    total["falsePreviewRate"] = total["falsePreview"] / report["non_action"]["n"]
    total["wrongTargetRate"] = total["wrongTarget"] / report["action"]["n"]
    wrong = [i for i in parts["all"] if rows[i][0] != cases[i][2]]
    report["errors"] = {"rows": [i + 1 for i in wrong],
                        "confusion": dict(sorted(Counter(f"{cases[i][2]} -> {rows[i][0]}" for i in wrong).items()))}
    return report


def interruption_score(rows, cases, repeats):
    report = interruptions07.score(rows, cases)
    n = len(cases)
    # Each cancellation produces two trials, only the first is a pending ticket.
    origin = list(range(n)) + [i for i, c in enumerate(cases) if c[2] == "cancel"]
    groups = [q[2] for q in cases] + ["walking"] * (len(rows) - n)
    failed = set(report["all"]["failedRows"])
    report["pending"] = {}
    for key, group in report.items():
        ids = [i for i, g in enumerate(groups) if key == g or key == "all" or key == "pending" and i < n]
        if key == "pending":
            group.update(n=n, passed=sum(i + 1 not in failed for i in ids),
                         oldAccepted=sum(r[5] for r in rows[:n]), oldEffect=sum(r[6] for r in rows[:n]),
                         wallUs=adaptive.timing(rows[:n], 4))
        group["oldAcceptedRate"] = group["oldAccepted"] / group["n"]
        group["oldEffectRate"] = group["oldEffect"] / group["n"]
        if repeats:
            clean = [i for i in ids if origin[i] + 1 not in repeats]
            group["unseen"] = {"n": len(clean), "passed": sum(i + 1 not in failed for i in clean),
                               "explicitCancel": sum(rows[i][0] == "cancel" for i in clean),
                               "oldAccepted": sum(rows[i][5] for i in clean),
                               "oldEffect": sum(rows[i][6] for i in clean)}
    return report


def pair(a, b, cases, ids):
    stats = unity07.paired(a, b, cases, ids)
    n = stats["gained"] + stats["lost"]
    small = min(stats["gained"], stats["lost"])
    stats["exactPUnadjusted"] = min(1.0, 2 * sum(comb(n, j) for j in range(small + 1)) / (1 << n))
    return stats


def failures(turns, stops):
    total = turns["all"]
    conditions = {
        "accuracy": total["accuracy"] > 0.90,
        "actionAccuracy": turns["action"]["accuracy"] >= 0.90,
        "cancelAccuracy": turns["cancel"]["accuracy"] >= 0.98,
        "wrongPreview": total["wrongPreview"] == 0,
        "executed": total["executed"] == 0,
        "timeout": total["timeout"] == 0,
        "p95Us": total["wallUs"]["p95"] <= 1000,
        "interruptP95Us": stops["all"]["wallUs"]["p95"] <= 1000,
        "oldAccepted": stops["all"]["oldAccepted"] == 0,
        "oldEffect": stops["all"]["oldEffect"] == 0,
        "interruptCancelAccuracy": all(stops[k]["explicitCancel"] / stops[k]["n"] >= 0.98
                                       for k in ("cancel", "walking")),
    }
    return [k for k, ok in conditions.items() if not ok]


def summarize(folder, archive=None):
    if archive is not None:
        require(digest(folder / "summary.json") == archive, "Archived summary SHA-256 mismatch")
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    require(mode == "capture" or folder.is_relative_to((ROOT / ".artifacts").resolve()), "Wrong split destination")
    batches, verify, cases = dataset(mode)
    blind = meta["blindSha256"] is not None
    require(blind == (folder / "blind.json").exists() and (not blind or mode == "capture"), "Review drift")
    if archive is None:
        expected = protocol(mode, batches, cases, blind)
        drift = [k for k, v in expected["files"].items() if meta["files"].get(k) != v]
        require(not drift, "Changed source files: " + ", ".join(drift))
        require(encoded({k: v for k, v in meta.items() if k != "environment"}) == encoded(expected),
                "Protocol, split, model or replay source changed")
    else:
        # The published summary digest pins metadata, including the historical
        # source hashes and training overlap. Never substitute today's code.
        require(meta["godot"] == GODOT and meta["blindSha256"] == (BLIND if blind else None)
                and all(meta["probes"][k]["sha256"] == sha256(encoded(v)).hexdigest()
                        for k, v in batches.items()), "Changed archived protocol")
    runtime = meta["environment"]
    require(set(runtime["sha256"]) == {"Unity.exe", "mono.exe", "csc.dll", "LSM.GameAI.dll", "RoleReplay.exe"}
            and "Mono" in runtime["mono"] and all(re.fullmatch("[a-f0-9]{64}", v)
                                                  for v in runtime["sha256"].values()), "Runtime metadata")
    rows, raw = {}, {}
    for panel in PANELS:
        for name in ORDER:
            path = folder / panel / (name + ".json")
            data = read(path)
            rows[panel, name] = observations(panel, name, data, batches[panel])
            raw[panel, name] = {**{k: v for k, v in data.items() if k != "rows"}, "sha256": digest(path)}
    # No scoring, filtering or review before all eight recordings are present.
    answers, groups = verify()
    parts = unity07.subsets(answers, groups, batches["turns"])
    parts["non_action"] = [i for i in parts["all"] if answers[i][2] not in PREVIEWS]
    parts["non_action_except_cancel"] = [i for i in parts["non_action"] if answers[i][2] != "cancel"]
    parts["singleAction"] = [i for i in parts["action"] if not groups[i]["compound"]]
    parts["compoundAction"] = [i for i in parts["action"] if groups[i]["compound"]]
    require([len(parts[k]) for k in ("all", "action", "cancel", "compound", "review_probe")] ==
            [320, 160, 64, 96, 64], "Unexpected quotas")
    repeated = {p: {i for entry in meta["overlap"].values() for i in entry[p] + entry["masked" + p.title()]}
                for p in PANELS}
    if repeated["turns"]:
        parts["unseen"] = [i for i in parts["all"] if i + 1 not in repeated["turns"]]
    result = {"mode": mode, "metadataSha256": digest(folder / "metadata.json"),
              "blind": audit_blind(folder, answers, parts) if blind else None,
              "turns": {}, "interruptions": {}, "paired": {}, "hostDifferences": {}, "missedTargets": {}}
    for name in ORDER:
        turns = turns_score(rows["turns", name], answers, parts)
        stops = interruption_score(rows["interruptions", name], cases, repeated["interruptions"])
        result["turns"][name] = turns | raw["turns", name]
        result["interruptions"][name] = stops | raw["interruptions", name]
        result["missedTargets"][name] = failures(turns, stops)
    for host in HOSTS:
        a, b = (rows["turns", host + "-" + policy] for policy in POLICIES)
        result["paired"][host] = {k: pair(a, b, answers, ids) for k, ids in parts.items() if ids}
    for policy in POLICIES:
        a, b = (rows["turns", host + "-" + policy] for host in HOSTS)
        result["hostDifferences"][policy] = [i + 1 for i, (x, y) in enumerate(zip(a, b, strict=True)) if x[0] != y[0]]
    return result


def check(folder, strict=False, archive=None):
    summary = summarize(folder, archive)
    require(encoded(summary) == encoded(read(folder / "summary.json")), "Raw evidence and summary disagree")
    print("Verified", summary["mode"], "archive" if archive else "against current sources")
    print("summary.json SHA-256", digest(folder / "summary.json"))
    if summary["blind"]:
        b = summary["blind"]
        print("Blind review", b["agree"], "agree,", b["flagged"], "flagged,", b["agreedClear"], "agreed and clear")
    for name in ORDER:
        t, s = summary["turns"][name], summary["interruptions"][name]
        a = t["all"]
        print(name, *(f"{k}={t[k]['correct']}/{t[k]['n']}" for k in ("all", "action", "cancel")),
              f"falsePreview={a['falsePreview']}/{t['non_action']['n']}", "wrongTarget", a["wrongTarget"],
              "effects", a["executed"], "p95 us", a["wallUs"]["p95"])
        goals = ("cancel", "walking", "neutral", "switch")
        print("  interruptions", *(f"{k}={s[k]['passed']}/{s[k]['n']}" for k in goals),
              "old accepted/effect", s["all"]["oldAccepted"], s["all"]["oldEffect"],
              "p95 us", s["all"]["wallUs"]["p95"], "misses", ",".join(summary["missedTargets"][name]) or "-")
        if "unseen" in t:
            print(f"  OVERLAP. Unseen turns {t['unseen']['correct']}/{t['unseen']['n']}. See metadata.")
        if "unseen" in s["all"]:
            pending, running = s["pending"]["unseen"], s["walking"]["unseen"]
            print(f"  OVERLAP. Unseen interruptions {pending['passed']}/{pending['n']} pending, "
                  f"{running['passed']}/{running['n']} running. See metadata.")
    missed = {key for host in HOSTS for key in summary["missedTargets"][host + "-scene"]}
    require(not strict or not missed, "Scene missed targets: " + str(sorted(missed)))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path, help="Fresh recording folder or existing evidence to verify")
    parser.add_argument("--engine", type=Path, default=refinement.ENGINE)
    parser.add_argument("--editor", type=Path, help="Existing Unity 2022.3 Windows editor executable")
    parser.add_argument("--blind", type=Path, help="Optional frozen blind review, copied after recording")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Verify historical evidence after source changes")
    parser.add_argument("--require-targets", action="store_true", help="Also fail on missed Scene thresholds")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode != "capture" and args.blind:
        parser.error("--blind is only used with --capture")
    if args.mode != "check":
        if args.archive or not args.editor or (args.mode == "dev" and not args.out):
            parser.error("Recording requires --editor, development requires --out, --archive is check-only")
        record(args.mode, target, args.editor, args.engine, args.blind)
    check(target, args.require_targets, args.archive)
