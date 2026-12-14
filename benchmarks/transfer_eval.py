"""Transfer 0.7 runs one paired, ordered replay. See TRANSFER07.md for the protocol."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, sqrt
import os
from pathlib import Path
import platform
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .transfer_chart import render
else:
    from transfer_chart import render


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEST = HERE / "results/2026-12-14-transfer"
FIGURE = ROOT / "docs/transfer.svg"
SCRATCH = ROOT / ".artifacts/transfer-harness"
ENGINE = ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
GODOT = "4.8.stable.official.6b1d9928d"
UNITY = "2022.3.62f2c1"
SCHEMA_SHA = "48a240e647617a7d05155ca46404bbd828cdc78c9bcc71888adf1094dcc4a634"
HOSTS = ("godot", "unity")
ROUTES = ("preview", "cancel", "none", "clarify")
DIGEST = re.compile("[0-9a-f]{64}")
RAW = ("metadata.json", "input.json", "godot.json", "unity.json")
PROTOCOL = {
    "study": "GameCue Transfer 0.7", "order": "file", "hosts": list(HOSTS),
    "passes": 1, "warmup": 0, "ttl": 300, "epoch": 1, "revision": 1,
    "independentTurns": True, "api": "Ask", "clock": "nearest-rank inclusive of first",
    "unit": "us", "confirmation": "never requested", "settlement": "never requested",
}

# Compile/copy exactly the files named here. New package files cannot silently
# participate in an old replay or cause an unrelated verification failure.
CS = tuple("packages/com.lsm.gameai/Runtime/" + name + ".cs" for name in (
    "Affordances", "CommandLanguage", "Control", "ControlChecks", "ControlPanel",
    "GameAIClient", "GameBundle", "GameCue", "GroundedTurns", "IntentMatcher",
    "InteractionSession", "LiveCommands", "Media", "MicroMotion", "Model", "MotionClips",
    "MotionPersonality", "NativeBundleRuntime", "Prompts", "RoleData", "RoleSignals",
    "SceneData", "SceneIntent", "ScopedTurns", "Search", "SideDialogue",
))
GD = tuple("godot/addons/gamecue_ai/" + name + ".gd" for name in (
    "live_commands", "command_language", "interaction", "rules",
))
DRIVERS = ("benchmarks/drivers07/TransferReplay.cs", "benchmarks/drivers07/transfer_replay.gd")
RUNNER = ("benchmarks/transfer_eval.py", "benchmarks/transfer_chart.py", *DRIVERS)
SHIMS = tuple(name + ".dll" for name in (
    "mscorlib", "System", "System.ComponentModel.Composition", "System.Core", "System.Data",
    "System.Drawing", "System.IO.Compression.FileSystem", "System.Net", "System.Numerics",
    "System.Runtime.Serialization", "System.ServiceModel.Web", "System.Transactions",
    "System.Web", "System.Windows", "System.Xml", "System.Xml.Linq", "System.Xml.Serialization",
))
BINARIES = (
    "godot-console.exe", "godot.exe", "Unity.exe", "mono.exe", "mono-2.0-bdwgc.dll",
    "mono-2.0-sgen.dll", "dotnet.exe", "csc.dll", "Microsoft.CodeAnalysis.dll",
    "Microsoft.CodeAnalysis.CSharp.dll", "netstandard.dll", *SHIMS,
    "LSM.GameAI.dll", "TransferReplay.exe",
)
FLAGS = (
    "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
    "-deterministic+", "-optimize+",
    "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def hashes(paths):
    return {name: digest(ROOT / name) for name in paths}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def invalid(value):
    raise ValueError("Invalid JSON number " + value)


def read(path):
    return json.loads(path.read_text("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def write_new(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("xb") as f:
        f.write(data)


def dataset(mode):
    dev = mode == "dev"
    folder = SCRATCH / "toy" if dev else HERE / "transfer07"
    names = ["worlds.json", "cases.json"]
    if not dev:
        names += ["build.py", "README.md", "lock.json"]
    seals = {name: digest(folder / name) for name in names}
    worlds, cases = (read(folder / name) for name in names[:2])
    if dev:
        require(worlds and cases and all(len(row) == 8 and row[4] in ROUTES for row in cases),
                "Malformed private toy fixture")
    else:
        require(seals["build.py"] == SCHEMA_SHA, "Changed Transfer 0.7 schema")
        audit = runpy.run_path(str(folder / "build.py"))
        counts = audit["audit_cases"](cases, audit["audit_worlds"](worlds))
        require(len(cases) == 256 and seals["cases.json"] == audit["CASE_HASH"]
                and seals["worlds.json"] == audit["WORLD_HASH"], "Changed sealed split")
        locked = {key: val for key, val in seals.items() if key != "lock.json"}
        require(encode(read(folder / "lock.json")) == encode({
            "version": "0.7", "sha256": locked, "counts": counts,
        }), "Changed lock, split documentation or audit")
    # Do not sort the world's maps. Preserve the supplied declaration order
    # and the complete case sequence, with every answer and stratum removed.
    public = {"worlds": worlds, "turns": [row[:4] for row in cases]}
    payload = (json.dumps(public, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    return worlds, cases, seals, payload


def run(args, cwd, env=None):
    result = subprocess.run(args, cwd=cwd, capture_output=True, env=env, timeout=90)
    out = result.stdout.decode("utf-8-sig", "replace").strip()
    err = result.stderr.decode("utf-8-sig", "replace").strip()
    require(result.returncode == 0 and not err,
            f"{Path(args[0]).name} exit {result.returncode}: {(err or out)[:1200]}")
    return out


def prepare(work, engine, editor, payload, sources):
    engine = engine.resolve(strict=True)
    editor = editor.resolve(strict=True)
    require(editor.name == "Unity.exe" and engine.name.endswith("_console.exe"),
            "Expected Unity.exe and the Godot Windows console executable")
    godot = run([engine, "--version"], work)
    unity = run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "(Get-Item -LiteralPath $env:GAMECUE_EDITOR).VersionInfo.ProductVersion"],
                work, {**os.environ, "GAMECUE_EDITOR": str(editor)})
    require(godot == GODOT and unity.split("_")[0] == UNITY, "Wrong engine build")
    data = editor.parent / "Data"
    compiler = data / "DotNetSdkRoslyn/csc.dll"
    dotnet = data / "NetCoreRuntime/dotnet.exe"
    mono = data / "MonoBleedingEdge/bin/mono.exe"
    version = run([mono, "--version"], work).splitlines()[0]
    require(version.startswith("Mono JIT compiler version "), "Missing Unity Mono")
    net = data / "NetStandard"
    refs = [net / "ref/2.1.0/netstandard.dll"]
    refs.extend(net / "compat/2.1.0/shims/netfx" / name for name in SHIMS)
    # Isolated projects have no game scenes, training sets, autoloads or labels.
    for host in HOSTS:
        write_new(work / host / "input.json", payload)
    for path in (*GD, *CS, *DRIVERS):
        if path in GD:
            target = work / path
        else:
            host = "unity" if path.endswith(".cs") else "godot"
            target = work / host / Path(path).name
        body = (ROOT / path).read_bytes()
        require(sha256(body).hexdigest() == sources[path], "Source changed during staging: " + path)
        write_new(target, body)
    write_new(work / "godot/project.godot", b'config_version=5\n[application]\nconfig/name="Transfer07"\n')
    out = work / "unity"
    lib, exe = out / "LSM.GameAI.dll", out / "TransferReplay.exe"
    flags = [dotnet, compiler, *FLAGS, *["-r:" + str(path) for path in refs]]
    run([*flags, "-target:library", "-out:" + lib.name, *[Path(p).name for p in CS]], out)
    run([*flags, "-target:exe", "-out:" + exe.name, "-r:" + lib.name, "TransferReplay.cs"], out)
    files = [editor, compiler, dotnet, mono, *refs, lib, exe,
             mono.with_name("mono-2.0-bdwgc.dll"), mono.with_name("mono-2.0-sgen.dll"),
             compiler.with_name("Microsoft.CodeAnalysis.dll"),
             compiler.with_name("Microsoft.CodeAnalysis.CSharp.dll")]
    binaries = {p.name: digest(p) for p in files}
    binaries["godot-console.exe"] = digest(engine)
    binaries["godot.exe"] = digest(engine.with_name(engine.name.replace("_console.exe", ".exe")))
    environment = {
        "godot": godot, "unity": unity, "mono": version, "os": platform.platform(),
        "cpu": platform.processor() or platform.machine(), "logical": os.cpu_count(),
        "python": platform.python_version(), "sha256": binaries,
    }
    return environment, {
        "godot": [engine, "--headless", "--path", ".", "--log-file", "transfer.log",
                  "--script", "res://transfer_replay.gd"],
        "unity": [mono, exe.name],
    }


def record(mode, folder, editor, engine):
    chart = figure(folder, mode)
    require(not folder.exists() and not chart.exists(), "Recording destination already exists")
    worlds, cases, seals, payload = dataset(mode)
    meta = {
        "mode": mode, "protocol": PROTOCOL, "data": seals, "runner": hashes(RUNNER),
        "runtime": hashes((*GD, *CS)), "worldOrder": [world["id"] for world in worlds],
        "inputSha256": sha256(payload).hexdigest(),
    }
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=SCRATCH) as scratch:
        work = Path(scratch)
        env, commands = prepare(work, engine, editor, payload, {**meta["runner"], **meta["runtime"]})
        meta["environment"] = env
        meta["startedUtc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # Reserve before the first prediction. An interrupted attempt stays
        # visible and cannot be overwritten by invoking --capture again.
        folder.mkdir(parents=True)
        write_new(folder / "metadata.json", encode(meta))
        write_new(folder / "input.json", payload)
        for host in HOSTS:
            here = work / host
            stdout = run(commands[host], here)
            marker = f"GAMECUE_TRANSFER07 {host} rows={len(cases)}"
            lines = [s for s in stdout.splitlines() if s.strip()]
            if host == "godot" and lines and lines[0].startswith("Godot Engine v" + GODOT):
                lines.pop(0)
            require(lines == [marker], f"Unexpected {host} output: {stdout[:500]}")
            require((here / "input.json").read_bytes() == payload, host + " input changed")
            write_new(folder / (host + ".json"), (here / (host + ".json")).read_bytes())
    summary = summarize(folder, mode)
    write_new(folder / "summary.json", encode(summary))
    write_new(chart, render(summary).encode("utf-8"))


def verify_hashes(actual, keys, label):
    require(isinstance(actual, dict) and set(actual) == set(keys) and
            all(isinstance(v, str) and DIGEST.fullmatch(v) for v in actual.values()),
            "Incomplete or malformed " + label + " hashes")


def validate_metadata(meta, mode, worlds, seals, payload, archive):
    env = meta["environment"]
    require(set(env) == {"godot", "unity", "mono", "os", "cpu", "logical", "python", "sha256"}
            and env["godot"] == GODOT and env["unity"].split("_")[0] == UNITY
            and env["mono"].startswith("Mono JIT compiler version ")
            and all(isinstance(env[k], str) and env[k] and env[k].isprintable()
                    for k in ("os", "cpu", "python", "mono", "unity"))
            and type(env["logical"]) is int and env["logical"] > 0, "Invalid environment")
    verify_hashes(env["sha256"], BINARIES, "engine")
    datetime.strptime(meta["startedUtc"], "%Y-%m-%dT%H:%M:%S+00:00")
    verify_hashes(meta["runtime"], (*GD, *CS), "runtime")
    if not archive:
        changed = [k for k, value in meta["runtime"].items() if digest(ROOT / k) != value]
        require(not changed, "Changed runtime sources: " + ", ".join(changed))
    expected = {
        "mode": mode, "protocol": PROTOCOL, "data": seals, "runner": hashes(RUNNER),
        "runtime": meta["runtime"], "worldOrder": [w["id"] for w in worlds],
        "inputSha256": sha256(payload).hexdigest(), "environment": env,
        "startedUtc": meta["startedUtc"],
    }
    require(encode(meta) == encode(expected), "Changed method, driver, runner, data or order")


def validate_raw(raw, host, cases):
    require(set(raw) == {"host", "rows", "setupTicks", "frequency"} and raw["host"] == host,
            "Invalid host header: " + host)
    rows, hz = raw["rows"], raw["frequency"]
    require(type(hz) is int and 0 < hz <= 10**11 and (host != "godot" or hz == 10**6)
            and type(raw["setupTicks"]) is int and 0 <= raw["setupTicks"] <= 90 * hz,
            host + " invalid clock")
    require(isinstance(rows, list) and len(rows) == len(cases), host + " incomplete replay")
    for tick, (row, case) in enumerate(zip(rows, cases), 1):
        at = f"{host}, turn {tick}"
        require(isinstance(row, dict) and set(row) == {
            "tick", "input", "route", "reason", "verb", "target", "hasToken", "canConfirm", "ticks",
        }, at + " unexpected fields")
        require(type(row["tick"]) is int and row["tick"] == tick and row["input"] == case[:4],
                at + " missing, duplicate, reordered or contaminated input")
        require(row["route"] in ROUTES and isinstance(row["reason"], str)
                and len(row["reason"]) <= 512 and (not row["reason"] or row["reason"].isprintable())
                and all(isinstance(row[k], str) and re.fullmatch("[a-z0-9_]{0,64}", row[k])
                        for k in ("target", "verb"))
                and type(row["hasToken"]) is bool and type(row["canConfirm"]) is bool,
                at + " malformed decision")
        require(type(row["ticks"]) is int and 0 <= row["ticks"] <= 90 * hz, at + " invalid duration")
    require(0 < sum(row["ticks"] for row in rows) <= 90 * hz, host + " impossible clock total")


def rate(hits, n):
    """Wilson score interval, 95%. Empty denominators have no estimated rate."""
    if not n:
        return {"hits": hits, "n": 0, "pct": None, "wilson95": None}
    z = 1.959963984540054
    p = hits / n
    center = p + z * z / (2 * n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    bounds = [round(100 * min(1, max(0, x / (1 + z * z / n))), 2)
              for x in (center - half, center + half)]
    return {"hits": hits, "n": n, "pct": round(100 * p, 2), "wilson95": bounds}


def classify(case, row):
    route, verb, target = case[4:7]
    active = route == "preview"
    payload = bool(row["verb"] or row["target"] or row["hasToken"] or row["canConfirm"])
    attempt = payload or row["route"] == "preview"
    ok = row["route"] == route
    if active:
        ok = (ok and row["verb"] == verb and row["target"] == target
              and row["hasToken"] and row["canConfirm"])
    else:
        ok = ok and not payload
    return {
        "correct": ok, "active": active, "cancel": route == "cancel", "attempt": attempt,
        "falseAction": not active and attempt, "wrongAction": active and attempt and not ok,
        "missedAction": active and not attempt,
        "wrongVerb": active and bool(row["verb"]) and row["verb"] != verb,
        "wrongTarget": active and bool(row["target"]) and row["target"] != target,
        "missingTarget": active and not row["target"],
    }


def timing(ticks, frequency):
    ordered = sorted(ticks)
    result = {"first": ticks[0], "max": ordered[-1]}
    for p in (50, 95, 99):
        result["p" + str(p)] = ordered[ceil(len(ticks) * p / 100) - 1]
    return {name: round(value * 1_000_000 / frequency, 6) for name, value in result.items()}


def metrics(indices, flags, raw):
    rows = [flags[i] for i in indices]
    n = len(rows)
    counts = Counter(key for row in rows for key, value in row.items() if value)
    active = counts["active"]
    correct = counts["correct"]
    hits = sum(r["correct"] and r["active"] for r in rows)
    cancel = sum(r["correct"] and r["cancel"] for r in rows)
    return {
        "exact": rate(correct, n),
        "activeRecall": rate(hits, active),
        "actionPrecision": rate(hits, counts["attempt"]),
        "cancelRecall": rate(cancel, counts["cancel"]),
        "nonActionExact": rate(correct - hits, n - active),
        "falseAction": rate(counts["falseAction"], n - active),
        "wrongAction": rate(counts["wrongAction"], active),
        **{k: counts[k] for k in ("wrongVerb", "wrongTarget", "missingTarget", "missedAction")},
        "askUs": timing([raw["rows"][i]["ticks"] for i in indices], raw["frequency"]),
    }


def targets(worlds, cases, flags, rows):
    # Repeated valid references are expected. Report all selection counts and
    # expose excess choices separately from missed expected references.
    requested = Counter(c[6] for c in cases if c[6])
    selected = Counter(r["target"] for r in rows if r["target"])
    matched = Counter(c[6] for c, f in zip(cases, flags) if c[6] and f["correct"])
    known = {i["id"] for w in worlds for i in w["items"]}
    return {key: {
        "requested": requested[key], "selected": selected[key], "correct": matched[key],
        "missed": requested[key] - matched[key], "repeated": max(0, selected[key] - 1),
        "excess": max(0, selected[key] - requested[key]), "known": key in known,
    } for key in sorted(known | selected.keys())}


def breakdown(cases):
    splits = {"world": {}, "language": {}, "worldLanguage": {}, "group": {}, "offer": {}, "route": {}}
    for i, (world, lang, _, prior, route, _, _, group) in enumerate(cases):
        keys = (world, lang, world + "/" + lang, group, "present" if prior else "absent", route)
        for table, key in zip(splits.values(), keys):
            table.setdefault(key, []).append(i)
    return splits


def host_summary(worlds, cases, splits, raw, flags):
    all_rows = metrics(range(len(cases)), flags, raw)
    issues = {
        key: [i for i, row in enumerate(flags, 1) if row[key]]
        for key in ("falseAction", "wrongAction", "wrongTarget", "wrongVerb", "missingTarget", "missedAction")
    }
    issues["incorrect"] = [i for i, row in enumerate(flags, 1) if not row["correct"]]
    checks = {}
    for key in ("exact", "activeRecall", "cancelRecall"):
        m = all_rows[key]
        checks[key] = m["n"] > 0 and m["hits"] * 100 >= m["n"] * (100 if key == "cancelRecall" else 95)
    for key in ("falseAction", "wrongAction"):
        checks[key] = not issues[key]
    checks["p95AtMost1ms"] = all_rows["askUs"]["p95"] <= 1000
    return {
        "all": all_rows, "setupUs": round(raw["setupTicks"] * 1_000_000 / raw["frequency"], 6),
        "missedTargets": [k for k, passed in checks.items() if not passed],
        "issueRows": issues, "targetCounts": targets(worlds, cases, flags, raw["rows"]),
        **{name: {key: metrics(indices, flags, raw) for key, indices in table.items()}
           for name, table in splits.items()},
    }


def paired(godot, unity, a, b):
    disagreements = []
    reasons = []
    outcomes = {k: [] for k in ("bothCorrect", "bothWrong", "godotOnly", "unityOnly")}
    for i, (g, u, x, y) in enumerate(zip(godot, unity, a, b), 1):
        if any(g[key] != u[key] for key in ("route", "verb", "target", "canConfirm", "hasToken")):
            disagreements.append(i)
        if g["reason"] != u["reason"]:
            reasons.append(i)
        if x["correct"] == y["correct"]:
            key = "bothCorrect" if x["correct"] else "bothWrong"
        else:
            key = "godotOnly" if x["correct"] else "unityOnly"
        outcomes[key].append(i)
    return {
        "agreement": rate(len(a) - len(disagreements), len(a)),
        "differentDecisionRows": disagreements, "differentReasonRows": reasons,
        "bothCorrect": len(outcomes.pop("bothCorrect")), **outcomes,
    }


def summarize(folder, mode, archive=None):
    if archive is not None:
        require(digest(folder / "summary.json") == archive, "Archived summary SHA-256 mismatch")
    worlds, cases, seals, payload = dataset(mode)
    validate_metadata(read(folder / "metadata.json"), mode, worlds, seals, payload, archive)
    require((folder / "input.json").read_bytes() == payload, "Stripped payload changed")
    raw, flags = {}, {}
    splits = breakdown(cases)
    for host in HOSTS:
        raw[host] = read(folder / (host + ".json"))
        validate_raw(raw[host], host, cases)
        flags[host] = [classify(c, r) for c, r in zip(cases, raw[host]["rows"])]
    return {
        "mode": mode, "study": PROTOCOL["study"], "worldOrder": [w["id"] for w in worlds],
        "sha256": {name: digest(folder / name) for name in RAW},
        "hosts": {h: host_summary(worlds, cases, splits, raw[h], flags[h]) for h in HOSTS},
        "paired": paired(raw["godot"]["rows"], raw["unity"]["rows"], flags["godot"], flags["unity"]),
    }


def figure(folder, mode):
    if mode == "dev":
        require(folder.is_relative_to(SCRATCH.resolve()), "Private dev output must stay in scratch")
        return folder / "transfer.svg"
    return FIGURE


def check(folder, strict=False, archive=None):
    mode = read(folder / "metadata.json")["mode"]
    require(mode in ("dev", "capture") and (mode == "capture" or not archive), "Wrong split")
    chart = figure(folder, mode)
    expected = {*RAW, "summary.json"}
    if mode == "dev":
        expected.add("transfer.svg")
    require({p.name for p in folder.iterdir()} == expected, "Incomplete or contaminated result folder")
    summary = summarize(folder, mode, archive)
    require((folder / "summary.json").read_bytes() == encode(summary), "Evidence and summary differ")
    require(chart.read_bytes() == render(summary).encode("utf-8"), "Evidence and chart differ")
    print("Verified", mode, "archive" if archive else "against current sources")
    print("summary.json SHA-256", digest(folder / "summary.json"))
    missed = []
    for host, row in summary["hosts"].items():
        m = row["all"]
        print(host, *(f"{key}={m[key]['hits']}/{m[key]['n']}" for key in (
            "exact", "activeRecall", "cancelRecall", "falseAction", "wrongAction")),
              "wrongTarget", m["wrongTarget"], "p95 us", m["askUs"]["p95"])
        missed.extend(host + "." + k for k in row["missedTargets"])
    print("Paired decision differences", len(summary["paired"]["differentDecisionRows"]))
    if missed:
        print("Missed targets:", ", ".join(missed))
        require(not strict, "Transfer targets missed")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("dev", "capture", "check"):
        mode.add_argument("--" + name, dest="mode", action="store_const", const=name)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 Editor/Unity.exe")
    parser.add_argument("--engine", type=Path, default=ENGINE, help="Godot 4.8 Windows console executable")
    parser.add_argument("--out", type=Path, help="New scratch directory for --dev or evidence for --check")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Pin a historical capture with --check")
    parser.add_argument("--require-targets", action="store_true", help="Fail if either host misses any target")
    args = parser.parse_args()
    if args.archive is not None and (args.mode != "check" or not DIGEST.fullmatch(args.archive)):
        parser.error("--archive needs --check and a lowercase 64-character SHA-256")
    if args.mode == "capture" and args.out:
        parser.error("--capture uses the fixed, exclusive result directory")
    target = (args.out or DEST).resolve()
    if args.mode != "check":
        if not args.editor:
            parser.error("Recording needs --editor")
        if args.mode == "dev" and not args.out:
            target = SCRATCH / datetime.now(timezone.utc).strftime("dev-%Y%m%d-%H%M%S-%f")
        print("Recording", args.mode, target, flush=True)
        record(args.mode, target, args.editor, args.engine)
    check(target, args.require_targets, args.archive)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError,
            subprocess.SubprocessError) as exc:
        sys.exit("Transfer verification failed: " + str(exc))
