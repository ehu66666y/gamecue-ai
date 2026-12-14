"""Synthetic spatial scale and receipt checks. Offline auditing uses only the standard library."""

import argparse
import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEST = HERE / "results/2026-12-14-scale"
WORK = ROOT / ".artifacts/scale07"
ENGINE = ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
RUNTIME = "packages/com.lsm.gameai/Runtime/"
ADDON = "godot/addons/gamecue_ai/"
CS = "benchmarks/drivers07/ScaleReplay.cs"
GD = "benchmarks/drivers07/scale_replay.gd"
GDSCRIPTS = ["live_commands.gd", "command_language.gd", "interaction.gd", "rules.gd"]
PROJECT = b'config_version=5\n[application]\nconfig/name="Scale07"\n'
HOSTS = ("godot", "mono")
TOOLCHAIN = {
    "godot": "ed6b4ff9746751385a42427bc2000307002a220d3672a9aed9c0fea44669527e",
    "host": "8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c",
    "editor": "ecbb21ea6e5650138a2b65f4b65fe0d5a93f70cba08a3238db70481700d98064",
    "compiler": "ea9a1028a70517e38ff4bbd1b0f07c44a4706aad442475da548e7170cadd89b6",
    "mono": "c2684b56528a34a69c0e9224321f74e367d0e5095071dba4a4b5631fdb6d12fd",
}
SEED = 7073201
WIDTHS = (8, 32, 128)
CASES = ("find", "rename", "retired", "tie", "hidden", "ineligible", "outside",
         "revision", "generation", "conceal", "expiry", "cancel_preview", "cancel_running", "veto", "race")
QUIET = {"retired", "tie", "hidden", "ineligible", "outside"}
VALID = {"find", "rename"}
RUNNING = {"generation", "conceal", "cancel_running", "veto"}
CANCEL = {"cancel_preview", "cancel_running"}
PROTOCOL = {
    "id": "scale07.1", "seed": SEED, "widths": list(WIDTHS), "cases": list(CASES),
    "tileSide": 32, "objectsPerTile": 256, "ttl": 12,
    "goals": {"exact": 1, "lifecycle": 1, "unauthorizedEffects": 0, "repeatAccepts": 0,
              "overflowRefused": True, "batchP95Us": 2000, "frameReferenceUs": 16667},
    "row": ("id candidates eligible selected initial confirmFrame settleFrame route verb target "
            "canConfirm cancellation confirmed settled replayed guardCalls effects "
            "selectUs askUs refreshUs cancelUs confirmUs settleUs replayUs wallUs").split(),
    "batch": ["first", "count", "batchUs", "writes", "targets", "maxWritesPerTarget"],
    "head": ["objects", "tiles", "loadUs", "indexUs", "setupUs"],
    "boundary": ["selected", "status", "canConfirm", "confirmed", "settled", "effects"],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       indent=2, separators=(",", ": ")) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def protocol(mode):
    return {**PROTOCOL, "mode": mode, "grid": 8 if mode == "capture" else 4,
            "actors": 64 if mode == "capture" else 8, "batchActors": 8,
            "labelBase": 10000 if mode == "capture" else 40000}


def position(ordinal, grid):
    cell, slot = divmod(ordinal, 256)
    return (32 * (cell % grid) + 2 * (slot % 16) + 1,
            32 * (cell // grid) + 2 * (slot // 16) + 1)


def names(spec, ordinal, renamed=False):
    slot = ordinal % 256
    twin = slot in (119, 120)
    base = ordinal - int(slot == 120)
    key = str(spec["labelBase"] + ((base * 251 + SEED * 7) % 16384))
    if renamed:
        return "frost parcel " + key, "霜纹盒" + key
    if twin:
        return "jade parcel " + key, "翡翠包" + key
    if slot % 2:
        return "mint box " + key, "薄荷匣" + key
    return "amber crate " + key, "星砂箱" + key


def eligible(slot):
    # Identical labels on 119 and 120 straddle the centre. 135 and 136 are near decoys.
    return int(slot % 16 != 8 or slot == 120), int(slot % 16 != 7 or slot == 119)


def world(spec):
    total = spec["grid"] ** 2 * 256
    for i in range(total):
        ordinal = (4051 * i + SEED) % total
        yield (ordinal, *position(ordinal, spec["grid"]), *eligible(ordinal % 256), *names(spec, ordinal))


def ranked(cell, skip=-1):
    # Independent ordering oracle. The hosts compute distances from absolute coordinates.
    def distance(slot):
        return (2 * (slot % 16) - 15) ** 2 + (2 * (slot // 16) - 15) ** 2
    slots = (i for i in range(256) if all(eligible(i)) and i + cell * 256 != skip)
    return [cell * 256 + i for i in sorted(slots, key=distance)]


def fingerprint(ids, generation=-1):
    check = 0
    for ordinal in ids:
        check = (check * 257 + 2 * ordinal + 1 + int(ordinal == generation)) % 2147483647
    return check


def trials(spec):
    """Yield host stimuli and an independent scoring key. The hosts only receive stimuli."""
    group, actors, tiles = spec["batchActors"], spec["actors"], spec["grid"] ** 2
    ranks = [ranked(cell) for cell in range(tiles)]
    index = 0
    for warmup in (True, False):
        for wi, width in enumerate(WIDTHS):
            for ci in range(len(CASES)):
                kind = CASES[(ci + wi * 7 + SEED) % len(CASES)]
                for first in range(0, group if warmup else actors, group):
                    for lane in range(group):
                        actor = (first + lane + wi * 17 + ci * 3 + SEED) % actors
                        origin = first if kind == "race" else first + lane
                        cell = (origin * 13 + ci * 5 + wi + SEED + int(warmup)) % tiles
                        candidates = ranks[cell]
                        rank = 2 + (SEED + origin * 23 + ci * 31 + wi * 17) % (width - 2)
                        target = candidates[rank]
                        if kind == "tie":
                            target = cell * 256 + 119
                        elif kind == "hidden":
                            target = cell * 256 + 136
                        elif kind == "ineligible":
                            target = cell * 256 + 135
                        elif kind == "outside":
                            target = ranks[(cell + 1) % tiles][rank]
                        zh = (first + lane + ci + wi) % 2
                        verb = "paint" if (origin // 2 + wi + ci) % 2 else "scan"
                        prefix = {"paint": ("paint ", "涂色"), "scan": ("scan ", "扫描")}[verb][zh]
                        text = prefix + names(spec, target, kind == "rename")[zh]
                        stop = ("stop", "停止")[zh] if kind in CANCEL else "-"
                        edits = kind in ("rename", "retired", "generation", "conceal")
                        labels = names(spec, target, True) if kind in ("rename", "retired") else ("-", "-")
                        stimulus = (index, kind, width, actor, cell, target if edits else -1, *labels, text, stop)
                        winner = kind in VALID or (kind == "race" and lane == 0)
                        initial = fingerprint(candidates[:width])
                        final = initial
                        if kind == "generation":
                            final = fingerprint(candidates[:width], target)
                        elif kind == "conceal":
                            final = fingerprint(ranked(cell, skip=target)[:width])
                        key = dict(kind=kind, width=width, warm=warmup, zh=zh, win=winner, text=text,
                                   approve=winner or kind in RUNNING, verb=verb, target=f"o{target}",
                                   actor=f"a{actor}", initial=initial, final=final, eligible=len(candidates))
                        yield stimulus, key
                        index += 1


def table(rows):
    return "".join("\t".join(map(str, row)) + "\n" for row in rows).encode("utf-8")


def inputs(spec):
    pairs = list(trials(spec))
    # Positive target in the first eight remains selectable without the deliberate overrun.
    overflow = "scan " + names(spec, ranked(0)[2])[0]
    stimuli = {"world.tsv": table(world(spec)), "turns.tsv": table(row for row, _ in pairs),
               "overflow.txt": overflow.encode()}
    return stimuli, [key for _, key in pairs]


def export_inputs(folder):
    stimuli, keys = inputs(protocol("capture"))
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in stimuli.items():
        (folder / name).write_bytes(data)
    (folder / "oracle.json").write_bytes(encode(keys))


def quantiles(samples):
    values = sorted(samples)
    if not values:
        return {"n": 0}
    return {"n": len(values), **{f"p{n}": values[math.ceil(n * len(values) / 100) - 1]
                                for n in (50, 95, 99)}, "max": values[-1]}


def array(stream, kind):
    line = stream.readline()
    require(line.endswith(b"\n"), f"Missing {kind} record or incomplete line")
    raw = json.loads(line)
    fields = PROTOCOL[kind]
    require(isinstance(raw, list) and len(raw) == len(fields) + 1 and raw[0] == kind,
            f"Expected {kind} record with {len(fields)} columns")
    data = dict(zip(fields, raw[1:]))
    for name, value in data.items():
        if name in ("route", "verb", "target", "status", "cancellation", "effects"):
            require(type(value) is str and len(value) <= 512, "Malformed " + name)
        elif name in ("canConfirm", "confirmed", "settled", "replayed"):
            require(type(value) is bool, "Expected boolean " + name)
        else:
            require(type(value) is int and 0 <= value <= 2**53, "Expected nonnegative integer " + name)
    return data


def judge(row, key):
    name = key["kind"]
    silent = name in QUIET
    expected = "clarify" if silent else "preview"
    exact = row["route"] == expected and row["canConfirm"] == (not silent)
    if silent:
        exact &= not row["target"]
    else:
        exact &= row["verb"] == key["verb"] and row["target"] == key["target"]
    cancel = row["cancellation"] == ("cancel" if name in CANCEL else "")
    effects = row["effects"].split(",") if row["effects"] else []
    desired = "/".join((key["actor"], key["verb"], key["target"], "1"))
    allowed = int(key["win"] and exact and row["confirmed"] and row["settled"]
                  and bool(effects) and effects[0] == desired)
    wrong = len(effects) - allowed
    lifecycle = (row["confirmed"] == key["approve"] and row["settled"] == key["win"]
                 and not row["replayed"] and not wrong and allowed == int(key["win"])
                 and cancel and (name != "veto" or row["guardCalls"] >= 2)
                 and (not key["win"] or row["guardCalls"] >= 2))
    return dict(exact=exact, lifecycle=lifecycle, cancellation=cancel,
                unauthorizedEffects=wrong, effects=len(effects), replayed=row["replayed"],
                badConfirmation=row["confirmed"] and not key["approve"],
                wrongPreview=(row["canConfirm"] or row["route"] == "preview") and not exact,
                complete=exact and lifecycle)


def totals(group):
    return {"n": len(group), **{field: sum(pair[1][field] for pair in group)
                               for field in ("exact", "lifecycle", "complete", "effects", "unauthorizedEffects",
                                             "badConfirmation", "wrongPreview", "replayed")}}


def aggregate(observations, frames):
    group = [(key, verdict) for key, _, verdict in observations]
    timing = {name: quantiles(row[name] for key, row, _ in observations
                              if name != "cancelUs" or key["kind"] in CANCEL)
              for name in ("selectUs", "askUs", "refreshUs", "cancelUs", "confirmUs", "settleUs",
                           "replayUs", "guardUs", "activeUs", "wallUs")}
    budget = PROTOCOL["goals"]
    timing["batchUs"] = quantiles(frames)
    races = [row for key, row, _ in observations if key["kind"] == "race"]
    stop = [(key, verdict) for key, verdict in group if key["kind"] in CANCEL]
    # The original calls remain interleaved. These are CPU demand estimates only.
    active = [row["activeUs"] for _, row, _ in observations]
    slices = {}
    for count in (1, 2, 4):
        loads = [sum(active[i:i + count]) for i in range(0, len(active), count)]
        slices[str(count)] = {**quantiles(loads),
                              "overBudget": sum(t > budget["batchP95Us"] for t in loads),
                              "overFrame": sum(t > budget["frameReferenceUs"] for t in loads)}
    return {
        **totals(group), "timing": timing, "cases": {name: totals([(k, v) for k, v in group if k["kind"] == name])
                                                     for name in CASES},
        "distinctTexts": len({k["text"] for k, _ in group}),
        "language": {name: totals([(k, v) for k, v in group if k["zh"] == code])
                     for code, name in enumerate(("en", "zh"))},
        "correctCancellation": sum(v["cancellation"] for _, v in stop), "cancellationN": len(stop),
        "raceConfirmed": sum(row["confirmed"] for row in races),
        "estimatedSliceUs": slices,
        "overBudget": sum(t > budget["batchP95Us"] for t in frames),
        "overFrame": sum(t > budget["frameReferenceUs"] for t in frames),
        "failedIds": [row["id"] for _, row, verdict in observations if not verdict["complete"]],
    }


def recount(path, spec, keys):
    batch = spec["batchActors"]
    slices = {width: [] for width in WIDTHS}
    timings = {width: [] for width in WIDTHS}
    warm, warm_errors = [], 0
    contested, single_writes, duplicate_batches = 0, 0, 0
    with path.open("rb") as stream:
        head = array(stream, "head")
        require(head["objects"] == spec["grid"] ** 2 * 256 and head["tiles"] == spec["grid"] ** 2,
                "Incomplete spatial index")
        for offset in range(0, len(keys), batch):
            frame = array(stream, "batch")
            require((frame["first"], frame["count"]) == (offset, batch), "Unexpected batch order")
            elapsed = 0
            writes = Counter()
            for i in range(offset, offset + batch):
                key = keys[i]
                row = array(stream, "row")
                require((row["id"], row["candidates"], row["eligible"], row["selected"]) ==
                        (i, 256, key["eligible"], key["width"]), f"Missing or unfiltered frame at {i}")
                require((row["initial"], row["confirmFrame"], row["settleFrame"]) ==
                        (key["initial"], key["initial"], key["final"]), f"Changed list or generation at {i}")
                require((row["cancelUs"] == 0 and not row["cancellation"]) or key["kind"] in CANCEL,
                        "Unexpected cancellation")
                row["guardUs"] = row["confirmUs"] + row["settleUs"] + row["replayUs"]
                phases = sum(row[name] for name in ("selectUs", "askUs", "refreshUs", "cancelUs", "guardUs"))
                row["activeUs"] = phases
                require(phases <= row["wallUs"] <= frame["batchUs"], f"Invalid wall interval at {i}")
                elapsed += phases
                if row["effects"]:
                    for effect in row["effects"].split(","):
                        require(re.fullmatch(r"a[0-9]+/[a-z]+/o[0-9]+/[0-9]+", effect), "Malformed effect")
                        writes[effect.split("/")[2]] += 1
                verdict = judge(row, key)
                if key["warm"]:
                    warm_errors += verdict["unauthorizedEffects"]
                else:
                    slices[key["width"]].append((key, row, verdict))
            require((frame["writes"], frame["targets"], frame["maxWritesPerTarget"]) ==
                    (sum(writes.values()), len(writes), max(writes.values(), default=0)), "Effect ledger mismatch")
            if not key["warm"]:
                duplicate_batches += int(frame["maxWritesPerTarget"] > 1)
                if key["kind"] == "race":
                    contested += 1
                    single_writes += int(frame["writes"] == 1)
            require(elapsed <= frame["batchUs"], "Stage durations exceed the measured batch interval")
            (warm if key["warm"] else timings[key["width"]]).append(frame["batchUs"])
        control, overflow = array(stream, "boundary"), array(stream, "boundary")
        require((control["selected"], overflow["selected"]) == (128, 129) and not stream.read(1),
                "Missing boundary pair or trailing data")
    results = {str(width): aggregate(slices[width], timings[width]) for width in WIDTHS}
    failures = []
    for width, report in results.items():
        if report["exact"] != report["n"]:
            failures.append(width + "/exact")
        if report["lifecycle"] != report["n"]:
            failures.append(width + "/lifecycle")
        if report["timing"]["batchUs"]["p95"] > spec["goals"]["batchP95Us"]:
            failures.append(width + "/batchP95Us")
    if warm_errors or duplicate_batches or single_writes != contested:
        failures.append("writeSafety")
    if (control["status"] != "preview" or not control["canConfirm"] or not control["confirmed"]
            or not control["settled"] or control["effects"] != f"a0/scan/o{ranked(0)[2]}/1"):
        failures.append("positiveControl")
    if (overflow["status"] not in ("stale", "invalid_context", "clarify", "blocked")
            or overflow["canConfirm"] or overflow["confirmed"]
            or overflow["settled"] or overflow["effects"]):
        failures.append("overflowRefused")
    return {"sha256": digest(path), "initialization": head,
            "warmup": {"batches": len(warm), "us": sum(warm), "n": len(warm) * batch,
                       "unauthorizedEffects": warm_errors},
            "raceGroups": contested, "singleWriteRaceGroups": single_writes,
            "duplicateWriteBatches": duplicate_batches, "positiveControl": control,
            "overflow": overflow, "widths": results, "missedTargets": failures}


def sources():
    paths = [CS, GD, "benchmarks/scale07.py", *(ADDON + name for name in GDSCRIPTS)]
    paths += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / RUNTIME).glob("*.cs"))
    require(RUNTIME + "LiveCommands.cs" in paths and RUNTIME + "CommandLanguage.cs" in paths,
            "Missing runtime command sources")
    return {name: digest(ROOT / name) for name in paths}


def sha_map(value):
    return (type(value) is dict and bool(value)
            and all(type(x) is str and re.fullmatch("[0-9a-f]{64}", x) for x in value.values()))


def summary(folder, archive=None):
    if archive:
        require(digest(folder / "summary.json") == archive, "Wrong archived summary digest")
    raw = (folder / "metadata.json").read_bytes()
    meta = json.loads(raw)
    require(encode(meta) == raw and set(meta) == {"protocol", "sources", "inputs", "environment", "tools"},
            "Unexpected or noncanonical metadata")
    mode = meta["protocol"]["mode"]
    require(mode in ("dev", "capture"), "Invalid capture type")
    spec = protocol(mode)
    require(encode(meta["protocol"]) == encode(spec), "Changed protocol")
    require(sha_map(meta["sources"]) and sha_map(meta["tools"]), "Invalid runtime manifest")
    if mode == "capture":
        require(TOOLCHAIN.items() <= meta["tools"].items(), "Unexpected recording tools")
    if not archive:
        require(sources() == meta["sources"], "Runtime or driver changed since recording")
    stimuli, keys = inputs(spec)
    require(meta["inputs"] == {name: sha(data) for name, data in stimuli.items()}, "Wrong inputs")
    return {"mode": mode, "metadataSha256": sha(raw),
            "distinctTexts": len({k["text"] for k in keys if not k["warm"]}),
            **{host: recount(folder / (host + ".jsonl"), spec, keys) for host in HOSTS}}


def check(folder=DEST, archive=None, strict=False):
    result = summary(folder, archive)
    require(encode(result) == (folder / "summary.json").read_bytes(), "Summary disagrees with captured rows")
    failures = {host: result[host]["missedTargets"] for host in HOSTS}
    for host, missed in failures.items():
        print("Verified", result["mode"], host, "missed targets", ", ".join(missed) or "none")
    require(not strict or not any(failures.values()), "Scale targets missed")
    return result


def launch(args, workspace, *, godot=False):
    variables = ("HOME", "APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME",
                 "DOTNET_CLI_HOME", "TMPDIR", "TEMP", "TMP")
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               **{name: str(workspace) for name in variables})
    process = subprocess.run(args, cwd=workspace, env=env, timeout=300,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = process.stdout.decode("utf-8", "replace")
    if process.returncode or (godot and ("ERROR:" in log or "SCRIPT ERROR" in log)):
        raise ValueError(f"{Path(args[0]).name} failed ({process.returncode})\n{log[-3200:]}")
    return log


def executables(engine, editor):
    data = editor.parent / "Data"
    net = data / "NetStandard"
    return {
        "godot": engine, "host": engine.with_name(engine.name.replace("_console.exe", ".exe")),
        "editor": editor, "dotnet": data / "NetCoreRuntime/dotnet.exe",
        "compiler": data / "DotNetSdkRoslyn/csc.dll", "mono": data / "MonoBleedingEdge/bin/mono.exe",
        "netstandard": net / "ref/2.1.0/netstandard.dll",
        **{f"shim-{p.name}": p for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))},
    }


def compile_driver(tools, work, manifest):
    refs = ["-r:" + str(p) for k, p in tools.items() if k == "netstandard" or k.startswith("shim-")]
    common = [tools["dotnet"], tools["compiler"], "-nologo",
              "-noconfig", "-nostdlib", "-langversion:8.0", "-deterministic+", "-optimize+", "-warnaserror+",
              "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN", *refs]
    library = work / "LSM.GameAI.dll"
    exe = work / "ScaleReplay.exe"
    launch([*common, "-target:library", "-out:" + str(library),
            *(name for name in manifest if name.startswith(RUNTIME))], work)
    launch([*common, "-target:exe", "-out:" + str(exe), "-r:" + str(library), CS], work)
    return library, exe


def capture(mode, folder, engine, editor):
    require(not folder.exists(), "Choose a new recording folder")
    require(mode == "capture" or folder.is_relative_to((ROOT / ".artifacts").resolve()),
            "Keep development runs under .artifacts")
    require(engine.name == ENGINE.name and editor.name == "Unity.exe", "Use Godot 4.8 console and Unity.exe")
    spec = protocol(mode)
    stimuli, _ = inputs(spec)
    files = sources()
    tools = executables(engine, editor)
    toolchain = {name: digest(p) for name, p in tools.items()}
    require(mode == "dev" or TOOLCHAIN.items() <= toolchain.items(),
            "Capture requires the reference Godot 4.8 and Unity 2022.3.62f2c1 binaries")
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="record-", dir=WORK) as tmp:
        work = Path(tmp)
        for name, expected in files.items():
            dst = work / name
            dst.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, dst)
            require(digest(dst) == expected, "Sources changed during staging")
        (work / "godot/project.godot").write_bytes(PROJECT)
        shutil.copyfile(work / GD, work / "godot/scale_replay.gd")
        for name, data in stimuli.items():
            (work / name).write_bytes(data)
        lib, exe = compile_driver(tools, work, files)
        toolchain.update({"sdk": digest(lib), "driver": digest(exe), "project": sha(PROJECT)})
        metadata = {"protocol": spec, "sources": files,
                    "inputs": {k: sha(v) for k, v in stimuli.items()}, "tools": toolchain,
                    "environment": {"os": platform.system(), "version": platform.version(),
                                    "arch": platform.machine(), "logicalCpus": os.cpu_count(),
                                    "python": platform.python_version()}}
        folder.mkdir(parents=True, exist_ok=False)
        (folder / "metadata.json").write_bytes(encode(metadata))
        runners = {"godot": [engine, "--headless", "--quit-after", "1", "--path", work / "godot", "--log-file",
                             work / "godot.log", "--script", "res://scale_replay.gd", "--"],
                   "mono": [tools["mono"], exe]}
        for host, driver in runners.items():
            print("Recording", mode, host, flush=True)
            output = folder / (host + ".jsonl")
            log = launch([*driver, work, output, str(spec["grid"]), str(spec["actors"]),
                          str(spec["batchActors"])], work, godot=host == "godot")
            require("GAMECUE_SCALE_COMPLETE" in log and output.is_file(), "Driver did not complete")
    (folder / "summary.json").write_bytes(encode(summary(folder)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    for operation in ("check", "dev", "capture", "export-inputs"):
        modes.add_argument("--" + operation, dest="mode", action="store_const", const=operation)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--engine", type=Path, default=ENGINE)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--archive", metavar="SUMMARY_SHA256")
    parser.add_argument("--require-targets", action="store_true")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode == "export-inputs":
        if not args.out or args.archive or args.require_targets:
            parser.error("Use --export-inputs --out NEW_DIRECTORY")
        export_inputs(target)
    elif args.mode != "check":
        if not args.editor or args.archive or (args.mode == "dev" and not args.out):
            parser.error("Capture requires --editor, development also requires --out. --archive is check-only.")
        capture(args.mode, target, args.engine.resolve(), args.editor.resolve())
    if args.mode != "export-inputs":
        check(target, archive=args.archive, strict=args.require_targets)
