"""Run the stock desk in a disposable project. Uses installed hosts only."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent


def run(root, args, *, marker=False):
    env = dict(os.environ, DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(root / "nuget"), TEMP=str(root), TMP=str(root), TMPDIR=str(root))
    proc = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=180, env=env)
    out = proc.stdout.decode("utf8", "replace")
    match = re.search(r"GAMECUE_ENTRY checks=([1-9][0-9]*)", out)
    if proc.returncode or "ERROR:" in out or (marker and not match):
        raise RuntimeError(f"{Path(args[0]).name} failed\n{out[-3200:]}")
    if marker:
        return int(match.group(1))


def csharp(root, kit):
    shutil.copytree(kit / "CSharp/Runtime", root / "Runtime")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", root / "speech.bin")
    shutil.copyfile(kit / "CSharp/Samples/LabelDesk.cs", root / "LabelDesk.cs")
    shutil.copyfile(HERE / "tests/EntryChecks.cs", root / "EntryChecks.cs")


def unity(root, kit, editor):
    csharp(root, kit)
    shutil.copyfile(kit / "CSharp/Samples/GameCueDesk.cs", root / "GameCueDesk.cs")
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(path) for path in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    run(root, [*compiler, "-target:library", "-out:LSM.GameAI.dll", *sorted((root / "Runtime").glob("*.cs"))])
    modules = ["CoreModule", "IMGUIModule", "TextRenderingModule"]
    refs = ["-r:" + str(data / f"Managed/UnityEngine/UnityEngine.{name}.dll") for name in modules]
    run(root, [*compiler, "-target:library", "-r:LSM.GameAI.dll", *refs, "-out:Desk.dll",
               "GameCueDesk.cs", "LabelDesk.cs"])
    run(root, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-r:Desk.dll", "-out:Checks.exe", "EntryChecks.cs"])
    return run(root, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"], marker=True)


def dotnet(root, kit, sdk):
    csharp(root, kit)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Desk.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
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
    run(root, [sdk, "restore", "Desk.csproj", "--configfile", "NuGet.Config", *isolated])
    run(root, [sdk, "build", "Desk.csproj", "-c", "Release", "--no-restore", "-warnaserror", *isolated])
    return run(root, [sdk, "bin/Release/net10.0/Desk.dll"], marker=True)


def godot(root, kit, engine):
    shutil.copytree(kit / "Godot", root, dirs_exist_ok=True)
    shutil.copyfile(HERE / "tests/entry_checks.gd", root / "entry_checks.gd")
    (root / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="GameCue Desk"\nrun/main_scene="res://samples/gamecue_desk.tscn"\n', "utf8")
    host = [engine.resolve(strict=True), "--headless", "--path", root, "--log-file", root / "test.log"]
    run(root, [*host, "--quit-after", "3"])
    return run(root, [*host, "--script", "res://entry_checks.gd"], marker=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    parser.add_argument("--scratch", type=Path, help="Parent for temporary test projects")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console")
    parser.add_argument("--editor", type=Path, help="Unity.exe on Windows, compiler and Mono only")
    parser.add_argument("--dotnet", type=Path, help="Path to a .NET 10 SDK dotnet executable")
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("choose at least one of --engine, --editor or --dotnet")
    kit = args.kit.resolve(strict=True)
    for name, test, host in [("Godot scene", godot, args.engine), ("Unity compile and Mono", unity, args.editor),
                             (".NET", dotnet, args.dotnet)]:
        if host:
            with TemporaryDirectory(dir=args.scratch, prefix="gamecue-desk-") as work:
                count = test(Path(work).resolve(), kit, host.resolve(strict=True))
                print(f"{name} passed ({count} checks)", flush=True)


if __name__ == "__main__":
    main()
