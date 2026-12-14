"""Replay labelled LiveCommands turns locally. Only the scorer sees the answer key."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = ROOT / "benchmarks/drivers07"
GD = "rules interaction command_language live_commands".split()
CS = """Affordances CommandLanguage Control ControlChecks ControlPanel GameAIClient GameBundle
GameCue GroundedTurns IntentMatcher InteractionSession LiveCommands Media MicroMotion Model
MotionClips MotionPersonality NativeBundleRuntime Prompts RoleData RoleSignals SceneData
SceneIntent ScopedTurns Search SideDialogue""".split()
INACTIVE = ("none", "clarify", "cancel")
ID = re.compile(r"[a-zA-Z0-9_.-]{1,64}")
FORBIDDEN = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069\ud800-\udfff\ue000-\ue002<>]|\x60{3}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load(path):
    try:
        return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        raise ValueError("cannot read JSON (check UTF-8, syntax and duplicate keys)") from None


def fields(obj, required, optional, where):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            where + ": missing or unexpected fields")


def identifier(value, where):
    require(isinstance(value, str) and ID.fullmatch(value), where + ": invalid ID")


def plain(value, limit, where):
    require(isinstance(value, str) and value.strip() and not FORBIDDEN.search(value)
            and len(value.encode("utf-16-le")) <= 2 * limit, where + ": invalid or overlong text")


def aliases(values, minimum, maximum, where):
    require(isinstance(values, list) and minimum <= len(values) <= maximum,
            where + ": invalid alias list length")
    for value in values:
        plain(value, 64, where)
        require(value == value.strip(), where + ": untrimmed alias")


def world_items(world, index):
    at = f"world {index}"
    fields(world, "id actor verbs items", "addresses", at)
    identifier(world["id"], at)
    identifier(world["actor"], at + " actor")
    verbs = world["verbs"]
    require(isinstance(verbs, dict) and 1 <= len(verbs) <= 128, at + ": expected 1-128 verbs")
    for key, names in verbs.items():
        identifier(key, at + " verb")
        aliases(names, 1, 32, at + " verb")
    aliases(world.setdefault("addresses", []), 0, 16, at + " addresses")
    require(isinstance(world["items"], list) and len(world["items"]) <= 128,
            at + ": expected up to 128 items")
    permissions = {}
    for i, item in enumerate(world["items"], 1):
        here = f"{at}, item {i}"
        fields(item, "id label verbs distance player_distance horizontal alignment", "generation tags names", here)
        identifier(item["id"], here)
        require(item["id"] not in permissions, here + ": duplicate item")
        generation = item.setdefault("generation", 1)
        require(type(generation) is int and 1 <= generation < 2**53, here + ": invalid generation")
        plain(item["label"], 128, here + " label")
        aliases(item.setdefault("names", []), 0, 16, here + " names")
        item.setdefault("tags", [])
        for key in ("tags", "verbs"):
            values = item[key]
            require(isinstance(values, list) and (key == "tags" or values) and len(values) <= 32,
                    here + ": invalid " + key)
            for value in values:
                identifier(value, here + " " + key)
        require(set(item["verbs"]) <= verbs.keys(), here + ": unknown verb")
        permissions[item["id"]] = item["verbs"]
        for key in ("distance", "player_distance", "horizontal", "alignment"):
            number = item[key]
            require(type(number) in (int, float) and abs(number) <= 3.4028234663852886e38
                    and (key not in ("distance", "player_distance") or number >= 0)
                    and (key != "alignment" or -1 <= number <= 1), here + ": invalid " + key)
    return permissions


def prepare(data, key=None):
    require(key is None or not isinstance(data, dict) or "expected" not in data,
            "remove expected from the input when using --labels")
    fields(data, "worlds turns" + (" expected" if key is None else ""), "", "input")
    expected = data.get("expected", key)
    require(isinstance(expected, dict), "expected must map turn IDs to labels")
    for name in ("worlds", "turns"):
        require(isinstance(data[name], list) and data[name], name + " must be a nonempty list")
    worlds, permissions = {}, {}
    for i, world in enumerate(data["worlds"], 1):
        allowed = world_items(world, i)
        wid = world["id"]
        require(wid not in worlds, f"world {i}: duplicate world ID")
        worlds[wid], permissions[wid] = world, allowed
    turns, labels, seen = [], [], set()
    for i, turn in enumerate(data["turns"], 1):
        at = f"turn {i}"
        fields(turn, "id world text", "offeredVerb", at)
        tid, wid, offer = turn["id"], turn["world"], turn.get("offeredVerb", "")
        identifier(tid, at)
        identifier(wid, at + " world")
        require(tid not in seen and tid in expected, at + ": duplicate turn or missing label")
        seen.add(tid)
        require(wid in worlds, at + ": unknown world")
        require(isinstance(offer, str) and (not offer or offer in worlds[wid]["verbs"]),
                at + ": unknown offeredVerb")
        plain(turn["text"], 256, at)
        label = expected[tid]
        require(isinstance(label, str), at + ": expected a string label")
        if label not in INACTIVE:
            verb, _, target = label.partition("/")
            require(verb in permissions[wid].get(target, ()), at + ": invalid or unavailable answer")
        # Neither the developer's turn ID nor any labels enter the driver.
        turns.append([wid, str(i), turn["text"], offer])
        labels.append(label)
    require(seen == expected.keys(), "unused answer keys")
    return {"worlds": data["worlds"], "turns": turns}, labels


def run(args, work, env, step):
    try:
        child = subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError(step + ": could not start or timed out") from None
    # Logs and stack traces can contain input. Never relay them to the report or the terminal.
    require(child.returncode == 0 and b"SCRIPT ERROR:" not in child.stdout,
            f"{step} failed (exit {child.returncode})")
    return child.stdout.decode("utf-8", "replace").strip()


def stage_driver(work, name, strict, before, after):
    source = (DRIVERS / name).read_text("utf-8")
    if strict:
        # Opt in only on the disposable copy. Fail closed if a driver constructor changes.
        require(source.count(before) == 1, "strict reference adapter needs updating")
        source = source.replace(before, after)
    (work / name).write_text(source, encoding="utf-8")


def stage_godot(exe, work, env, strict):
    for key in ("APPDATA", "LOCALAPPDATA", "HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[key] = str(work)
    version = run([exe, "--version"], work, env, "Godot version check")
    require(re.fullmatch(r"4\.8(?:\.[\w.-]+)?", version), "Godot 4.8 required")
    dest = work / "addons/gamecue_ai"
    dest.mkdir(parents=True)
    for stem in GD:
        shutil.copyfile(ROOT / "godot/addons/gamecue_ai" / (stem + ".gd"), dest / (stem + ".gd"))
    stage_driver(work, "transfer_replay.gd", strict, "world.addresses, 300)", "world.addresses, 300, null, true)")
    (work / "project.godot").write_text('config_version=5\n[application]\nconfig/name="CommandCheck"\n', "utf-8")
    return version, [exe, "--headless", "--path", ".", "--log-file", "engine.log",
                     "--script", "res://transfer_replay.gd"]


def stage_dotnet(exe, work, env, strict):
    env.update(DOTNET_CLI_HOME=str(work), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               NUGET_PACKAGES=str(work / "packages"))
    (work / "global.json").write_text(
        '{"sdk":{"version":"10.0.100","rollForward":"latestFeature","allowPrerelease":false}}', "utf-8")
    sdk = run([exe, "--version"], work, env, ".NET 10 SDK check")
    require(re.fullmatch(r"10\.0\.\d+", sdk), "a stable .NET 10 SDK is required")
    for stem in CS:
        shutil.copyfile(ROOT / "packages/com.lsm.gameai/Runtime" / (stem + ".cs"), work / (stem + ".cs"))
    stage_driver(work, "TransferReplay.cs", strict, "world.verbs, world.addresses, 300)",
                 "world.verbs, true, world.addresses, 300)")
    (work / "NuGet.Config").write_text(
        "<configuration><packageSources><clear/></packageSources></configuration>", "utf-8")
    sources = ";".join(stem + ".cs" for stem in [*CS, "TransferReplay"])
    (work / "Check.csproj").write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <UseAppHost>false</UseAppHost><NuGetAudit>false</NuGetAudit>
  </PropertyGroup>
  <ItemGroup><Compile Include="{sources}"/></ItemGroup>
</Project>""", "utf-8")
    run([exe, "build", "Check.csproj", "-c", "Release", "--disable-build-servers",
         "--configfile", "NuGet.Config", "-p:ImportDirectoryBuildProps=false",
         "-p:ImportDirectoryBuildTargets=false", "-p:ImportDirectoryPackagesProps=false"],
        work, env, "offline .NET 10 build")
    return sdk, [exe, "bin/Release/net10.0/Check.dll"]


def replay(host, executable, payload, strict):
    binary = shutil.which(executable)
    require(binary is not None, host + ": executable not found")
    exe = str(Path(binary).resolve())
    with tempfile.TemporaryDirectory(prefix="gamecue-check-") as folder:
        work = Path(folder).resolve()
        env = os.environ.copy()
        env.update(TMPDIR=str(work), TMP=str(work), TEMP=str(work))
        stage = stage_godot if host == "godot" else stage_dotnet
        version, args = stage(exe, work, env, strict)
        (work / "input.json").write_text(json.dumps(payload, ensure_ascii=False), "utf-8")
        run(args, work, env, host + " replay")
        # The existing C# driver uses 'unity' as its wire name even when run under .NET.
        wire = "unity" if host == "dotnet" else "godot"
        raw = load(work / (wire + ".json"))
        return version, decode(raw, wire, payload["turns"])


def decode(raw, wire, turns):
    fields(raw, "host frequency setupTicks rows", "", "driver output")
    hz, rows = raw["frequency"], raw["rows"]
    require(raw["host"] == wire and type(hz) is int and 0 < hz <= 10**11
            and isinstance(rows, list) and len(rows) == len(turns), "invalid or incomplete replay")
    predictions, timings = [], []
    for i, (row, turn) in enumerate(zip(rows, turns), 1):
        at = f"driver row {i}"
        fields(row, "tick input route reason verb target hasToken canConfirm ticks", "", at)
        require(type(row["tick"]) is int and row["tick"] == i and row["input"] == turn,
                at + ": mismatched input or order")
        route = row["route"]
        preview = route == "preview"
        require((preview or route in INACTIVE) and row["hasToken"] is preview and row["canConfirm"] is preview,
                at + ": unexpected route or ticket state")
        if preview:
            identifier(row["verb"], at)
            identifier(row["target"], at)
        else:
            require(row["verb"] == row["target"] == "", at + ": unexpected pair")
        require(type(row["ticks"]) is int and 0 <= row["ticks"] <= 180 * hz, at + ": invalid clock")
        predictions.append(row["verb"] + "/" + row["target"] if preview else route)
        timings.append(row["ticks"] * 1_000_000 / hz)
    return predictions, timings


def ratio(correct, total):
    return {"correct": correct, "total": total, "rate": correct / total if total else None}


def route(label):
    return "preview" if "/" in label else label


def score(labels, predictions, timings):
    total = len(labels)
    require(total == len(predictions) == len(timings), "incomplete scores")
    route_hits = pair_hits = cancel_hits = false_previews = wrong_verbs = wrong_targets = 0
    errors = []
    for i, (want, got) in enumerate(zip(labels, predictions), 1):
        a, b = route(want), route(got)
        route_hits += a == b
        pair_hits += a == "preview" and got == want
        cancel_hits += want == got == "cancel"
        if want == got:
            continue
        error = {"row": i, "expected": a, "actual": b}
        false_previews += a != "preview" and b == "preview"
        if a == b == "preview":
            error["wrong_verb"] = want.split("/")[0] != got.split("/")[0]
            error["wrong_target"] = want.split("/")[1] != got.split("/")[1]
            wrong_verbs += error["wrong_verb"]
            wrong_targets += error["wrong_target"]
        errors.append(error)
    samples = sorted(timings)
    return {
        "route": ratio(route_hits, total),
        "exact": ratio(total - len(errors), total),
        "pair": ratio(pair_hits, sum(route(t) == "preview" for t in labels)),
        "cancel_recall": ratio(cancel_hits, labels.count("cancel")),
        "false_previews": false_previews, "wrong_targets": wrong_targets, "wrong_verbs": wrong_verbs,
        "latency_us": {f"p{p}": samples[math.ceil(total * p / 100) - 1] if total else None
                       for p in (50, 95, 99)},
        "errors": errors,
    }


RATES = ("route", "exact", "pair", "cancel_recall")
COUNTS = ("false_previews", "wrong_targets", "wrong_verbs")
LIMITS = {**{"min_" + key: float for key in RATES}, **{"max_" + key: int for key in COUNTS},
          "max_p95_us": float, "max_differences": int}


def gates(hosts, differences, thresholds):
    failures = []
    for key, limit in thresholds.items():
        if key == "max_differences":
            if len(differences) > limit:
                failures.append("comparison: --max-differences")
            continue
        metric = key[4:]
        for host, result in hosts.items():
            if metric in RATES:
                value = result[metric]["rate"]
                failed = value is None or value < limit
            else:
                value = result["latency_us"]["p95"] if metric == "p95_us" else result[metric]
                failed = value is None or value > limit
            if failed:
                failures.append(f"{host}: --{key.replace('_', '-')}" + (" (no samples)" if value is None else ""))
    return failures


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="worlds, turns and optional expected labels (UTF-8 JSON)")
    parser.add_argument("--labels", type=Path, help="separate answer map instead of an embedded expected map")
    parser.add_argument("--godot", metavar="EXE", help="Godot 4.8 executable path or PATH name")
    parser.add_argument("--dotnet", action="store_true", help="use .NET 10 SDK on PATH (not Unity Mono)")
    parser.add_argument("--strict-reference", action="store_true", help="resolve references before permissions")
    parser.add_argument("--report", type=Path, help="create a new JSON report with row numbers and no dialogue")
    limits = parser.add_argument_group("optional gates (rates 0-1, counts per host, latency in microseconds)")
    for key, kind in LIMITS.items():
        limits.add_argument("--" + key.replace("_", "-"), type=kind, metavar="N")
    args = parser.parse_args(argv)
    if not (args.godot or args.dotnet):
        parser.error("select --godot EXE, --dotnet, or both")
    if args.max_differences is not None and not (args.godot and args.dotnet):
        parser.error("--max-differences requires both hosts")
    for key, kind in LIMITS.items():
        value = getattr(args, key)
        if value is not None and (value < 0 or (kind is float and not math.isfinite(value))
                                  or (key.startswith("min_") and value > 1)):
            parser.error("invalid threshold for --" + key.replace("_", "-"))
    return args


def display(report):
    mode = "strict reference" if report["strict_reference"] else "permissions first"
    print(f"Local replay | {report['worlds']} worlds | {report['turns']} turns | {mode}")
    for host, result in report["hosts"].items():
        print(host, result["version"])
        for key in RATES:
            metric = result[key]
            detail = (f"{metric['correct']}/{metric['total']} ({metric['rate']:.2%})"
                      if metric["total"] else "-")
            print(f"  {key} {detail}")
        print("  " + "  ".join(f"{k} {result[k]}" for k in COUNTS))
        print("  Ask (us) " + "  ".join(f"{k} {v:.3f}" for k, v in result["latency_us"].items()))
        if result["errors"]:
            print("  first error rows", ", ".join(str(e["row"]) for e in result["errors"][:12]))
    if report["different_rows"] is not None:
        print("Different decisions", len(report["different_rows"]))
    for failure in report["failures"]:
        print("FAILED", failure)


def main(argv=None):
    args = options(argv)
    try:
        if args.report:
            require(not args.report.exists(), "report already exists, choose a new path")
        key = load(args.labels) if args.labels else None
        require(not args.labels or isinstance(key, dict), "--labels expects an answer map")
        payload, labels = prepare(load(args.file), key)
        hosts, decisions = {}, {}
        for name, exe in (("godot", args.godot), ("dotnet", "dotnet" if args.dotnet else None)):
            if exe:
                version, (predictions, timings) = replay(name, exe, payload, args.strict_reference)
                decisions[name] = predictions
                hosts[name] = {"version": version, **score(labels, predictions, timings)}
        different = None
        if len(hosts) == 2:
            different = [i for i, (a, b) in enumerate(zip(decisions["godot"], decisions["dotnet"]), 1) if a != b]
        limits = {k: getattr(args, k) for k in LIMITS if getattr(args, k) is not None}
        failures = gates(hosts, different, limits)
        report = {"kind": "local_replay", "worlds": len(payload["worlds"]), "turns": len(labels),
                  "strict_reference": args.strict_reference, "hosts": hosts, "different_rows": different,
                  "thresholds": limits, "failures": failures}
        if args.report:
            with args.report.open("x", encoding="utf-8") as out:
                json.dump(report, out, allow_nan=False, indent=2)
                out.write("\n")
        display(report)
        return 1 if failures else 0
    except ValueError as exc:
        print("check_commands:", exc, file=sys.stderr)
    except OSError:
        print("check_commands: check source checkout, temporary space and report path", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
