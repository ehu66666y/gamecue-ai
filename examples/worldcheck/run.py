"""Record a teaching gallery on .NET 10, optionally also Godot 4.8 and Unity 2022.3 Mono."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCORER = ROOT / "tools/gamecue_worldcheck/worldcheck.py"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(work, env, command, step, expected=0):
    result = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=180)
    # Never forward engine output or command text to the score report.
    if result.returncode != expected or b"ERROR:" in result.stdout:
        (work / "diagnostic.log").write_bytes(result.stdout)
        raise ValueError(f"{step} returned {result.returncode}. Check {work.name}/diagnostic.log")
    return result.stdout.decode("utf-8", "replace").strip()


def dotnet(work, env):
    for name in ("global.json", "NuGet.Config"):
        shutil.copyfile(ROOT / name, work / name)
    version = run(work, env, ["dotnet", "--version"], ".NET version check")
    require(re.fullmatch(r"10\.0\.\d+", version), "Use a stable .NET 10 SDK")
    (work / "Gallery.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <UseAppHost>false</UseAppHost><NuGetAudit>false</NuGetAudit>
  </PropertyGroup>
  <ItemGroup><Compile Include="Runtime/*.cs;Recorder.cs"/></ItemGroup>
</Project>""", encoding="utf-8")
    run(work, env, ["dotnet", "build", "Gallery.csproj", "-c", "Release", "--disable-build-servers",
                    "--configfile", "NuGet.Config", "-p:ImportDirectoryBuildProps=false",
                    "-p:ImportDirectoryBuildTargets=false", "-p:ImportDirectoryPackagesProps=false"],
        ".NET offline build")
    run(work, env, ["dotnet", "bin/Release/net10.0/Gallery.dll"], ".NET recorder")
    return version


def mono(work, env, editor):
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    run(work, env, [*compiler, "-target:library", "-out:LSM.GameAI.dll",
                    *sorted((work / "Runtime").glob("*.cs"))], "Unity managed library build")
    run(work, env, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-out:Gallery.exe", "Recorder.cs"],
        "Unity recorder build")
    exe = data / "MonoBleedingEdge/bin/mono.exe"
    version = run(work, env, [exe, "--version"], "Mono version check").splitlines()[0]
    run(work, env, [exe, "Gallery.exe"], "Unity Mono recorder")
    return version


def godot(work, env, engine):
    binary = shutil.which(engine)
    require(binary, "Godot executable not found")
    exe = Path(binary).resolve()
    version = run(work, env, [exe, "--version"], "Godot version check")
    require(re.fullmatch(r"4\.8(?:\.[\w.-]+)?", version), "Use Godot 4.8")
    addon = work / "addons/gamecue_ai"
    addon.mkdir(parents=True)
    for name in ("rules", "interaction", "perception", "command_language", "live_commands"):
        shutil.copyfile(ROOT / f"godot/addons/gamecue_ai/{name}.gd", addon / (name + ".gd"))
    shutil.copyfile(HERE / "recorder.gd", work / "recorder.gd")
    (work / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Gallery"\n', "utf-8")
    run(work, env, [exe, "--headless", "--path", ".", "--log-file", "engine.log",
                    "--script", "res://recorder.gd"], "Godot recorder")
    return version


def verify(work, env):
    # Score only after the host has exited. Neither labels nor policy are staged with the host.
    observed, fault = work / "observations.jsonl", work / "fault.jsonl"
    args = [sys.executable, "-B", SCORER, HERE / "policy.json", HERE / "labels.jsonl"]
    normal_report = work.parent / (work.name + ".json")
    fault_report = work.parent / (work.name + "-fault.json")
    run(work, env, [*args, observed, "--report", normal_report], "ordinary capture")
    run(work, env, [*args, fault, "--baseline", observed, "--report", fault_report], "fault capture", 1)
    normal = json.loads(normal_report.read_text("utf-8"))
    red = json.loads(fault_report.read_text("utf-8"))
    require(normal["passed"] and not red["passed"], "unexpected gate status")
    for good, bad in zip(normal["slices"], red["slices"], strict=True):
        result = good["candidate"]
        require(result["complete"]["rate"] == 1, "incomplete ordinary run")
        cancels = result["cancel_recall"]["n"]
        failed = bad["candidate"]
        require(failed["exact"]["rate"] == 1 and bad["paired"]["loss"] == cancels
                and failed["post_cancel_write"]["hits"] == cancels
                and set(bad["failures"]) == ({"post_cancel_write", "invalid_write"} if cancels else set()),
                "negative control must fail on post-cancel effects alone")

    widths = {int(cols[0]): int(cols[1]) for cols in
              (line.split("\t") for line in (HERE / "turns.tsv").read_text("utf-8").splitlines())}
    normalized = []
    for path in (observed, fault):
        rows = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
        require({r["group"]: r["visible"] for r in rows} == widths, "lost a visible item")
        for row in rows:
            del row["us"]
        normalized.append(rows)
    for good, bad in zip(*normalized, strict=True):
        expected = dict(good, writes=["1/1"]) if good["answer"] == "cancel" else good
        require(bad == expected, "unexpected host fault difference")
    count = sum(row["answer"] == "cancel" for row in normalized[0])
    require(len(widths) == 10 and {4, 97, 128} == set(widths.values()) and count == 2, "incomplete gallery")
    return normalized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", help="also run Godot 4.8 with this console executable")
    parser.add_argument("--editor", type=Path, help="also run Unity 2022.3 Mono with tools next to Unity.exe")
    args = parser.parse_args()
    output = ROOT / ".artifacts/worldcheck08"
    output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=output, prefix="gallery-"))
    print("SIMPLE TEACHING ONLY", root.relative_to(ROOT), flush=True)
    reference = None
    for host, enabled in (("dotnet", True), ("godot", args.godot), ("mono", args.editor)):
        if not enabled:
            continue
        work = root / host
        work.mkdir()
        env = os.environ.copy()
        for name in ("HOME", "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME",
                     "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "DOTNET_CLI_HOME"):
            env[name] = str(work)
        env.update(DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1", NUGET_PACKAGES=str(work / "packages"),
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
        shutil.copyfile(HERE / "turns.tsv", work / "turns.tsv")
        if host == "godot":
            version = godot(work, env, args.godot)
        else:
            (work / "Runtime").mkdir()
            for source in (ROOT / "packages/com.lsm.gameai/Runtime").glob("*.cs"):
                shutil.copyfile(source, work / "Runtime" / source.name)
            shutil.copyfile(HERE / "Recorder.cs", work / "Recorder.cs")
            version = dotnet(work, env) if host == "dotnet" else mono(work, env, args.editor)
        records = verify(work, env)
        require(reference is None or records == reference, f"{host} differs from .NET")
        reference = records
        print(f"{host} {version} | 10/10 complete | controlled fault caught on 2/2 withdrawals", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
