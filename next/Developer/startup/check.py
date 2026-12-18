"""Run isolated startup checks on .NET 10 and Unity 2022.3 Mono. Never starts the editor."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
UNITY = "2022.3.62f2c1"
MODES = ("direct", "worker", "blocking")
TIMINGS = ("frequency", "begin_ticks", "ready_ticks", "connect_ticks", "ask_ticks",
           "take_ticks", "max_poll_ticks", "misses")
RACE = ("owner", "old_build", "old_read", "old_lines", "new_build", "new_read", "new_lines")


def gated(source):
    # Pause only a second copy, without any hooks in the shipped helper or the timing path.
    for old, new in (
        ("class ReaderStartup", "class GatedStartup"),
        ("public volatile bool Stopped;", "readonly Gate gate = Gate.Next; public volatile bool Stopped;"),
        ("var head = new SpeechHead((byte[])data);",
         "gate.BuildThread = Thread.CurrentThread.ManagedThreadId;\n"
         "                    var head = gate.Built = new SpeechHead((byte[])data);"),
        ("while (!Stopped && rehearsal.Step()) { }", "while (!Stopped && rehearsal.Step()) gate.Line();"),
        ("finally { Complete = true; }", 'finally { gate.Pause("publish"); Complete = true; gate.Done.Set(); }'),
    ):
        if source.count(old) != 1:
            raise ValueError("Unexpected instrumentation site: " + old)
        source = source.replace(old, new)
    return source


def stage(kit, work):
    if (kit / "CSharp").is_dir():
        kit = kit / "CSharp"
    runtime = sorted((kit / "Runtime").glob("*.cs"))
    if kit / "Runtime/SpeechHead.cs" not in runtime:
        raise ValueError("Provide the DevKit or its CSharp directory with --kit")
    files = {
        "ReaderPrelude.cs": HERE.parent / "prelude/ReaderPrelude.cs",
        "ReaderStartup.cs": HERE / "ReaderStartup.cs",
        "LabelDesk.cs": kit / "Samples/LabelDesk.cs",
        "GameCueLab.bytes": kit / "Resources/GameCueLab.bytes",
        "StartupChecks.cs": HERE / "checks/StartupChecks.cs.inc",
    }
    for name, path in files.items():
        shutil.copyfile(path, work / name)
    (work / "GatedStartup.cs").write_text(gated(files["ReaderStartup.cs"].read_text("utf-8")), "utf-8")
    (work / "Runtime").mkdir()
    fingerprint = sha256()
    for path in runtime:
        shutil.copyfile(path, work / "Runtime" / path.name)
        fingerprint.update(path.name.encode("utf-8") + b"\0" + sha256(path.read_bytes()).digest())
    files["GameCueStartup.cs"] = HERE / "GameCueStartup.cs"
    return {"runtime_files": len(runtime), "runtime_sha256": fingerprint.hexdigest(),
            "files_sha256": {name: sha256(path.read_bytes()).hexdigest() for name, path in files.items()}}


def build(work, editor, run, report):
    (work / "NuGet.Config").write_text(
        "<configuration><packageSources><clear/></packageSources></configuration>", "ascii")
    (work / "Probe.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        '<TargetFramework>net10.0</TargetFramework><LangVersion>8.0</LangVersion>'
        '<Nullable>disable</Nullable><ImplicitUsings>disable</ImplicitUsings>'
        '<TreatWarningsAsErrors>true</TreatWarningsAsErrors><NuGetAudit>false</NuGetAudit>'
        '</PropertyGroup></Project>', "ascii")
    report["dotnet_sdk"] = run("dotnet", "--version").strip()
    isolated = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run("dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config", *isolated)
    run("dotnet", "build", "Probe.csproj", "--no-restore", "-c", "Release", "--disable-build-servers", *isolated)
    dotnet = ["dotnet", "bin/Release/net10.0/Probe.dll"]
    editor = editor.resolve(strict=True)
    if editor.is_dir():
        editor /= "Unity.exe"
    version = run(*dotnet, "version", editor).strip().split("_")[0]
    if version != UNITY:
        raise ValueError("Expected Unity " + UNITY)
    data = editor.parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+", "-optimize+",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler += ["-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    runtime = sorted(p.relative_to(work) for p in (work / "Runtime").glob("*.cs"))
    run(*compiler, "-target:library", "-out:LSM.GameAI.dll", *runtime)
    compiler.append("-r:LSM.GameAI.dll")
    run(*compiler, "-target:library", "-out:Startup.dll", "ReaderStartup.cs", "ReaderPrelude.cs")
    compiler.append("-r:Startup.dll")
    run(*compiler, "-target:exe", "-out:Checks.exe", "StartupChecks.cs", "GatedStartup.cs", "LabelDesk.cs")
    for target in ("UNITY_STANDALONE_WIN", "UNITY_WEBGL"):
        run(*compiler, "-target:library", "-out:" + target + ".dll", "-define:UNITY_2022_3_OR_NEWER;" + target,
            "-r:" + str(data / "Managed/UnityEngine/UnityEngine.CoreModule.dll"), HERE / "GameCueStartup.cs")
    mono = data / "MonoBleedingEdge/bin/mono.exe"
    report["unity"] = {"version": version, "profile": "C# 8 / .NET Standard 2.1",
                       "mono": re.search(r"Mono JIT compiler version ([\d.]+)", run(mono, "--version"))[1],
                       "sample_compile": ["UNITY_STANDALONE_WIN", "UNITY_WEBGL"],
                       "play_mode": False, "player_build": False}
    return {"dotnet": dotnet, "unity_mono": [mono, "Checks.exe"]}


def exercise(command, runs, run):
    rows = []
    for i in range(runs):
        shift = i % len(MODES)
        for mode in MODES[shift:] + MODES[:shift]:
            values = run(*command, mode).strip().split("\t")
            if (len(values) != len(TIMINGS) + 5 or values[:2] != ["COLD", mode] or
                    values[-3:] != ["preview", "label", "spool"]):
                raise ValueError("Unexpected preview or timing output")
            rows.append({"mode": mode, **dict(zip(TIMINGS, map(int, values[2:-3])))})
    races, passed = {}, []
    for line in run(*command, "lifecycle").splitlines():
        values = line.split("\t")
        if values[0] == "RACE" and len(values) == 9:
            races[values[1]] = dict(zip(RACE, map(int, values[2:])))
        elif values[0] == "PASS":
            passed.append(values[1])
    if (set(races) != {"cancel_during_warm", "reload_during_warm", "late_success", "late_failure"} or
            passed != ["cancel_corrupt_retry", "blocking_reentry"]):
        raise ValueError("Incomplete lifecycle checks")
    medians = {mode: {k[:-6]: round(median(r[k] * 1000 / r["frequency"] for r in rows
                                         if r["mode"] == mode), 4) for k in TIMINGS[1:-1]} for mode in MODES}
    return {"cold_processes": rows, "median_ms": medians, "preview": ["preview", "label", "spool"],
            "checks": passed, "interleavings": races}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent / "DevKit", help="DevKit or CSharp folder")
    parser.add_argument("--editor", type=Path, default=Path(r"C:\Program Files") / ("Unity " + UNITY) / "Editor")
    parser.add_argument("--scratch", type=Path, help="existing temporary parent directory")
    parser.add_argument("--runs", type=int, default=3, help="fresh processes per host per mode")
    parser.add_argument("--out", type=Path, help="new JSON file for the raw report")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    if args.out and args.out.exists():
        parser.error("--out must name a new file")
    with TemporaryDirectory(dir=args.scratch) as directory:
        work = Path(directory).resolve()
        env = dict(os.environ, **{key: str(work) for key in (
            "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "DOTNET_CLI_HOME",
            "NUGET_PACKAGES")}, DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_UI_LANGUAGE="en",
            DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")

        def run(*command):
            result = subprocess.run(command, cwd=work, env=env, timeout=90, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            text = result.stdout.decode("utf-8-sig", "replace")
            if result.returncode:
                raise RuntimeError(f"{Path(command[0]).name} failed\n{text[-2800:]}")
            return text

        report = {"sources": stage(args.kit, work)}
        hosts = build(work, args.editor, run, report)
        report["hosts"] = {name: exercise(command, args.runs, run) for name, command in hosts.items()}
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
    print(json.dumps({name: host["median_ms"] for name, host in report["hosts"].items()}, indent=2))


if __name__ == "__main__":
    main()
