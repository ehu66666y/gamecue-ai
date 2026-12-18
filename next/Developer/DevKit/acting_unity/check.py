"""Compile the real Unity sample and exercise the engine-independent director on Unity Mono."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SOURCES = ("story/runtime/StoryAdvisor.cs", "stage/runtime/StoryWorker.cs",
           "recollection/runtime/GestureRecollection.cs", "local_story/runtime/LocalStory.cs",
           "local_story/runtime/LocalStoryWire.cs",
           "gesture/runtime/GesturePlayer.cs", "gesture/runtime/GestureWeights.cs",
           "acting_unity/runtime/LanternDirector.cs")


def sources(kit):
    if kit is None and (HERE / "sample/GameCueLantern.cs").is_file():
        return [HERE.parent / name for name in SOURCES], [HERE / "sample/GameCueLantern.cs"]
    kit = (kit or HERE.parent / "CSharp").resolve(strict=True)
    if (kit / "CSharp").is_dir():
        kit = kit / "CSharp"
    runtime = sorted((kit / "Runtime").glob("*.cs"))
    samples = sorted((kit / "Samples").glob("*.cs"))
    if not all(kit / "Runtime" / Path(name).name in runtime for name in SOURCES) or \
            kit / "Samples/GameCueLantern.cs" not in samples:
        raise ValueError("Expected an integrated CSharp kit with its runtime and samples")
    return runtime, samples


def run(args, root):
    editor = args.editor.resolve(strict=True)
    data = (editor if editor.is_dir() else editor.parent) / "Data"
    managed = data / "Managed/UnityEngine"
    net = data / "NetStandard"
    env = dict(os.environ, TEMP=str(root), TMP=str(root), TMPDIR=str(root), MONO_PATH=str(managed),
               APPDATA=str(root), LOCALAPPDATA=str(root), HOME=str(root), USERPROFILE=str(root),
               DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")

    def execute(command):
        result = subprocess.run(command, cwd=root, env=env, timeout=65, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        text = result.stdout.decode("utf-8-sig", "replace")
        if result.returncode:
            raise RuntimeError(f"{Path(command[0]).name} failed\n{text[-2800:]}")
        return text

    runtime, samples = sources(args.kit)
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler += ["-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    execute([*compiler, "-target:library", "-out:LSM.GameAI.dll", *runtime])
    refs = ["-r:" + str(p) for p in sorted(managed.glob("UnityEngine*.dll"))]
    # Compile checks in the sample assembly so they can exercise the internal weight owner.
    execute([*compiler, "-target:exe", "-r:LSM.GameAI.dll", *refs, "-out:Checks.exe",
             *samples, HERE / "tests/LanternChecks.cs"])
    command = [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"]
    if args.worker:
        command.append(args.worker.resolve(strict=True))
    result = execute(command)
    report = dict(host="Unity Roslyn + Mono", runtime_files=len(runtime), sample_files=len(samples),
                  play_mode=False, game_camera=False, trials=[])
    for row in result.splitlines():
        if row.startswith("LANTERN\t"):
            _, kind, *values = row.split("\t")
            if kind == "case":
                name, decision, elapsed, polls, peak = values
                report["trials"].append(dict(name=name, decision=decision, elapsed_ms=int(elapsed),
                                              polls=int(polls), peak_milli=int(peak)))
            elif kind == "cast":
                raise_ms, still_ms, survivor_ms = map(int, values)
                report["shared_cast"] = dict(actors=2, queues=1, raise_ms=raise_ms, still_ms=still_ms,
                                             survivor_raise_ms=survivor_ms, stale_receipts_rejected=True)
            elif kind == "views":
                report["view_policy_checks"] = int(values[0])
            elif kind == "weekly":
                checks, calls = map(int, values)
                report["weekly"] = dict(checks=checks, stub_requests=calls, weeks=8,
                                        snapshots=["GCM1", "L1", "L2"], explicit_still_receipt=True)
            elif kind == "weekly_cpu":
                decision, elapsed, receipts = values
                report["weekly_cpu"] = dict(decision=decision, elapsed_ms=int(elapsed),
                                            days_after_restore=7, receipts=int(receipts))
            elif kind == "done":
                report["checks"] = int(values[0])
    if (not report.get("view_policy_checks") or not report.get("checks") or not report.get("weekly") or len(report["trials"]) != (6 if args.worker else 0)
            or bool(args.worker) != ("shared_cast" in report) or bool(args.worker) != ("weekly_cpu" in report)):
        raise ValueError(f"Incomplete audit\n{result[-1200:]}")
    if args.worker:
        report["worker_sha256"] = sha256((args.worker / "StoryWorker.exe").read_bytes()).hexdigest()
    if args.out:
        args.out.mkdir()
        with (args.out / "audit.json").open("x", encoding="utf-8", newline="\n") as dest:
            json.dump(report, dest, sort_keys=True, indent=2)
            dest.write("\n")
    print(json.dumps(report, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", type=Path, required=True, help="Unity 2022.3 Editor directory or Unity.exe")
    parser.add_argument("--worker", type=Path, help="trusted GameCueStory directory for the local CPU trials")
    parser.add_argument("--kit", type=Path, help="compile a DevKit root or its CSharp directory")
    parser.add_argument("--scratch", type=Path, help="existing temporary parent directory")
    parser.add_argument("--out", type=Path, help="unused directory for audit.json")
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as work:
        run(args, Path(work).resolve())


if __name__ == "__main__":
    main()
