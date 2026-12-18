"""Check post-commit undo against the installed reader, offline in fresh directories."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
# Expected forward verification, review, undo verification, level, revision, restore calls.
CASES = {
    (1, 1, 1, 65, 3, 1): "english chinese last_tick unrelated_cancel copy other_world other_actor",
    (1, 1, 1, 42, 5, 1): "newer",
    (0, 0, 0, 65, 1, 0): "cancel_pending",
    (0, 0, 0, 0, 2, 0): "forward_unverified stopped_settlement",
    (1, 0, 0, 0, 2, 0): "opt_out review_denied nested_review double_record foreign_owner no_change "
                         "nested_settlement duplicate_settle record_replay changed_during_review",
    (1, 1, 0, 0, 2, 0): "permission actor_lost opt_out_late generation reset deadline rewind world_ahead "
                         "input cancel_text undo_text stop actor_busy target_busy nested_permission",
    (1, 1, 0, 42, 3, 0): "value",
    (1, 1, 0, 42, 2, 0): "unversioned",
    (1, 1, 0, 0, 4, 0): "aba",
    (1, 1, 0, 0, 4, 1): "late_aba",
    (1, 1, 0, 0, 2, 1): "no_guard failed_restore nested_restore late_denial takeover",
    (1, 1, 0, 65, 3, 1): "missing_ack",
}
EXPECTED = {name: result for result, names in CASES.items() for name in names.split()}


def run(root, args):
    env = dict(os.environ, DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
               NUGET_PACKAGES=str(root / "nuget"), TEMP=str(root), TMP=str(root), TMPDIR=str(root),
               APPDATA=str(root), LOCALAPPDATA=str(root), XDG_DATA_HOME=str(root), XDG_CACHE_HOME=str(root))
    proc = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=120, env=env)
    # Mono may emit one UTF-8 preamble per redirected stream.
    log = proc.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if proc.returncode or "ERROR:" in log or "instances leaked" in log:
        raise RuntimeError(f"{Path(args[0]).name} failed\n{log[:3500]}\n{log[-1000:]}")
    return log


def godot(root, kit, engine):
    shutil.copytree(kit / "Godot/addons", root / "addons")
    for name in ("mixer.gd", "undo_checks.gd"):
        shutil.copyfile(HERE / name, root / name)
    (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Undo checks"\n', "utf8")
    return run(root, [engine, "--headless", "--path", root, "--log-file", root / "test.log",
                      "--script", "res://undo_checks.gd"])


def csharp(root, kit):
    shutil.copytree(kit / "CSharp/Runtime", root / "Runtime")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", root / "speech.bin")
    for name in ("Mixer.cs", "UndoChecks.cs"):
        shutil.copyfile(HERE / name, root / name)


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
    run(root, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-out:Checks.exe", "Mixer.cs", "UndoChecks.cs"])
    return run(root, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"])


def dotnet(root, kit, sdk):
    csharp(root, kit)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (root / "Undo.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
 <PropertyGroup>
  <OutputType>Exe</OutputType>
  <TargetFramework>net10.0</TargetFramework>
  <LangVersion>8.0</LangVersion>
  <UseSharedCompilation>false</UseSharedCompilation>
 </PropertyGroup>
</Project>""", "utf8")
    flags = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run(root, [sdk, "restore", "Undo.csproj", "--configfile", "NuGet.Config", *flags])
    run(root, [sdk, "build", "Undo.csproj", "-c", "Release", "--no-restore", "-warnaserror", *flags])
    return run(root, [sdk, "bin/Release/net10.0/Undo.dll"])


def validate(log):
    if "GAMECUE_UNDO_OK" not in log.splitlines():
        raise RuntimeError("Check did not complete\n" + log[-2000:])
    seen = {}
    for line in log.splitlines():
        if not line.startswith("UNDO "):
            continue
        _, name, *values = line.split()
        result = tuple(map(int, values))
        if name in seen or result != EXPECTED.get(name):
            raise RuntimeError(f"{line}, expected {EXPECTED.get(name)}")
        seen[name] = result
    if missing := EXPECTED.keys() - seen:
        raise RuntimeError(f"Missing cases: {sorted(missing)}")
    return {"passed": len(seen), "verified_restores": sum(r[2] for r in seen.values()),
            "simulated_lost_ack_restore_calls": seen["missing_ack"][5],
            "trace_sha256": hashlib.sha256(json.dumps(seen, sort_keys=True).encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=HERE.parent)
    parser.add_argument("--scratch", type=Path, help="Existing parent for temporary test projects")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console")
    parser.add_argument("--editor", type=Path, help="Unity.exe for bundled Roslyn and Mono only")
    parser.add_argument("--dotnet", type=Path, help=".NET 10 dotnet executable")
    parser.add_argument("--out", type=Path, help="Optional new report")
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("choose at least one of --engine, --editor or --dotnet")
    kit = args.kit.resolve(strict=True)
    results = {}
    for name, check, host in (("godot", godot, args.engine), ("unity_mono", unity, args.editor),
                              ("dotnet", dotnet, args.dotnet)):
        if host:
            with TemporaryDirectory(dir=args.scratch, prefix="gamecue-undo-") as work:
                root = Path(work).resolve()
                (root / "cases.txt").write_bytes(("\n".join(EXPECTED) + "\n").encode())
                results[name] = validate(check(root, kit, host.resolve(strict=True)))
                print(name, json.dumps(results[name]), flush=True)
    if args.out:
        sources = [kit / "CSharp/Runtime/UndoPort.cs", kit / "Godot/addons/gamecue_reader/undo_port.gd",
                   HERE / "Mixer.cs", HERE / "mixer.gd", HERE / "UndoChecks.cs", HERE / "undo_checks.gd",
                   HERE / "check.py"]
        hashes = {path.name: hashlib.sha256(path.read_text("utf8").encode()).hexdigest() for path in sources if path.is_file()}
        with args.out.open("x", encoding="utf8") as output:
            json.dump({"runtimes": results, "cases": list(EXPECTED), "source_sha256_lf": hashes}, output, indent=2)
            output.write("\n")


if __name__ == "__main__":
    main()
