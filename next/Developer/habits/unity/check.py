"""Compile the adapter and inspector with Unity's Windows toolchain. Run managed checks only."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def check(kit, data, root):
    runtime = kit / "CSharp/Runtime"
    sources = [runtime / (name + ".cs") for name in (
        "StoryAdvisor", "StoryWorker", "LocalStoryWire", "GesturePlayer", "GestureWeights",
        "GestureRecollection")]
    sources.extend((HERE.parents[1] / "direction/runtime/GestureDirection.cs",
                    HERE.parent / "runtime/GestureHabits.cs",
                    HERE.parent / "retention/runtime/GestureRetention.cs"))
    sample = [HERE / "sample/FerryMotion.cs", HERE / "sample/GameCueFerry.cs"]
    inspector = HERE / "sample/Editor/GameCueFerryEditor.cs"
    managed = data / "Managed/UnityEngine"
    net = data / "NetStandard"
    env = dict(os.environ, TEMP=str(root), TMP=str(root), TMPDIR=str(root), HOME=str(root),
               USERPROFILE=str(root), APPDATA=str(root), LOCALAPPDATA=str(root),
               DOTNET_CLI_HOME=str(root), MONO_PATH=str(managed), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false")

    def run(*args):
        result = subprocess.run(args, cwd=root, env=env, timeout=60, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        output = result.stdout.decode("utf-8-sig", "replace")
        if result.returncode:
            raise RuntimeError(f"{Path(args[0]).name} failed\n{output[-2800:]}")
        return output

    def refs(paths):
        return ["-r:" + str(p) for p in sorted(paths)]

    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll"),
                *refs((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    run(*compiler, "-target:library", "-out:LSM.GameAI.dll", *sources)
    compiler += ["-r:LSM.GameAI.dll", *refs(managed.glob("UnityEngine*.dll"))]
    run(*compiler, "-target:library", "-out:Ferry.dll", *sample)
    compiler += ["-define:UNITY_EDITOR;UNITY_EDITOR_WIN", *refs(managed.glob("UnityEditor*.dll"))]
    run(*compiler, "-target:library", "-out:Ferry.PlayMode.dll", *sample)
    run(*compiler, "-target:library", "-out:Ferry.Editor.dll", "-r:Ferry.PlayMode.dll", inspector)
    # Recompile together to exercise internal pose ownership and the actual rehearsal provider.
    run(*compiler, "-target:exe", "-out:Checks.exe", *sample, inspector, HERE / "tests/FerryChecks.cs")
    result = run(data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe", HERE.parent / "studio/studio.gch")
    if "FERRY PASS " not in result:
        raise ValueError(result[-900:])
    print(result.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="DevKit root containing CSharp/Runtime")
    parser.add_argument("--editor", type=Path, required=True, help="Unity 2022.3 Editor folder or Unity.exe")
    parser.add_argument("--scratch", type=Path, required=True, help="Temporary work parent")
    args = parser.parse_args()
    editor = args.editor.resolve(strict=True)
    data = (editor if editor.is_dir() else editor.parent) / "Data"
    args.scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.scratch.resolve(), prefix="ferry-") as root:
        check(args.kit.resolve(strict=True), data, Path(root))


if __name__ == "__main__":
    main()
