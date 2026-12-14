"""Compile the sensor and run the managed perception harness with an existing Unity 2022.3 installation."""
from pathlib import Path
import argparse
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "packages/com.lsm.gameai"


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--editor", required=True, type=Path, help="Full path to Unity.exe")
    data = args.parse_args().editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    modules = data / "Managed/UnityEngine"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
    with tempfile.TemporaryDirectory(prefix="gamecue-senses-") as work:
        def run(command):
            subprocess.run(command, cwd=work, check=True, timeout=60)

        run([*compiler, "-target:library", "-out:LSM.GameAI.dll", *sorted((PACKAGE / "Runtime").rglob("*.cs"))])
        refs = ["-r:" + str(modules / ("UnityEngine." + name + "Module.dll")) for name in ("Core", "Physics")]
        run([*compiler, "-target:library", "-out:LSM.GameAI.Unity.dll", "-r:LSM.GameAI.dll",
             *refs, PACKAGE / "Components/GameCueSensor.cs"])
        run([*compiler, "-target:exe", "-out:Perception.Tests.exe", "-r:LSM.GameAI.dll",
             ROOT / "tests/perception/Program.cs"])
        run([data / "MonoBleedingEdge/bin/mono.exe", "Perception.Tests.exe"])


if __name__ == "__main__":
    main()
