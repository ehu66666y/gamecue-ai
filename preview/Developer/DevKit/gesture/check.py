"""Rebuild, evaluate and optionally replay the additive gesture model on installed hosts."""
import argparse
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / p) for p in ("tests", "authoring", "data")]
import evaluate
import scenarios


def runtime(godot):
    if (HERE / "runtime").is_dir():
        return HERE / "runtime"
    return HERE.parent / ("Godot/addons/gamecue_reader" if godot else "CSharp/Runtime")


def verify_weights(model):
    for path in (runtime(False) / "GestureWeights.cs", runtime(True) / "gesture_weights.gd"):
        encoded = "".join(re.findall(r'"([a-zA-Z0-9+/=]+)"', path.read_text("utf8")))
        if b64decode(encoded, validate=True) != model:
            raise ValueError(f"{path.name}: embedded model does not match the training set")


def run(root, args, marker=""):
    env = dict(os.environ, TEMP=str(root), TMP=str(root), APPDATA=str(root), LOCALAPPDATA=str(root),
               DOTNET_CLI_HOME=str(root), DOTNET_CLI_TELEMETRY_OPTOUT="1", NUGET_PACKAGES=str(root / "nuget"),
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false")
    process = subprocess.run(args, cwd=root, env=env, timeout=90, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
    log = process.stdout.decode("utf8", "replace")
    invalid = any(word in log for word in ("ERROR:", "leaked at exit", "SCRIPT ERROR"))
    if process.returncode or invalid or (marker and log.replace("\ufeff", "").splitlines().count(marker) != 1):
        raise RuntimeError(f"{Path(args[0]).name} failed\n{log[-2200:]}")


def compile_mono(root, editor):
    data = editor.parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll", "-nologo",
                "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+", "-checked+",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    run(root, [*compiler, "-target:library", "-out:Gesture.dll", "GesturePlayer.cs", "GestureWeights.cs"])
    run(root, [*compiler, "-target:exe", "-out:Test.exe", "-r:Gesture.dll", "GestureChecks.cs"])
    return [data / "MonoBleedingEdge/bin/mono.exe", root / "Test.exe"]


def compile_dotnet(root, tool):
    (root / "NuGet.Config").write_text(
        "<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Test.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>8.0</LangVersion>
    <CheckForOverflowUnderflow>true</CheckForOverflowUnderflow>
    <UseSharedCompilation>false</UseSharedCompilation>
    <ImportDirectoryBuildProps>false</ImportDirectoryBuildProps>
    <ImportDirectoryBuildTargets>false</ImportDirectoryBuildTargets>
  </PropertyGroup>
</Project>""", "utf8")
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run(root, [tool, "restore", "Test.csproj", "--configfile", "NuGet.Config", *opts])
    run(root, [tool, "build", "Test.csproj", "--no-restore", "-c", "Release", "-warnaserror", *opts])
    return [tool, root / "bin/Release/net10.0/Test.dll"]


def replay(host, tool, scratch, profiles, cases, expected):
    root = scratch / host
    root.mkdir()
    for name, body in profiles.items():
        (root / (name + ".bytes")).write_bytes(body)
    (root / "cases.csv").write_bytes(("\n".join(cases) + "\n").encode())
    src = runtime(host == "godot")
    if host == "godot":
        target = root / "addons/gamecue_reader"
        target.mkdir(parents=True)
        for name in ("gesture_player.gd", "gesture_weights.gd"):
            shutil.copyfile(src / name, target / name)
        shutil.copyfile(HERE / "tests/gesture_checks.gd", root / "gesture_checks.gd")
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Gesture"\n', "utf8")
        launch = [tool, "--headless", "--path", root, "--log-file", root / "log.txt",
                  "--script", "res://gesture_checks.gd", "--quit-after", "4"]
    else:
        for name in ("GesturePlayer.cs", "GestureWeights.cs"):
            shutil.copyfile(src / name, root / name)
        shutil.copyfile(HERE / "tests/GestureChecks.cs", root / "GestureChecks.cs")
        launch = (compile_mono if host == "unity_mono" else compile_dotnet)(root, tool)
    run(root, launch, f"GESTURE_OK {len(cases)}")
    actual = (root / "trace.bin").read_bytes()
    if len(actual) != len(expected):
        raise ValueError(f"{host}: incomplete trace")
    if actual != expected:
        j = next(i for i in range(len(actual)) if actual[i] != expected[i]) // 6
        result = struct.unpack_from("<f??", actual, j * 6)
        wanted = struct.unpack_from("<f??", expected, j * 6)
        raise ValueError(f"{host} line {j+1} {cases[j]}: expected {wanted}, got {result}")
    return sha256(actual).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "editor", "dotnet", "scratch", "out"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("choose an unused output")
    with TemporaryDirectory(prefix="gesture-", dir=args.scratch) as temp:
        scratch = Path(temp).resolve()
        data = HERE / "data"
        model, custom, heldout, report = evaluate.prepare(data)
        verify_weights(model)
        report["rejected_inputs"] = evaluate.reject_bad_inputs(data, scratch)
        report["model_sha256"] = sha256(model).hexdigest()
        report["custom_sha256"] = sha256(custom).hexdigest()
        profiles = scenarios.profiles(model, custom)
        cases, expected = scenarios.create(profiles, heldout)
        report["operations_per_host"] = len(cases)
        report["host_traces"] = {}
        for name, tool in (("godot", args.engine), ("unity_mono", args.editor), ("dotnet", args.dotnet)):
            if tool:
                report["host_traces"][name] = replay(name, tool.resolve(strict=True), scratch,
                                                     profiles, cases, expected)
        output = json.dumps(report, sort_keys=True, indent=2)
        print(output)
        if args.out:
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                f.write(output + "\n")


if __name__ == "__main__":
    main()
