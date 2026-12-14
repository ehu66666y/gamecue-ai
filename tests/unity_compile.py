"""Compile with Unity 2022.3 Roslyn and run managed probes without opening Unity."""
from pathlib import Path
import argparse
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packages/com.lsm.gameai"


def check_commands(common, mono, runtime, out):
    # Compile both portable SDK suites as one C# 8 probe. Its shared Godot
    # fixtures use project-relative paths, including in an extracted Fit kit.
    entry = out / "LiveCommandEntry.cs"
    entry.write_text("static class LiveCommandEntry { static void Main() { "
                     "LiveCommandSafety.Run(); CommandReaderTests.Run(); } }\n", encoding="utf-8")
    probe = out / "LiveCommandSafety.exe"
    tests = ROOT / "tests/GameAI.Tests"
    subprocess.run([*common, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                    tests / "LiveCommandSafety.cs", tests / "CommandReaderTests.cs", entry],
                   check=True, cwd=ROOT, timeout=60)
    subprocess.run([mono, probe], cwd=ROOT, check=True, timeout=30)
    print("LiveCommandSafety and CommandReaderTests passed on Unity Mono", flush=True)


def build(editor):
    data = Path(editor).resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    engine = data / "Managed/UnityEngine"
    out = ROOT / ".artifacts/unity-compile"
    out.mkdir(exist_ok=True, parents=True)
    common = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
              "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0",
              "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
              "-warnaserror+", "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    common += ["-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]

    def compile_library(name, sources, references=(), *, editor_only=False):
        if not sources:
            raise ValueError("Missing Unity sources for " + name)
        destination = out / (name + ".dll")
        flags = ["-define:UNITY_EDITOR;UNITY_EDITOR_WIN"] if editor_only else []
        args = [*common, "-target:library", *flags, "-out:" + str(destination),
                *["-r:" + str(r) for r in references], *sources]
        subprocess.run(args, check=True, cwd=ROOT, timeout=60)
        print("Compiled", name, flush=True)
        return destination

    # Keep the managed library free of Unity references. A missing asmdef dependency
    # must also fail here, even if all the referenced DLLs happen to be installed.
    built = {}

    def compile_package(folder, name, modules=(), *, editor_only=False):
        directory = PACK / folder
        definition = directory / (name + ".asmdef")
        config = json.loads(definition.read_text("utf-8-sig"))
        if config["name"] != name or not config.get("autoReferenced", True):
            raise ValueError("Assembly must be auto-referenced as " + name)
        references = [built[dependency] for dependency in config.get("references", [])]
        if editor_only and config.get("includePlatforms") != ["Editor"]:
            raise ValueError("Editor assembly must be restricted to Editor: " + str(definition))
        if not config.get("noEngineReferences"):
            references.extend(modules)
        built[name] = compile_library(name, sorted(directory.rglob("*.cs")), references,
                                      editor_only=editor_only)
        return built[name]

    modules = [engine / ("UnityEngine." + name + "Module.dll") for name in (
        "Core", "JSONSerialize", "AI", "Audio", "Physics", "IMGUI", "InputLegacy", "TextRendering")]
    editor_modules = [*modules, engine / "UnityEngine.UIElementsModule.dll",
                      *sorted(engine.glob("UnityEditor.*Module.dll"))]
    runtime = compile_package("Runtime", "LSM.GameAI")
    components = compile_package("Components", "LSM.GameAI.Unity", modules)
    studio = compile_package("Editor", "LSM.GameAI.Editor", editor_modules, editor_only=True)
    harbor = compile_library("Harbor", sorted((PACK / "Samples~/Harbor").rglob("*.cs")),
                             [runtime, components, *modules])
    compile_library("Editor.Smoke", [ROOT / "tests/unity/Smoke.cs", ROOT / "tests/unity/SceneUiSmoke.cs",
                                     ROOT / "tests/unity/RainShelterEditorSmoke.cs"],
                    [runtime, components, studio, harbor, *editor_modules], editor_only=True)
    mono = data / "MonoBleedingEdge/bin/mono.exe"
    for name in ("MonoSmoke", "ScopedSmoke"):
        probe = out / (name + ".exe")
        subprocess.run([*common, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                        ROOT / "tests/unity" / (name + ".cs")], check=True, cwd=ROOT, timeout=60)
        subprocess.run([mono, probe], cwd=out, check=True, timeout=15)
    check_commands(common, mono, runtime, out)
    for label, sources in (
        ("Perception", [ROOT / "tests/perception/Program.cs"]),
        ("Coordination", [ROOT / "tests/coordination/Program.cs"]),
        ("RainShelter", [PACK / "Components/RainShelterSession.cs", ROOT / "tests/unity/RainShelterSmoke.cs"]),
    ):
        probe = out / (label + ".exe")
        subprocess.run([*common, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                        *sources], check=True, cwd=ROOT, timeout=60)
        subprocess.run([mono, probe], cwd=out, check=True, timeout=30)
    from scene_intent import write_vectors
    probe = out / "SceneSafety.exe"
    vectors = out / "safety.tsv"
    count = write_vectors(vectors)
    subprocess.run([*common, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                    ROOT / "tests/unity/SceneSafety.cs"], check=True, cwd=ROOT, timeout=60)
    result = subprocess.run([mono, probe, vectors], cwd=out, check=True, timeout=30, stdout=subprocess.PIPE)
    if f"GAMECUE_SCENE_GUARD rows={count} ".encode() not in result.stdout:
        raise RuntimeError("Incomplete managed safety checks")
    print(result.stdout.decode("utf-8-sig").strip())
    # Only normalized finite values may enter a live observation. Run the
    # same vendor math used by the sample without loading the editor.
    alignment = out / "ObservationAlignment.exe"
    subprocess.run([*common, "-target:exe", "-out:" + str(alignment), "-r:" + str(runtime),
                    "-r:" + str(engine / "UnityEngine.CoreModule.dll"),
                    "-r:" + str(engine / "UnityEngine.PhysicsModule.dll"),
                    PACK / "Samples~/Harbor/SceneAffordance.cs", ROOT / "tests/unity/ObservationAlignment.cs"],
                   check=True, cwd=ROOT, timeout=60)
    subprocess.run([mono, alignment], cwd=out, env={**os.environ, "MONO_PATH": str(engine)},
                   check=True, timeout=15)
    # Compile the real component a second time with a minimal Transform/Time
    # host for Mono. Only the compile above uses actual UnityEngine modules.
    probe = out / "SceneUiSmoke.exe"
    subprocess.run([*common, "-target:exe", "-define:GAMECUE_UI_HOST", "-out:" + str(probe),
                    "-r:" + str(runtime), PACK / "Components/GameCueCompanion.cs",
                    ROOT / "tests/unity/SceneUiHost.cs", ROOT / "tests/unity/SceneUiSmoke.cs"],
                   check=True, cwd=ROOT, timeout=60)
    subprocess.run([mono, probe], cwd=out, check=True, timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--editor", required=True, help="Path to an existing Windows Unity 2022.3 editor")
    build(parser.parse_args().editor)
