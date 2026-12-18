"""Exercise the package contents in a clean room. Never execute an arbitrary archive."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import export_engines as packages
from export_engines import require

OK = "GAMECUE_DESK_OK 2 languages"
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <EnableDefaultItems>false</EnableDefaultItems>
    <LangVersion>8.0</LangVersion>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="Runtime/**/*.cs" />
    <Compile Include="Samples~/GameCue/LabelDesk.cs" />
    <Compile Include="Probe.cs" />
  </ItemGroup>
</Project>
"""


def write_tree(root, values):
    for key, data in values.items():
        require(packages.safe_name(key), key)
        path = root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)


def execute(root, *args, marker=None, env=None):
    result = subprocess.run(args, cwd=root, text=True, encoding="utf-8", errors="replace",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180, env=env)
    if (result.returncode or marker and marker not in result.stdout
            or "SCRIPT ERROR:" in result.stdout or "ERROR:" in result.stdout):
        raise RuntimeError(result.stdout[-2200:] or "Engine exited before the probe finished")


def unity(root, packed, editor):
    # The standalone runner uses the exact exported samples. Imported samples
    # belong to the game, and must compile outside the runtime assembly.
    write_tree(root, packages.subset(packed, "package/"))
    shutil.copyfile(HERE / "engines/Probe.cs", root / "Probe.cs")
    shutil.copyfile(HERE.parent / "NuGet.Config", root / "NuGet.Config")
    (root / "GameCueCheck.csproj").write_text(PROJECT, "utf-8")
    model = root / "Runtime/Resources/GameCueLab.bytes"
    execute(root, "dotnet", "build", "GameCueCheck.csproj", "-c", "Release", "--nologo",
            "-p:RestoreConfigFile=" + str(root / "NuGet.Config"))
    execute(root, "dotnet", root / "bin/Release/net10.0/GameCueCheck.dll", model, marker=OK)
    print("Passed .NET runtime and sample desk from UPM")
    if editor is None:
        return
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    engine = data / "Managed/UnityEngine"
    sdk = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll", "-nologo",
           "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
           "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
           "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    sdk.extend("-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    scripts = root / "Samples~/GameCue"
    modules = ("Core", "IMGUI", "TextRendering")
    unity_refs = ["-r:" + str(engine / f"UnityEngine.{name}Module.dll") for name in modules]
    execute(root, *sdk, "-target:library", "-out:LSM.GameAI.dll", *sorted((root / "Runtime").rglob("*.cs")))
    execute(root, *sdk, "-target:library", "-out:Examples.dll", "-r:LSM.GameAI.dll",
            *unity_refs, *sorted(scripts.glob("*.cs")))
    execute(root, *sdk, "-target:exe", "-out:Probe.exe", "-r:LSM.GameAI.dll", scripts / "LabelDesk.cs", "Probe.cs")
    execute(root, data / "MonoBleedingEdge/bin/mono.exe", root / "Probe.exe", model, marker=OK)
    print("Passed Unity 2022.3 Windows compiler and Mono sample. Not an Editor or Player run.")


def godot(root, groups, engine):
    engine = engine.resolve(strict=True)
    for fresh in (True, False):
        dest = root / ("blank" if fresh else "sample")
        data = dict(groups[packages.GODOT if fresh else packages.EXAMPLE])
        if fresh:
            data["project.godot"] = b'config_version=5\n[application]\nconfig/name="GameCue test"\n'
            data["samples/label_desk.gd"] = groups[packages.EXAMPLE]["samples/label_desk.gd"]
        write_tree(dest, data)
        script = (HERE / "engines/probe.gd").read_text("utf-8")
        declarations = [f'const Script{i} := preload("res://{name}")'
                        for i, name in enumerate(sorted(data)) if name.endswith(".gd")]
        (dest / "Probe.gd").write_text(script.replace("extends SceneTree", "extends SceneTree\n"
                                                     + "\n".join(declarations), 1), "utf-8")
        home = dest.parent / "prefs"
        home.mkdir(exist_ok=True)
        env = dict(os.environ, APPDATA=str(home), LOCALAPPDATA=str(home), HOME=str(home),
                   XDG_CONFIG_HOME=str(home), XDG_DATA_HOME=str(home), XDG_CACHE_HOME=str(home))
        cmd = (engine, "--headless", "--path", dest)
        execute(dest, *cmd, "--import", env=env)
        execute(dest, *cmd, "--script", "res://Probe.gd", marker=OK, env=env)
        if not fresh:
            for path in sorted(data):
                if path.endswith(".tscn"):
                    execute(dest, *cmd, "--quit-after", "4", "res://" + path, env=env)
        print("Passed Godot", "fresh project" if fresh else "standalone sample scenes")


def reject_mistakes(groups):
    # These are mutations of the package inventory, never engine inputs.
    for name in (".", "..", "/absolute", "../outside", "x//y", "x/./y", "x\\y", "X:/outside", "x\ny"):
        require(not packages.safe_name(name), "Invalid archive name accepted")
    try:
        packages.put({"Reader.cs": b""}, "READER.cs", b"")
    except ValueError:
        pass
    else:
        raise ValueError("Case-only collision allowed")
    for name, files in groups.items():
        # A single changed byte or a missing file must break the check.
        raw = packages.archive_bytes(name, files)
        correct = dict(files)
        first = min(files)
        for broken in ({**correct, first: correct[first] + b"!"}, {k: v for k, v in files.items() if k != first}):
            try:
                packages.verify_archive(name, raw, broken)
            except ValueError:
                continue
            raise ValueError("Accepted modified contents for " + name)
    print("Rejected invalid paths, case collisions and changed or missing files")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True, help="New archive directory")
    cli.add_argument("--engine", type=Path, help="Optional Godot 4.8 executable")
    cli.add_argument("--editor", type=Path, help="Optional Unity 2022.3 Windows editor path for Roslyn and Mono")
    args = cli.parse_args()
    packages.export(args.kit, args.out)
    packages.export(args.kit, args.out, check=True)
    groups = packages.prepare(args.kit)
    # Comparing each archive entry with the expected bytes avoids extracting
    # links, metadata, absolute paths or other archive-supplied instructions.
    reject_mistakes(groups)
    for name, files in groups.items():
        packages.verify_archive(name, (args.out / name).read_bytes(), files)
    with TemporaryDirectory(prefix="gamecue-kit-") as tmp:
        root = Path(tmp).resolve()
        unity(root / "unity", groups[packages.UNITY], args.editor)
        if args.engine:
            godot(root, groups, args.engine)


if __name__ == "__main__":
    main()
