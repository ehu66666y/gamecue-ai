"""Run the umbrella counter locally in temporary projects using installed hosts."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def run(root, args, *, check=False):
    env = dict(os.environ, DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(root / "nuget"), TEMP=str(root), TMP=str(root), TMPDIR=str(root))
    proc = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=120, env=env)
    output = proc.stdout.decode("utf8", "replace")
    match = re.search(r"RAIN_COUNTER checks=([1-9][0-9]*)", output)
    if proc.returncode or "ERROR:" in output or "instances leaked" in output or (check and not match):
        raise RuntimeError(f"{Path(args[0]).name} failed\n{output[-3500:]}")
    if check:
        return int(match.group(1))


def csharp(root, kit):
    shutil.copytree(kit / "CSharp/Runtime", root / "Runtime")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", root / "speech.bin")
    for f in ("UmbrellaCounter.cs", "UmbrellaLayout.cs"):
        shutil.copyfile(kit / "CSharp/Samples" / f, root / f)
    shutil.copyfile(HERE / "tests/UmbrellaChecks.cs", root / "UmbrellaChecks.cs")


def unity(root, kit, editor):
    csharp(root, kit)
    shutil.copyfile(kit / "CSharp/Samples/GameCueUmbrellas.cs", root / "GameCueUmbrellas.cs")
    data = editor.parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(path) for path in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    modules = ["CoreModule", "IMGUIModule", "TextRenderingModule"]
    refs = ["-r:" + str(data / f"Managed/UnityEngine/UnityEngine.{name}.dll") for name in modules]
    run(root, [*compiler, "-target:library", "-out:LSM.GameAI.dll", *sorted((root / "Runtime").glob("*.cs"))])
    run(root, [*compiler, "-target:library", *refs, "-r:LSM.GameAI.dll", "-out:Counter.dll",
               "UmbrellaCounter.cs", "UmbrellaLayout.cs", "GameCueUmbrellas.cs"])
    run(root, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-r:Counter.dll",
               "-out:Checks.exe", "UmbrellaChecks.cs"])
    return run(root, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"], check=True)


def dotnet(root, kit, sdk):
    csharp(root, kit)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Counter.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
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
    run(root, [sdk, "restore", "Counter.csproj", "--configfile", "NuGet.Config", *isolated])
    run(root, [sdk, "build", "Counter.csproj", "-c", "Release", "--no-restore", "-warnaserror", *isolated])
    return run(root, [sdk, "bin/Release/net10.0/Counter.dll"], check=True)


def godot(root, kit, engine):
    shutil.copytree(kit / "Godot", root, dirs_exist_ok=True)
    shutil.copyfile(HERE / "tests/umbrella_checks.gd", root / "umbrella_checks.gd")
    (root / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Rain Lane"\nrun/main_scene="res://samples/umbrella_counter.tscn"\n'
        '[display]\nwindow/size/viewport_width=960\nwindow/size/viewport_height=620\n', "utf8")
    host = [engine, "--headless", "--path", root, "--log-file", root / "test.log"]
    run(root, [*host, "--quit-after", "3"])
    return run(root, [*host, "--script", "res://umbrella_checks.gd"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    parser.add_argument("--scratch", type=Path, help="Existing parent for temporary test projects")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console")
    parser.add_argument("--editor", type=Path, help="Unity.exe on Windows, compiler and Mono only")
    parser.add_argument("--dotnet", type=Path, help="Path to .NET 10 SDK dotnet")
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("choose at least one of --engine, --editor or --dotnet")
    kit = args.kit.resolve(strict=True)
    a = (kit / "Godot/samples/rain_lane.png").read_bytes()
    b = (kit / "CSharp/Resources/GameCueRainLane.png").read_bytes()
    if a != b or a[16:24] != bytes.fromhex("0000038800000168"):
        raise ValueError("Expected matching 904 by 360 artwork")
    for name, test, host in [("Godot", godot, args.engine), ("Unity compile and Mono", unity, args.editor),
                             (".NET", dotnet, args.dotnet)]:
        if host:
            with TemporaryDirectory(dir=args.scratch, prefix="rain-lane-") as work:
                count = test(Path(work).resolve(), kit, host.resolve(strict=True))
                print(f"{name} passed ({count} checks)", flush=True)


if __name__ == "__main__":
    main()
