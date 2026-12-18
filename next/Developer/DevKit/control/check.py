"""Replay fixed event permutations against a new reader kit using installed hosts."""
import argparse
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
MODES = ("cold", "stop", "takeover", "input", "hidden", "replaced", "reset", "revoked", "deadline")


def orders():
    for mode in MODES:
        for permutation in itertools.permutations("rcsxf" if mode == "cold" else "abxlf"):
            yield mode, "".join(permutation)


def oracle(mode, order):
    """Derive expected writes directly from event positions, without a port implementation."""
    at = order.index
    if mode == "cold":
        writes = int(at("r") < at("c") < at("s") < at("x"))
        started = at("s") + 2 if writes else -1
        verified = False
    else:
        writes = 1 + int(at("a") < at("x")) + int(at("b") < at("x"))
        started = 2
        verified = max(at("a"), at("b")) < at("f") < at("x")
    phase = "verified" if verified else "interrupted" if writes else "cancelled"
    return [mode, order, phase, started, writes, writes, writes, writes, int(0 < writes < 3),
            0, int(writes > 0), int(verified), int(writes > 0)]


def validate(path):
    rows = path.read_text("utf8").splitlines()
    expected = list(orders())
    if len(rows) != len(expected):
        raise ValueError(f"expected {len(expected)} traces, got {len(rows)}")
    totals = dict(orders=len(rows), started=0, cancelled_before_start=0, interrupted=0, verified=0,
                  moving_at_trigger=0, cancelled_after_arrival=0, still_moving_after_trigger=0,
                  post_trigger_writes=0, drift_cells=0)
    for line, (mode, order) in zip(rows, expected):
        fields = line.split()
        row = fields[:3] + [int(value) for value in fields[3:]]
        want = oracle(mode, order)
        if row != want:
            raise ValueError(f"mismatched trace\nexpected {want}\nobserved {row}")
        _, _, phase, start, _, before, after, final_cell, moving, residual, *_ = row
        totals["started"] += start >= 0
        totals["cancelled_before_start"] += phase == "cancelled"
        totals["interrupted"] += phase == "interrupted"
        totals["verified"] += phase == "verified"
        totals["moving_at_trigger"] += moving
        totals["cancelled_after_arrival"] += phase == "interrupted" and moving == 0
        totals["still_moving_after_trigger"] += residual
        totals["post_trigger_writes"] += after - before
        totals["drift_cells"] += abs(final_cell - before)
    return totals


def run(root, args, *, check=False):
    env = dict(os.environ, DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(root / "nuget"), TEMP=str(root), TMP=str(root), TMPDIR=str(root))
    proc = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=120, env=env)
    output = proc.stdout.decode("utf8", "replace")
    match = re.search(r"GAMECUE_MOTION checks=([1-9][0-9]*)", output)
    if proc.returncode or "ERROR:" in output or "instances leaked" in output or (check and not match):
        raise RuntimeError(f"{Path(args[0]).name} failed\n{output[-3500:]}")
    if check:
        return int(match.group(1))


def csharp(root, kit):
    shutil.copytree(kit / "CSharp/Runtime", root / "Runtime")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", root / "speech.bin")
    shutil.copyfile(kit / "CSharp/Samples/Courier.cs", root / "Courier.cs")
    shutil.copyfile(HERE / "tests/MotionChecks.cs", root / "MotionChecks.cs")


def unity(root, kit, editor):
    csharp(root, kit)
    data = editor.parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(path) for path in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    run(root, [*compiler, "-target:library", "-out:LSM.GameAI.dll", *sorted((root / "Runtime").glob("*.cs"))])
    run(root, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-out:Checks.exe", "Courier.cs", "MotionChecks.cs"])
    return run(root, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"], check=True)


def dotnet(root, kit, sdk):
    csharp(root, kit)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Motion.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
 <PropertyGroup>
  <OutputType>Exe</OutputType>
  <TargetFramework>net10.0</TargetFramework>
  <LangVersion>8.0</LangVersion>
  <ImplicitUsings>disable</ImplicitUsings>
  <Nullable>disable</Nullable>
  <UseSharedCompilation>false</UseSharedCompilation>
 </PropertyGroup>
</Project>""", "utf8")
    isolated = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run(root, [sdk, "restore", "Motion.csproj", "--configfile", "NuGet.Config", *isolated])
    run(root, [sdk, "build", "Motion.csproj", "-c", "Release", "--no-restore", "-warnaserror", *isolated])
    return run(root, [sdk, "bin/Release/net10.0/Motion.dll"], check=True)


def godot(root, kit, engine):
    shutil.copytree(kit / "Godot/addons", root / "addons")
    shutil.copyfile(kit / "Godot/samples/courier.gd", root / "courier.gd")
    shutil.copyfile(HERE / "tests/motion_checks.gd", root / "motion_checks.gd")
    (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="GameCue Motion"\n', "utf8")
    return run(root, [engine, "--headless", "--path", root, "--log-file", root / "test.log",
                      "--script", "res://motion_checks.gd"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    parser.add_argument("--scratch", type=Path, help="Existing parent for temporary test projects")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console")
    parser.add_argument("--editor", type=Path, help="Unity.exe on Windows, compiler and Mono only")
    parser.add_argument("--dotnet", type=Path, help="Path to .NET 10 SDK dotnet")
    parser.add_argument("--out", type=Path, help="Optional new JSON report")
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("choose at least one of --engine, --editor or --dotnet")
    kit = args.kit.resolve(strict=True)
    results = {}
    for name, test, host in [("godot", godot, args.engine), ("unity_mono", unity, args.editor),
                             ("dotnet", dotnet, args.dotnet)]:
        if host:
            with TemporaryDirectory(dir=args.scratch, prefix="gamecue-motion-") as work:
                root = Path(work).resolve()
                (root / "orders.txt").write_text("".join(f"{m} {s}\n" for m, s in orders()), "utf8")
                checks = test(root, kit, host.resolve(strict=True))
                results[name] = dict(checks=checks, **validate(root / "traces.txt"))
                print(name, json.dumps(results[name]), flush=True)
    if args.out:
        with args.out.open("x", encoding="utf8") as output:
            json.dump(results, output, indent=2)
            output.write("\n")


if __name__ == "__main__":
    main()
