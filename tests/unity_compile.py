"""Windows Unity 2022.3 compile check. Does not launch an editor or run a player."""
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packages/com.lsm.gameai"


def build(editor):
    data = Path(editor).resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    engine = data / "Managed/UnityEngine"
    out = ROOT / ".artifacts/unity-compile"
    out.mkdir(exist_ok=True, parents=True)
    common = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
              "-nologo", "-noconfig", "-nostdlib", "-target:library", "-langversion:8.0",
              "-warnaserror+", "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    common += ["-r:" + str(dll) for dll in (net / "compat/2.1.0/shims/netfx").glob("*.dll")]

    def compile_library(name, sources, references=()):
        destination = out / (name + ".dll")
        args = [*common, "-out:" + str(destination), *["-r:" + str(r) for r in references], *sources]
        subprocess.run(args, check=True, cwd=ROOT)
        print("Compiled", name)
        return destination

    runtime = compile_library("LSM.GameAI", sorted((PACK / "Runtime").glob("*.cs")))
    references = [runtime, engine / "UnityEngine.CoreModule.dll", engine / "UnityEngine.JSONSerializeModule.dll"]
    references.extend([engine / "UnityEngine.AIModule.dll", engine / "UnityEngine.PhysicsModule.dll"])
    harbor = compile_library("Harbor", sorted((PACK / "Samples~/Harbor").glob("*.cs")), references)
    compile_library("Editor.Smoke", [ROOT / "tests/unity/Smoke.cs"],
                    [*references, harbor, *engine.glob("UnityEditor.*Module.dll")])
    mono = data / "MonoBleedingEdge/bin/mono.exe"
    probe = out / "MonoSmoke.exe"
    args = [s for s in common if s != "-target:library"]
    subprocess.run([*args, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                    ROOT / "tests/unity/MonoSmoke.cs"], check=True, cwd=ROOT)
    subprocess.run([mono, probe], cwd=out, check=True, timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--editor", required=True, help="Path to an existing Windows Unity 2022.3 editor")
    build(parser.parse_args().editor)
