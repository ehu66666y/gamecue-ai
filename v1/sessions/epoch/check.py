"""Exercise session boundaries offline in a fresh directory, without modifying the kit."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
CS = "CSharp/Runtime/"
GD = "Godot/addons/gamecue_reader/"


def patch(root):
    spec = importlib.util.spec_from_file_location("epoch", HERE / "install.py")
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    paths = (CS + "DialoguePort.cs", CS + "SpeechReader.cs", GD + "dialogue_port.gd", GD + "speech_reader.gd")
    files = {key: (root / key).read_bytes() for key in paths}

    def replace(data, name, old, new):
        if data[name].count(old.encode()) != 1:
            raise ValueError(f"Expected a unique anchor in {name}: {old[:70]}")
        data[name] = data[name].replace(old.encode(), new.encode())

    installer.install(files, CS, GD, replace)
    for key, raw in files.items():
        (root / key).write_bytes(raw)


def run(cwd, args, log, marker=""):
    home = cwd.parent / "scratch"
    home.mkdir(exist_ok=True)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_HOME=str(home),
               DOTNET_NOLOGO="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(home / "nuget"), TEMP=str(home), TMP=str(home), APPDATA=str(home))
    proc = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    output = proc.stdout.decode("utf8", "replace").lstrip("\ufeff").replace("\r\n", "\n")
    (cwd.parent / (log + ".log")).write_text(output, encoding="utf8")
    if proc.returncode or "ERROR:" in output or marker not in output:
        raise RuntimeError(f"{log} failed\n{output[-2200:]}")
    if marker:
        print(log, next(line for line in output.splitlines() if marker in line))


def unity(folder, editor):
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(path) for path in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    sources = sorted(path.relative_to(folder) for path in (folder / "Runtime").glob("*.cs"))
    run(folder, [*compiler, "-target:library", "-out:Runtime.dll", *sources], "mono-runtime")
    run(folder, [*compiler, "-target:exe", "-r:Runtime.dll", "-out:Epoch.exe", "Epoch.cs"], "mono-driver")
    run(folder, [data / "MonoBleedingEdge/bin/mono.exe", "Epoch.exe"], "mono", "EPOCH PASS ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="Generated DevKit directory")
    parser.add_argument("--out", type=Path, required=True, help="Fresh test directory")
    parser.add_argument("--patch", action="store_true", help="Install this layer in the copy of an unpatched kit")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 Unity.exe, compiler and Mono only")
    args = parser.parse_args()
    root, kit = args.out.resolve(), args.kit.resolve(strict=True)
    if root.is_relative_to(kit):
        raise ValueError("Test output must be outside the supplied kit")
    root.mkdir(parents=True)
    cs, gd = root / "CSharp", root / "Godot"
    shutil.copytree(kit / CS, root / CS)
    shutil.copytree(kit / "Godot/addons", gd / "addons")
    if args.patch:
        patch(root)
    lines = json.loads((HERE / "examples.json").read_bytes())
    if len(lines) != 5 or any(not isinstance(s, str) or len(s.splitlines()) != 1 for s in lines):
        raise ValueError("Expected five single-line prompts")
    (cs / "lines.txt").write_text("\n".join(lines), encoding="utf8")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", cs / "speech.bin")
    shutil.copyfile(HERE / "epoch.cs.inc", cs / "Epoch.cs")
    for name in ("Probe.csproj", "NuGet.Config"):
        shutil.copyfile(kit / "probes" / name, cs / name)
    run(cs, ["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config"], "restore")
    run(cs, ["dotnet", "build", "Probe.csproj", "--no-restore", "--disable-build-servers", "-c", "Release"], "build")
    errors = []
    checks = [lambda: run(cs, ["dotnet", "bin/Release/net10.0/Probe.dll"], "dotnet", "EPOCH PASS ")]
    if args.engine:
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Epoch"\n', encoding="utf8")
        shutil.copyfile(HERE / "epoch.gd.inc", gd / "epoch.gd")
        shutil.copyfile(cs / "lines.txt", gd / "lines.txt")
        checks.append(lambda: run(gd, [args.engine.resolve(strict=True), "--headless", "--path", gd,
                                     "--log-file", gd / "test.log", "--script", "res://epoch.gd"],
                                  "godot", "EPOCH PASS "))
    if args.editor:
        checks.append(lambda: unity(cs, args.editor))
    for check in checks:
        try:
            check()
        except RuntimeError as exc:
            errors.append(str(exc))
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
