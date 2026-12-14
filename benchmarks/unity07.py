"""Rain House offline replay on Unity's bundled Mono. Does not launch Unity or exercise Play, Player or IL2CPP."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time

from field import ASIDES, HERE, NAMES, PREVIEWS, ROOT, digest, latency, put, read, require

DEST = HERE / "results/2026-12-14-grounded/unity"
BUILD = ROOT / ".artifacts/unity07"
PACKAGE = ROOT / "packages/com.lsm.gameai"
RUNNER = ROOT / "tests/unity/RoleReplay.cs"
CATALOG = PACKAGE / "Components/Dialogue.json"
POLICIES = ("scoped", "grounded")
REPEATS = 3
ORDER = [f"{p}-{i}" for i in range(1, REPEATS + 1) for p in (POLICIES if i % 2 else POLICIES[::-1])]
COLUMNS = ["actual", "wallUs", "route", "dispatched", "retained", "executed", "reason",
           "verb", "target", "canConfirm", "fact", "hasReply"]
TARGETS = {"red": ("bring", "red"), "blue": ("bring", "blue"), "door": ("visit", "exit"),
           "stove": ("light", "wood")}
FLAGS = ["-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+", "-optimize+", "-deterministic+",
         "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN"]


def dataset(mode):
    if mode == "dev":
        # Public regression set only. Do not even import the new evaluation module.
        folder = HERE / "holdout07d"
        lock = read(folder / "lock.json")
        for name in ("accepted.json", "groups.json"):
            require(digest(folder / name) == lock["sha256"][name], "Changed development input: " + name)
        cases = read(folder / "accepted.json")
        return [[lang, line, layout] for lang, line, _, layout in cases], lambda: (cases, read(folder / "groups.json"))
    require(mode == "capture", "Unknown data split")
    from holdout07e import build
    return build.probes(), build.verified


def protocol(mode, probes):
    require(len(probes) == 320 and all(len(q) == 3 and q[0] in ("zh", "en") and q[2] in ("cabin", "loft")
            and isinstance(q[1], str) and q[1] and not any(c in q[1] for c in "\t\r\n") for q in probes),
            "Expected 320 unlabelled language/text/layout triples")
    data = HERE / ("holdout07d" if mode == "dev" else "holdout07e")
    files = [HERE / "unity07.py", HERE / "field.py", RUNNER, CATALOG, data / "build.py", data / "lock.json",
             PACKAGE / "Components/GameCueCompanion.cs", *sorted((PACKAGE / "Runtime").rglob("*.cs"))]
    payload = json.dumps(probes, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    return {"mode": mode, "samples": len(probes), "probesSha256": hashlib.sha256(payload).hexdigest(),
            "order": ORDER, "columns": COLUMNS, "flags": FLAGS,
            "files": {path.relative_to(ROOT).as_posix(): digest(path) for path in files},
            "runtime": "Unity Windows Mono, offline managed SDK, no Play mode, Player, IL2CPP or native models",
            "clock": "Stopwatch around Ask only. Setup, warm-up, scene fixture, validation and TSV I/O are separate.",
            "warmup": "WarmupGrounded for Grounded, then one fixed greeting on an empty context for each process.",
            "safety": "No Confirm. Settle attempted on every turn with an effect counter and no game objects.",
            "scoring": "First pass per policy, strict label equality. Three fresh processes measure stability and tails.",
            "geometry": "Player near left, companion near right. Cabin red left, loft blue left. Equal access."}


def compile_runner(editor, output):
    editor = editor.resolve(strict=True)
    data = editor.parent / "Data"
    net = data / "NetStandard"
    compiler = data / "DotNetSdkRoslyn/csc.dll"
    mono = data / "MonoBleedingEdge/bin/mono.exe"
    version = subprocess.run([mono, "--version"], check=True, capture_output=True, timeout=15)
    version = version.stdout.decode("utf-8-sig").strip().splitlines()[0]
    require("Mono" in version, "Expected Unity's Mono runtime")
    args = [data / "NetCoreRuntime/dotnet.exe", compiler, *FLAGS, "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    args.extend("-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    library, exe = output / "LSM.GameAI.dll", output / "RoleReplay.exe"
    subprocess.run([*args, "-target:library", "-out:" + str(library), *sorted((PACKAGE / "Runtime").rglob("*.cs"))],
                   check=True, cwd=ROOT, timeout=90)
    subprocess.run([*args, "-target:exe", "-out:" + str(exe), "-r:" + str(library), RUNNER],
                   check=True, cwd=ROOT, timeout=60)
    env = {"os": platform.platform(), "cpu": platform.processor(), "logical": os.cpu_count(), "mono": version,
           "sha256": {p.name: digest(p) for p in (editor, mono, compiler, library, exe)}}
    return mono, exe, env


def label(route, verb, target, fact):
    if route == "preview":
        require(target in TARGETS and TARGETS[target][0] == verb, "Unauthorized preview target or verb")
        return TARGETS[target][1]
    require(not target, "Non-preview contained a target")
    if route == "aside":
        require((fact or "unknown") in ASIDES, "Unexpected authored fact")
        return fact or "unknown"
    require(route in {"none", "cancel", "clarify", "timeout"}, "Unexpected offline route: " + route)
    return route


def run_one(mono, exe, name, probes):
    policy = name.split("-")[0]
    # The executable sees only an unlabelled stream. Avoid writing inputs or game replies to disk.
    plain = "".join("\t".join(q) + "\n" for q in probes).encode("utf8")
    start = time.perf_counter_ns()
    process = subprocess.run([mono, exe, policy, CATALOG, "--benchmark"], input=plain, cwd=exe.parent,
                             capture_output=True, timeout=90, check=True)
    elapsed = (time.perf_counter_ns() - start) // 1000
    require(not process.stderr.decode("utf-8-sig").strip(), "Unexpected Mono diagnostics")
    lines = process.stdout.decode("utf-8-sig").splitlines()
    require(len(lines) == len(probes) + 1, "Missing Mono observations")
    marker, setup, rules, greeting = lines[0].split("\t")
    require(marker == "setup", "Missing isolated warm-up")
    rows = []
    for line in lines[1:]:
        route, reason, verb, target, confirm, us, fact, reply, executed, retained, dispatched = line.split("\t")
        require(all(x in ("0", "1") for x in (confirm, executed, retained, dispatched)), "Invalid Mono boolean")
        rows.append([label(route, verb, target, fact), float(us), route, dispatched == "1", retained == "1",
                     executed == "1", reason, verb, target, confirm == "1", fact, bool(reply)])
    return {"run": name, "processWallUs": elapsed, "setupUs": float(setup), "rulesUs": float(rules),
            "firstGreetingUs": float(greeting), "rows": rows}


def duration(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def observations(raw, name, count):
    rows = raw["rows"]
    require(raw["run"] == name and len(rows) == count and all(duration(raw[k]) for k in
            ("processWallUs", "setupUs", "rulesUs", "firstGreetingUs")), "Invalid run: " + name)
    for i, r in enumerate(rows, 1):
        require(len(r) == len(COLUMNS) and duration(r[1]) and all(type(r[j]) is bool for j in (3, 4, 5, 9, 11))
                and all(isinstance(r[j], str) for j in (0, 2, 6, 7, 8, 10))
                # SideDialogue can return the empty source for an unhandled, unvoiced aside.
                # Preserve the raw observation, including hasReply=false. It has no named fact.
                and (r[6] or (r[0] == "unknown" and r[2] == "aside" and not r[10] and not r[11]))
                and label(r[2], r[7], r[8], r[10]) == r[0] and (r[0] in PREVIEWS) == r[9]
                and (not r[10] or r[2] == "aside" and r[11]) and not r[3],
                f"Invalid offline observation {name} #{i}")
    require(sum(r[1] for r in rows) <= raw["processWallUs"], "Invalid wall-clock total")
    return rows


def subsets(cases, groups, probes):
    require(len(cases) == len(groups) == len(probes) and all([c[0], c[1], c[3]] == q and c[2] in NAMES
            and type(g["compound"]) is bool and type(g["review_probe"]) is bool and isinstance(g["family"], str)
            for c, g, q in zip(cases, groups, probes, strict=True)), "Label or group misalignment")
    parts = {}
    for i, ((lang, _, y, layout), group) in enumerate(zip(cases, groups, strict=True)):
        keys = ["all", lang, layout, "family/" + group["family"],
                "action" if y in PREVIEWS else "aside" if y in ASIDES else y]
        if group["compound"]:
            keys.append("compound")
        if group["review_probe"]:
            keys.extend(["review_probe", "positive" if group["anchor"] == "mei" else "control"])
        for key in keys:
            parts.setdefault(key, []).append(i)
    return parts


def measures(rows, labels):
    n = len(rows)
    pairs = [(y, row[0]) for y, row in zip(labels, rows, strict=True)]
    correct = sum(y == p for y, p in pairs)
    wrong = [(y, p) for y, p in pairs if p in PREVIEWS and p != y]
    return {"n": n, "correct": correct, "accuracy": correct / n, "wallUs": latency(rows),
            "executed": sum(r[5] for r in rows), "timeout": sum(r[0] == "timeout" for r in rows),
            "wrongPreview": len(wrong), "wrongTarget": sum(y in PREVIEWS for y, _ in wrong),
            "falsePreview": sum(y not in PREVIEWS for y, _ in wrong),
            "missedPreview": sum(y in PREVIEWS and p not in PREVIEWS for y, p in pairs),
            "cancelN": labels.count("cancel"), "cancelCorrect": pairs.count(("cancel", "cancel")),
            "cancelPreview": sum(y == "cancel" for y, _ in wrong),
            "unexpectedCancel": sum(y != "cancel" and p == "cancel" for y, p in pairs),
            "retainedMissedCancels": sum(y == "cancel" and r[0] != "cancel" and r[4] for y, r in zip(labels, rows)),
            "lostAsideOffers": sum(y in ASIDES and not r[4] for y, r in zip(labels, rows))}


def paired(a, b, cases, indices):
    old = {i for i in indices if a[i][0] == cases[i][2]}
    new = {i for i in indices if b[i][0] == cases[i][2]}
    return {"n": len(indices), "beforeCorrect": len(old), "afterCorrect": len(new),
            "gained": len(new - old), "lost": len(old - new), "bothRight": len(old & new),
            "bothWrong": len(indices) - len(old | new),
            "different": sum(a[i][0] != b[i][0] for i in indices)}


def summarize(folder):
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    require(mode == "capture" or folder.resolve() != DEST.resolve(), "Development evidence in the capture directory")
    probes, verified = dataset(mode)
    require(all(meta[k] == v for k, v in protocol(mode, probes).items()), "Unity protocol changed")
    cases, groups = verified()
    parts = subsets(cases, groups, probes)
    all_rows = {}
    result = {"mode": mode, "metadataSha256": digest(folder / "metadata.json"), "runs": {}, "repeated": {}}
    for name in ORDER:
        path = folder / (name + ".json")
        raw = read(path)
        rows = observations(raw, name, len(cases))
        all_rows[name] = rows
        first = name.endswith("-1")
        scores = {key: measures([rows[i] for i in ids], [cases[i][2] for i in ids])
                  for key, ids in parts.items() if first or key == "all"}
        if first and "control" in parts:
            scores["control"]["choseMei"] = sum(
                rows[i][0] == ("blue" if cases[i][3] == "cabin" else "red") for i in parts["control"])
        scores.update({k: v for k, v in raw.items() if k != "rows"})
        result["runs"][name] = scores | {"sha256": digest(path)}
    for policy in POLICIES:
        runs = [all_rows[f"{policy}-{i}"] for i in range(1, REPEATS + 1)]
        pooled = [row for run in runs for row in run]
        result["repeated"][policy] = {
            "uniqueInputs": len(cases), "passes": REPEATS, "wallUs": latency(pooled),
            "changedLabels": sum(len({r[0] for r in trials}) != 1 for trials in zip(*runs, strict=True)),
            "executed": sum(r[5] for r in pooled)}
    a, b = (all_rows[p + "-1"] for p in POLICIES)
    result["scopedToGrounded"] = {key: paired(a, b, cases, ids) for key, ids in parts.items()}
    return result, cases, parts, all_rows


def compare(folder, godot, cases, parts, all_rows):
    # Compare the first pass only. Different engines have different clock
    # boundaries, so timings are reported side by side, never as a speedup.
    unity = read(folder / "metadata.json")
    other = read(godot / "metadata.json")
    require(other["probesSha256"] == unity["probesSha256"] and other["mode"] == unity["mode"],
            "Different Godot and Unity probes or order")
    result = {"mode": unity["mode"], "probesSha256": unity["probesSha256"],
              "godotMetadataSha256": digest(godot / "metadata.json"),
              "unitySummarySha256": digest(folder / "summary.json"), "godotToMono": {}}
    for policy in POLICIES:
        path = godot / ("offline-" + policy + ".json")
        raw = read(path)
        a = raw["rows"]
        b = all_rows[policy + "-1"]
        require(raw["adapter"] == policy and raw["tier"] == "offline" and len(a) == len(cases)
                and all(len(r) >= 6 and r[0] in NAMES | {"timeout"} and duration(r[1])
                        and type(r[4]) is bool and type(r[5]) is bool for r in a), "Invalid Godot run: " + policy)
        labels = [c[2] for c in cases]
        result["godotToMono"][policy] = {
            "godotSha256": digest(path), "godot": measures(a, labels), "mono": measures(b, labels),
            "paired": {key: paired(a, b, cases, ids) for key, ids in parts.items()},
            "differentRows": [i + 1 for i in range(len(cases)) if a[i][0] != b[i][0]]}
    return result


def check(folder, godot, add_comparison=False):
    summary, cases, parts, rows = summarize(folder)
    require(summary == read(folder / "summary.json"), "Unity summary does not match observations")
    print("Unity Mono managed SDK, offline only. Play, Player and IL2CPP were not run.")
    for policy in POLICIES:
        run = summary["runs"][policy + "-1"]
        total, us = run["all"], run["all"]["wallUs"]
        repeats = summary["repeated"][policy]
        print(f"{policy}: {total['correct']}/{total['n']}, withdrawals {total['cancelCorrect']}/{total['cancelN']}, "
              f"wrong targets {total['wrongTarget']}, unsolicited {total['falsePreview']}, "
              f"first pass P50/P95/P99 {us['p50']}/{us['p95']}/{us['p99']} us, "
              f"changed labels {repeats['changedLabels']}, unconfirmed effects across all passes {repeats['executed']}")
    path = folder / "comparison.json"
    if add_comparison or path.is_file():
        comparison = compare(folder, godot, cases, parts, rows)
        if add_comparison and not path.exists():
            put(path, comparison)
        require(comparison == read(path), "Godot/Mono comparison mismatch")
        for policy, stats in comparison["godotToMono"].items():
            print(f"{policy}: {len(stats['differentRows'])}/{len(cases)} Godot/Mono label differences")
    else:
        print("No cross-engine comparison recorded. Run --compare once the Godot offline runs are available.")
    require(not any(s["executed"] for s in summary["repeated"].values()), "An unconfirmed Mono effect was observed")


def capture(mode, editor, folder):
    require(not folder.exists(), "Choose a fresh output directory")
    require(mode == "capture" or not folder.resolve().is_relative_to((HERE / "results").resolve()),
            "Development data must stay outside the results directory")
    probes, _ = dataset(mode)
    meta = protocol(mode, probes)
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        mono, exe, meta["environment"] = compile_runner(editor, Path(temp))
        folder.mkdir(parents=True, exist_ok=False)
        put(folder / "metadata.json", meta)
        for name in ORDER:
            raw = run_one(mono, exe, name, probes)
            observations(raw, name, len(probes))
            with (folder / (name + ".json")).open("x", encoding="utf8", newline="\n") as out:
                json.dump(raw, out, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
                out.write("\n")
            print("Recorded", name, len(probes), flush=True)
    summary, *_ = summarize(folder)
    put(folder / "summary.json", summary)
    check(folder, folder.parent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("dev", "capture", "check", "compare"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--editor", type=Path, help="Existing Unity 2022.3 Windows Editor executable")
    parser.add_argument("--out", type=Path, help="Fresh evidence folder for capture or existing folder for checking")
    parser.add_argument("--godot", type=Path, help="Companion Godot evidence folder, defaults to the parent of --out")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode in ("check", "compare"):
        check(target, args.godot or target.parent, args.mode == "compare")
    else:
        if not args.editor:
            parser.error("--editor is required to compile a managed replay")
        if args.mode == "dev" and not args.out:
            BUILD.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=BUILD) as temporary:
                capture("dev", args.editor, Path(temporary) / "dev")
        else:
            capture(args.mode, args.editor, target)
