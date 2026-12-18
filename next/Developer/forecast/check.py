"""Replay synthetic forecasts against the same expectations in Godot 4.8 and .NET 10."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def mask_cases():
    """All source/target visibility pairs. Use unit-vector distance as an independent oracle."""
    def vectors(mask, n):
        return {i + 1: (n + i + 1, 3 - i, (n + 1) * (i - 1))
                for i in range(4) if mask & (1 << i)}

    def pack(rows):
        return ",".join(str(x) for row in rows.values() for x in row) or "-"

    def unit(v):
        return tuple(x / math.hypot(*v) for x in v)

    for source in range(1, 16):
        for target in range(16):
            before = vectors(source, source)
            after = vectors(target, -target)
            scores = sorted(((int(500 * math.dist(unit(before[i]), unit(after[i])) ** 2 + 0.5), i)
                             for i in before.keys() & after.keys()), reverse=True)
            if not scores:
                answer = "ask,unseen,0,-1" if target else "ask,lost,0,-1"
            else:
                score, direction = scores[0]
                if score < 250:
                    prefix = "ask,partial" if before.keys() - after.keys() else "wait,matched"
                    answer = f"{prefix},0,{score}"
                elif len(scores) > 1 and scores[1][0] > score - 50:
                    answer = f"ask,ambiguous,0,{score}"
                else:
                    answer = f"look,changed,{direction},{score}"
            yield source, pack(before), target, pack(after), answer


def cases():
    rows = []

    def add(command, expected):
        rows.append((command, expected))

    def start(mask=1, width=2, threshold=250, margin=50):
        add(f"gate a 7 2 18 {width} 1 2 {threshold} {margin}", "yes")
        add(f"begin a t 7 2 10 {mask}", f"10,11,13,{mask}")

    def predict():
        add("predict a t 7 2 18 10 1,0", "yes")

    def observe():
        add("observe a t h 7 2 18 11 11 1 -1,0", "look,changed,1,2000,11,13")

    add("desk", "look,skip")
    with (HERE / "examples/beacons.tsv").open(encoding="utf8", newline="") as fp:
        examples = list(csv.DictReader(fp, delimiter="\t"))
    for e in examples:
        start(e["source_mask"])
        add(f"predict a t 7 2 18 10 {e['predicted']}", "yes")
        expected = ",".join(e[key] for key in ("response", "reason", "direction", "deviation"))
        add(f"observe a t h 7 2 18 11 11 {e['observed_mask']} {e['observed']}", expected + ",11,13")
        add(f"current a h 7 2 12 {e['observed_mask']}", "yes")
        add(f"current a h 7 2 13 {e['observed_mask']}", "no")

    for src, p, dst, a, expected in mask_cases():
        start(src, 3)
        add(f"predict a t 7 2 18 10 {p}", "yes")
        add(f"observe a t h 7 2 18 11 11 {dst} {a}", expected + ",11,13")
        add(f"current a h 7 2 11 {dst}", "yes")

    for config in ("0 2 18 2 1 2 250 50", "7 257 18 2 1 2 250 50", "7 2 0 2 1 2 250 50",
                   "7 2 18 1 1 2 250 50", "7 2 18 4097 1 2 250 50", "7 2 18 2 0 2 250 50",
                   "7 2 18 2 1 3601 250 50", "7 2 18 2 1 2 0 50", "7 2 18 2 1 2 250 0"):
        add("gate a " + config, "no")
        add("begin a t 7 2 10 1", "none")
        add("predict a t 7 2 18 10 1,0", "no")
    for stamp in ("7 2 -1 1", "7 2 10 0", "7 2 10 16", "7 3 10 1", "8 2 10 1",
                  "7 2 2147483645 1"):
        add("gate a 7 2 18 2 1 2 250 50", "yes")
        add("begin a t " + stamp, "none")
    for bad in ("null", "-", "1", "1,2,3", "NaN,0", "Infinity,0", "0,-Infinity", "1000001,0",
                "0,0", "1e-9,0"):
        start()
        add(f"predict a t 7 2 18 10 {bad}", "no")
        add("predict a t 7 2 18 10 1,0", "no")
        start()
        predict()
        add(f"observe a t h 7 2 18 11 11 1 {bad}", "none")
        add("observe a t h 7 2 18 11 11 1 -1,0", "none")
    for stamp in ("10 11 1", "12 12 1", "11 10 1", "11 13 1", "11 11 -1", "11 11 16", "11 11 0"):
        start()
        predict()
        add(f"observe a t h 7 2 18 {stamp} 1,0", "none")
        add("current a h 7 2 11 1", "no")
    for now in (9, 11, 13):
        start()
        add(f"predict a t 7 2 18 {now} 1,0", "no")
        add("observe a t h 7 2 18 11 11 1 -1,0", "none")
    start()
    add("observe a t h 7 2 18 11 11 0 -", "none")

    # Same metadata, different instance. A foreign request must not poison the rightful ticket.
    start()
    add("gate b 7 2 18 2 1 2 250 50", "yes")
    add("begin b u 7 2 10 1", "10,11,13,1")
    add("predict b t 7 2 18 10 1,0", "no")
    add("predict b u 7 2 18 10 1,0", "yes")
    add("revoke b t 7 2", "no")
    for owner in ("7 3 18", "8 2 18", "7 2 19"):
        add(f"predict a t {owner} 100 1,0", "no")
    predict()
    add("predict a t 7 2 18 10 -1,0", "no")
    add("observe b t h 7 2 18 11 11 1 -1,0", "none")
    for owner in ("7 3 18", "8 2 18", "7 2 19"):
        add(f"observe a t h {owner} 11 100 1 -1,0", "none")
    observe()
    add("observe b u k 7 2 18 11 11 1 -1,0", "look,changed,1,2000,11,13")
    add("observe a t dup 7 2 18 11 11 1 -1,0", "none")
    add("current b h 7 2 11 1", "no")
    add("current a h 8 2 100 1", "no")
    add("current a h 7 3 100 1", "no")
    add("revoke a t 8 2", "no")
    add("current a h 7 2 11 1", "yes")
    add("revoke a t 7 2", "yes")
    add("revoke a t 7 2", "no")
    add("current a h 7 2 11 1", "no")
    add("current b k 7 2 11 1", "yes")
    add("close b", "no")
    add("begin b t 7 2 11 1", "none")
    add("current b k 7 2 11 1", "no")
    start()
    add("revoke a t 7 2", "yes")
    add("begin a tmp 7 2 10 1", "none")
    add("predict a t 7 2 18 10 1,0", "no")
    start()
    predict()
    add("revoke a t 7 2", "yes")
    add("observe a t h 7 2 18 11 11 1 -1,0", "none")
    for stale in ("current a h 7 2 12 0", "current a h 7 2 11 3", "current a h 7 2 10 1",
                  "current a h 7 2 13 1"):
        start()
        predict()
        observe()
        add(stale, "no")
        add("current a h 7 2 12 1", "no")
    for replay, expected in (("predict a t 7 2 18 13 1,0", "no"),
                             ("observe a t dup 7 2 18 11 13 1 -1,0", "none")):
        start()
        predict()
        observe()
        add(replay, expected)
        add("current a h 7 2 12 1", "no")
    start()
    add("begin a tmp 7 2 10 1", "none")
    predict()
    add("begin a tmp 7 2 10 2", "none")
    add("observe a t h 7 2 18 11 11 1 -1,0", "none")
    start()
    predict()
    add("observe a t h 7 2 18 11 11 3 -1,0,NaN,0", "none")
    add("observe a t h 7 2 18 11 11 1 -1,0", "none")
    start()
    predict()
    observe()
    add("begin a u 7 2 11 1", "11,12,14,1")
    add("current a h 7 2 11 1", "no")
    add("revoke a t 7 2", "no")
    add("predict a u 7 2 18 11 1,0", "yes")
    add("close a", "no")
    start()
    add("observe a u h 7 2 18 12 12 1 -1,0", "none")
    predict()
    observe()

    # Delayed delivery, threshold/runner-up boundaries, largest legal clock and width.
    add("gate a 7 2 18 2 4 3 200 50", "yes")
    add("begin a t 7 2 10 1", "10,14,17,1")
    add("predict a t 7 2 18 13 1,0", "yes")
    add("observe a t h 7 2 18 14 16 1 4,3", "look,changed,1,200,14,17")
    add("current a h 7 2 17 1", "no")
    for margin, expected in ((200, "look,changed,1,400"), (201, "ask,ambiguous,0,400")):
        start(3, margin=margin)
        add("predict a t 7 2 18 10 1,0,1,0", "yes")
        add("observe a t h 7 2 18 11 11 3 3,4,4,3", expected + ",11,13")
    add("gate a 7 2 18 4096 1 2 250 50", "yes")
    add("begin a t 7 2 2147483644 8", "2147483644,2147483645,2147483647,8")
    wide = "0," * 4095 + "1"
    add("predict a t 7 2 18 2147483644 " + wide, "yes")
    add("observe a t h 7 2 18 2147483645 2147483646 8 " + wide, "wait,matched,0,0,2147483645,2147483647")
    add("current a h 7 2 2147483647 8", "no")
    return rows, examples


def run(command, root, expect=False):
    env = dict(os.environ, TMP=str(root), TEMP=str(root), TMPDIR=str(root),
               APPDATA=str(root), LOCALAPPDATA=str(root), XDG_DATA_HOME=str(root),
               XDG_CONFIG_HOME=str(root), XDG_CACHE_HOME=str(root), DOTNET_CLI_HOME=str(root),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
               NUGET_PACKAGES=str(root / "packages"), DOTNET_NOLOGO="1")
    job = subprocess.run(command, cwd=root, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=90)
    log = job.stdout.decode("utf8", "replace")
    if (job.returncode or "ERROR:" in log or "leaked at exit" in log
            or (expect and log.splitlines().count("FORECAST_OK") != 1)):
        raise RuntimeError(f"{Path(command[0]).name} failed\n{log[-2800:]}")


def build_csharp(tool, kit, root):
    lib = root / "Library"
    lib.mkdir()
    for filename in ("ClueJournal.cs", "Attention.cs"):
        shutil.copyfile(kit / "CSharp/Runtime" / filename, lib / filename)
    shutil.copyfile(HERE / "runtime/ObservationForecast.cs", lib / "ObservationForecast.cs")
    shutil.copyfile(HERE / "examples/BeaconDesk.cs", lib / "BeaconDesk.cs")
    shutil.copyfile(HERE / "tests/Replay.cs", root / "Replay.cs")
    (root / "NuGet.Config").write_text(
        '<configuration><packageSources><clear /></packageSources></configuration>', "utf8")
    config = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>{}</TargetFramework>
    <OutputType>{}</OutputType>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
  {}
</Project>"""
    (lib / "Library.csproj").write_text(config.format("netstandard2.1", "Library", ""), "utf8")
    refs = ('<ItemGroup><Compile Remove="Library/**/*.cs" />'
            '<ProjectReference Include="Library/Library.csproj" /></ItemGroup>')
    (root / "Replay.csproj").write_text(config.format("net10.0", "Exe", refs), "utf8")
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:ImportDirectoryPackagesProps=false", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false",
            "-m:1", "-nodeReuse:false"]
    run([tool, "restore", "Replay.csproj", "--configfile", "NuGet.Config", "--disable-parallel", *opts], root)
    run([tool, "build", "Replay.csproj", "-c", "Release", "--no-restore", "-warnaserror", *opts], root)
    return [tool, root / "bin/Release/net10.0/Replay.dll"]


def build_godot(tool, kit, root):
    evidence = Path("addons/gamecue_reader/coop/evidence")
    (root / evidence).mkdir(parents=True)
    for filename in ("clue_journal.gd", "attention.gd"):
        shutil.copyfile(kit / "Godot" / evidence / filename, root / evidence / filename)
    shutil.copyfile(HERE / "runtime/observation_forecast.gd", root / "observation_forecast.gd")
    shutil.copyfile(HERE / "examples/beacon_desk.gd", root / "beacon_desk.gd")
    shutil.copyfile(HERE / "tests/replay.gd", root / "replay.gd")
    (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Forecast"\n', "utf8")
    return [tool, "--headless", "--path", root, "--log-file", root / "log.txt",
            "--script", "res://replay.gd", "--"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", type=Path, default=HERE.parent / "DevKit")
    for option in ("engine", "dotnet", "scratch", "out"):
        p.add_argument("--" + option, type=Path)
    args = p.parse_args()
    if not (args.engine or args.dotnet):
        installed = shutil.which("dotnet")
        if not installed:
            p.error("provide --engine or install .NET 10 and pass --dotnet")
        args.dotnet = Path(installed)
    if args.out and args.out.exists():
        p.error("choose a new --out file")
    kit = args.kit.resolve(strict=True)
    if args.scratch:
        args.scratch.mkdir(parents=True, exist_ok=True)
    rows, demos = cases()
    script = "".join(command + "\n" for command, _ in rows)
    report = {"steps": len(rows), "mask_pairs": 240, "examples": demos,
              "script_sha256": hashlib.sha256(script.encode("utf8")).hexdigest(), "hosts": {}}
    for label, tool, build in (("godot", args.engine, build_godot), ("dotnet", args.dotnet, build_csharp)):
        if not tool:
            continue
        with TemporaryDirectory(prefix="gamecue-forecast-", dir=args.scratch) as tmp:
            root = Path(tmp).resolve()
            command = build(tool.resolve(strict=True), kit, root)
            (root / "inputs.txt").write_bytes(script.encode("utf8"))
            trace = root / "trace.txt"
            run([*command, root / "inputs.txt", trace], root, expect=True)
            lines = trace.read_text("utf8").splitlines()
            if len(lines) != len(rows):
                raise ValueError(f"{label}: expected {len(rows)} lines, got {len(lines)}")
            for index, ((step, expected), actual) in enumerate(zip(rows, lines), 1):
                if actual != expected:
                    raise ValueError(f"{label} #{index} {step[:100]} expected {expected}, got {actual[:100]}")
            digest = hashlib.sha256(("\n".join(lines) + "\n").encode("utf8")).hexdigest()
            report["hosts"][label] = digest
            print(f"{label} FORECAST_OK {len(lines)} {digest}")
    if len(set(report["hosts"].values())) != 1:
        raise ValueError("different runtime traces")
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as fp:
            json.dump(report, fp, sort_keys=True, indent=2)
            fp.write("\n")


if __name__ == "__main__":
    main()
