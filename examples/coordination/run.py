"""Run the offline terminal example in C# and optionally Godot 4.8."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(command, env):
    process = subprocess.run(command, cwd=ROOT, env=env, timeout=90, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    output = process.stdout
    if process.returncode or "ERROR:" in output:
        raise SystemExit(output or f"{command[0]} exited {process.returncode}")
    return [line.strip() for line in output.splitlines() if " -> " in line]


def managed(stage):
    env = dict(os.environ, DOTNET_CLI_HOME=str(stage), NUGET_PACKAGES=str(stage / ".nuget"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="0",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="0")
    run(["dotnet", "build", HERE / "Coordination.csproj", "-c", "Release", "--configfile",
         ROOT / "NuGet.Config", "--artifacts-path", stage, "--disable-build-servers",
         "-p:NuGetAudit=false", "-p:UseSharedCompilation=false"], env)
    return run(["dotnet", stage / "bin/Coordination/release/Coordination.dll"], env)


def godot(stage, executable):
    project = stage / "room"
    addons = project / "addons/gamecue_ai"
    addons.mkdir(parents=True)
    for script in (ROOT / "godot/addons/gamecue_ai").glob("*.gd"):
        shutil.copyfile(script, addons / script.name)
    shutil.copyfile(HERE / "main.gd", project / "main.gd")
    (project / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    env = dict(os.environ, APPDATA=str(stage), XDG_DATA_HOME=str(stage), XDG_CONFIG_HOME=str(stage),
               XDG_CACHE_HOME=str(stage), HOME=str(stage))
    return run([executable, "--headless", "--path", project, "--log-file", stage / "godot.log",
                "--quit-after", "90", "--script", "res://main.gd"], env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", help="Add Godot using its console executable")
    parser.add_argument("--godot-only", action="store_true", help="Skip .NET when using --godot")
    args = parser.parse_args()
    if args.godot_only and not args.godot:
        parser.error("--godot-only requires --godot")
    artifacts = ROOT / ".artifacts"
    artifacts.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=artifacts, prefix="coordination-") as scratch:
        stage = Path(scratch)
        results = {}
        if not args.godot_only:
            results["C#"] = managed(stage)
        if args.godot:
            results["Godot"] = godot(stage, shutil.which(args.godot) or Path(args.godot).resolve())
        trace = next(iter(results.values()))
        if len(trace) != 6 or any(lines != trace for lines in results.values()):
            raise SystemExit(f"Unexpected example output {results}")
        print(*trace, sep="\n")
        print("Passed", " + ".join(results))


if __name__ == "__main__":
    main()
