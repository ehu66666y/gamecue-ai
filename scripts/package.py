"""Build local, framework-dependent distribution packages. No publishing or downloads."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packages/com.lsm.gameai"
UNITY = json.loads((PACK / "package.json").read_text(encoding="utf-8"))
VERSION = UNITY["version"]
OUT = ROOT / "dist" / VERSION
GODOT = ROOT / "godot"


def checked_files(root):
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlink in release input: {path}")
        if path.is_file():
            if path.suffix.lower() not in {".json", ".cs", ".md", ".meta", ".asmdef", ".gd",
                                          ".py", ".dll", ".xml", ".config", ".yml"}:
                raise ValueError(f"Unexpected file in release: {path}")
            yield path


def package_unity(target):
    with target.open("wb") as output, gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as archive:
            examples = GODOT / "data/edge"
            for path in [*checked_files(PACK), *checked_files(examples), GODOT / "data/side_dialogue.json"]:
                relative = (path.relative_to(PACK).as_posix() if path.is_relative_to(PACK)
                            else "Samples~/Harbor/" + path.name if path.parent == GODOT / "data"
                            else "Samples~/Harbor/Edge/" + path.relative_to(examples).as_posix())
                entry = tarfile.TarInfo("package/" + relative)
                data = path.read_bytes()
                entry.size = len(data)
                entry.mode = 0o644
                archive.addfile(entry, io.BytesIO(data))
    with tarfile.open(target) as archive:
        for name in ("package.json", "Runtime/GameAIClient.cs", "Runtime/GameBundle.cs", "Samples~/Harbor/harbor.json",
                     "Runtime/SideDialogue.cs", "Runtime/InteractionSession.cs", "Runtime/Affordances.cs", "Samples~/Harbor/SceneAffordance.cs",
                     "Runtime/Search.cs", "Runtime/Control.cs", "Runtime/ControlPanel.cs", "Runtime/ControlChecks.cs", "Runtime/Media.cs", "Samples~/Harbor/GuideMotor.cs",
                     "Samples~/Harbor/side_dialogue.json", "Samples~/Harbor/Edge/control.json", "Samples~/Harbor/Edge/checks.en.json",
                     "LICENSE.md", "NOTICE.md", "Samples~/LLMUnity/LLMUnityModel.cs"):
            archive.getmember("package/" + name)


def package_godot(target, demo):
    files = {}
    roots = ["addons/gamecue_ai", "data"] + (["demo", "tests"] if demo else [])
    for folder in roots:
        for path in sorted((GODOT / folder).rglob("*")):
            if path.is_symlink() or not path.resolve().is_relative_to(GODOT):
                raise ValueError(f"Link in Godot package: {path}")
            if not path.is_file() or "native" in path.relative_to(GODOT).parts:
                continue
            if path.suffix not in {".gd", ".uid", ".cfg", ".tscn", ".json", ".md"}:
                raise ValueError(f"Unexpected Godot asset: {path}")
            name = path.relative_to(GODOT).as_posix()
            if not demo and folder == "data":
                name = "gamecue_examples/" + path.relative_to(GODOT / "data").as_posix()
            files[name] = path
    if demo:
        files["project.godot"] = GODOT / "project.godot"
        files["README.md"] = GODOT / "README.md"
        files["LICENSE"] = ROOT / "LICENSE"
        files["NOTICE"] = ROOT / "NOTICE"
    with zipfile.ZipFile(target, "w") as archive:
        for name, path in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Godot archive failed its CRC check.")
        for name in ("side_dialogue.gd", "local_reader.gd", "spatial_choice.gd", "approach.gd", "smart_object.gd", "interaction.gd", "affordances.gd", "plugin.cfg", "client.gd", "rules.gd", "requests.gd", "control_checks.gd", "control_access.gd", "bundle.gd",
                     "frame_policy.gd", "specialists.gd", "motion_timeline.gd", "motion_clips.gd", "micro_motion.gd", "LICENSE.md", "NOTICE.md", "README.md"):
            archive.getinfo("addons/gamecue_ai/" + name)
        archive.getinfo(("data/" if demo else "gamecue_examples/") + "ferry.en.json")
        for sample in ("control", "checks", "image", "video", "search", "gameplay"):
            archive.getinfo(("data/" if demo else "gamecue_examples/") + "edge/" + sample + ".json")
        if demo:
            for cabin in ("cabin.tscn", "cabin.gd", "cabin_world.gd", "cabin_art.gd", "delivery.gd", "room_turns.gd"):
                archive.getinfo("demo/" + cabin)
            archive.getinfo("data/cabin.json")
            archive.getinfo("data/relations.json")
            archive.getinfo("data/side_dialogue.json")
            archive.getinfo("demo/ferry.tscn")
            archive.getinfo("demo/guide.gd")


def package_tools(target, work):
    for project, folder in (("tools/GameAI.Cli", "cli"), ("src/LSM.GameAI.Bridge", "bridge")):
        subprocess.run(["dotnet", "publish", project, "--no-restore", "--nologo", "-c", "Release",
                        "-p:UseAppHost=false", "-p:IsTransformWebConfigDisabled=true",
                        "-o", work / folder], cwd=ROOT, check=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        def write(path, name):
            item = zipfile.ZipInfo(name)
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, path.read_bytes())

        for path in checked_files(work):
            write(path, path.relative_to(work).as_posix())
        for path in checked_files(GODOT / "data/edge"):
            write(path, path.relative_to(ROOT).as_posix())
        for name in ("LICENSE", "NOTICE", "AUTHORS.md", "docs/API.md", "docs/MODELS.md", "docs/INTEGRATION.md",
                     "docs/ON-DEVICE.md", "docs/CONTROL-MEDIA.md", "docs/COMMAND-CHECKS.md", "docs/VERIFICATION.md",
                     "CONTRIBUTING.md", "docs/BUNDLING.md",
                     "docs/openapi.json", "examples/godot/game_ai.gd", "examples/python/game_ai.py",
                     "examples/pocket/intent.json", "examples/pocket/lines.json",
                     "godot/data/ferry.json", "godot/data/ferry.en.json",
                     "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"):
            write(ROOT / name, name)
        write(ROOT / "TOOLS.md", "README.md")
        write(ROOT / "src/LSM.GameAI/bin/Release/netstandard2.1/LSM.GameAI.dll",
              "sdk/netstandard2.1/LSM.GameAI.dll")
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP integrity check failed.")
        for path in (p for p in archive.namelist() if p.endswith(".dll")):
            data = archive.read(path)
            if any(str(ROOT).encode(encoding) in data for encoding in ("utf-8", "utf-16le")):
                raise RuntimeError("Local build path in " + path)
        for name in ("cli/GameAI.Cli.dll", "bridge/LSM.GameAI.Bridge.dll", "sdk/netstandard2.1/LSM.GameAI.dll"):
            archive.getinfo(name)
        archive.extractall(work / "smoke")
    subprocess.run(["dotnet", "cli/GameAI.Cli.dll", "validate",
                    "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"],
                   cwd=work / "smoke", check=True)
    for suffix in ("", ".en"):
        subprocess.run(["dotnet", "cli/GameAI.Cli.dll", "check-control", f"godot/data/edge/control{suffix}.json",
                        f"godot/data/edge/checks{suffix}.json", "--tier", "offline"], cwd=work / "smoke", check=True)


def training_files():
    locked = json.loads((ROOT / "benchmarks/transfer.lock.json").read_text("utf-8"))["files"]
    names = set(locked) | {
        "LICENSE", "NOTICE", "AUTHORS.md", "docs/GODOT-QUICKSTART.md", "docs/SPECIALIZATION.md",
        "docs/BUNDLING.md", "docs/INTERACTION-ROADMAP.md", "docs/VERIFICATION.md",
        "docs/COMPANIONS.md", "docs/aside-zh.png", "docs/camp-en.png", "benchmarks/TURNS.md",
        "benchmarks/turns.py", "benchmarks/reader-inputs.json", "benchmarks/turns-inputs.json",
        "benchmarks/turns-followup.json", "godot/tests/turns_probe.gd", "godot/tests/read_probe.gd",
        "godot/tests/companions.gd", "packages/com.lsm.gameai/Runtime/SideDialogue.cs",
        "docs/COMMAND-CHECKS.md", "docs/LICENSE-GUIDE.md", "CONTRIBUTING.md", "native/sources.json",
        "packages/com.lsm.gameai/Samples~/Harbor/GuideMotor.cs",
        "packages/com.lsm.gameai/Samples~/Harbor/SceneAffordance.cs",
        "packages/com.lsm.gameai/Runtime/Affordances.cs", "packages/com.lsm.gameai/Runtime/InteractionSession.cs",
        "docs/INTERACTIONS.md", "docs/rain-house-zh.png", "docs/rain-house-en.png",
        "benchmarks/cabin.py", "benchmarks/cabin_probe.gd", "benchmarks/cabin-inputs.json",
        "benchmarks/cabin-generalization.json", "benchmarks/cabin-followup.json", "benchmarks/CABIN.md",
        "godot/tests/simulate.gd", "godot/tests/interactions.gd", "examples/cabin/replay.json",
        "examples/cabin/drafts.json", "tools/gamecue_fit/drafts.py", "tests/drafts.py",
        "examples/fit/query.json", "skills/gamecue-integrate/SKILL.md",
        "skills/gamecue-integrate/agents/openai.yaml", "benchmarks/transfer.lock.json",
        "benchmarks/SPECIALISTS.md", "benchmarks/compare.py", "benchmarks/access.gd", "benchmarks/holdout.json",
        "benchmarks/run_locked.py", "benchmarks/fixtures/transfer-client.gd",
        "benchmarks/fixtures/transfer-specialists.gd", "benchmarks/fixtures/transfer-runtime.cpp",
        "benchmarks/cadence.py", "benchmarks/cadence.gd", "benchmarks/burst.py", "benchmarks/burst.gd",
        "benchmarks/RESOURCES.md", "benchmarks/resource_report.py", "benchmarks/gpu_budget.py",
        "benchmarks/limits.py", "benchmarks/limits.gd", "benchmarks/win_budget.py", "tests/win_budget.py",
        "benchmarks/motion.py", "benchmarks/motion.gd", "tools/gamecue_fit/motion.py", "tests/motion.py",
        "examples/motion/gestures.csv", "examples/motion/check.csv", "docs/MOTION.md",
        "packages/com.lsm.gameai/Runtime/MicroMotion.cs", "packages/com.lsm.gameai/Runtime/MotionPersonality.cs",
        "packages/com.lsm.gameai/Runtime/MotionClips.cs", "packages/com.lsm.gameai/Samples~/Harbor/HarborMotion.cs",
        "scripts/prepare_vendor.py", "scripts/package_fitted.py", "tests/package_fitted.py",
        "scripts/bundle_models.py", "scripts/export_windows.py", "tests/quickstart.py",
        "tests/verify_specialists.py", "tests/fit.py", "native/THIRD-PARTY.md", "native/PLAYER.txt",
        "native/export_presets.cfg", "godot/project.godot", "godot/README.md"}
    for folder in ("godot/addons/gamecue_ai", "godot/data", "godot/demo"):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and "native" not in path.parts and path.suffix in (".gd", ".json", ".md", ".uid", ".tscn", ".cfg"):
                names.add(path.relative_to(ROOT).as_posix())
    return names


def snapshot_files():
    base = "benchmarks/results/2026-12-13-specialists/"
    files = {base + name for name in ("training.json", "evaluation.json", "specialists.svg", "decisions.csv",
                                       "regression.csv", "cadence.json", "cadence.csv", "transfer.svg",
                                       "burst.json", "burst.jsonl", "motion.json", "resources/resources.svg",
                                       "resources/gpu.json", "resources/gpu.jsonl",
                                       "live/decisions.csv", "live/evaluation.json", "live/limits.json", "live/limits.jsonl")}
    for name in ("initial.json", "records.json", "followup.json", "initial-recipe.json", "initial-world.gd"):
        files.add("benchmarks/results/2026-12-13-cabin/" + name)
    for version in ("baseline", "current"):
        for ext in ("json", "jsonl"):
            files.add(base + f"resources/{version}/limits.{ext}")
    for role in ("zh", "en", "nomic", "heldout"):
        for name in ("complete.json", "frame/decisions.csv", "frame/evaluation.json", "frame/training.json",
                     "relaxed/decisions.csv", "relaxed/evaluation.json"):
            files.add(base + "transfer/" + role + "/" + name)
    for name in ("first","reused","followup","five-way","five-way-config","binary","budgets","summary"):
        files.add(f"benchmarks/results/2026-12-13-turns/{name}.json")
    return files


def package_fit(target, work):
    names = training_files() | snapshot_files()
    with zipfile.ZipFile(target, "w") as archive:
        for name in sorted(names):
            path = ROOT / name
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT) or path.suffix in (".exe", ".dll", ".gguf"):
                raise ValueError("Unexpected fitting kit file")
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Fit kit CRC failure")
        archive.extractall(work)
    subprocess.run([sys.executable, "tests/fit.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/package_fitted.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/motion.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/drafts.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/cabin.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/run_locked.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "tools/gamecue_fit/fit.py", "inspect", "--spec", "examples/fit/ferry.json"],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)


def package_benchmarks(target, work):
    # Only reviewed data files, the chart builder and its inputs belong in this archive.
    results = "benchmarks/results/2026-12-13-windows-x64/"
    files = {name: ROOT / name for name in (
        "LICENSE", "NOTICE", "AUTHORS.md", "benchmarks/README.md", "benchmarks/render.py",
        "benchmarks/commands.json", "benchmarks/holdout.json", "godot/data/edge/checks.json",
        "godot/data/edge/checks.en.json", "godot/data/edge/control.json", "godot/data/edge/control.en.json",
    )}
    files["index.html"] = ROOT / "scripts/benchmark-index.html"
    for name in snapshot_files() | training_files():
        files[name] = ROOT / name
    for prefix in (results, results + "baseline/"):
        for name in ("runs.csv", "events.csv", "commands.csv", "environment.json"):
            files[prefix + name] = ROOT / (prefix + name)
    for name in ("commands.svg", "performance.svg", "summary.json"):
        files[results + name] = ROOT / (results + name)
    with zipfile.ZipFile(target, "w") as archive:
        for name, path in sorted(files.items()):
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected release input: {path}")
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Benchmark archive failed its CRC check.")
        archive.extractall(work)
    subprocess.run([sys.executable, "benchmarks/cabin.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/turns.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/render.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/compare.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/resource_report.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/motion.py", "--check"], cwd=work, check=True)


def main():
    props = ET.parse(ROOT / "Directory.Build.props")
    info = json.loads((ROOT / "docs/openapi.json").read_text(encoding="utf-8"))["info"]
    if VERSION != props.findtext(".//Version") or VERSION != info["version"]:
        raise RuntimeError("Version mismatch between SDK, Unity and OpenAPI.")
    if {UNITY["license"], props.findtext(".//PackageLicenseExpression"), info["license"]["identifier"]} != {"Apache-2.0"}:
        raise RuntimeError("License mismatch between SDK, Unity and OpenAPI.")
    plugin = GODOT / "addons/gamecue_ai"
    for name in ("LICENSE", "NOTICE"):
        expected = (ROOT / name).read_bytes()
        for location in (PACK, plugin):
            if (location / (name + ".md")).read_bytes() != expected:
                raise RuntimeError(f"{name} mismatch in {location.name}.")
    for config in (plugin / "plugin.cfg", GODOT / "project.godot"):
        if f'version="{VERSION}"' not in config.read_text("utf-8"):
            raise RuntimeError(f"Godot version mismatch in {config.name}.")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        stage = Path(folder)
        unity = stage / f"com.lsm.gameai-{VERSION}.tgz"
        tools = stage / f"GameCueAI-tools-{VERSION}.zip"
        addon = stage / f"GameCueAI-Godot-{VERSION}.zip"
        demo = stage / f"GameCueAI-Godot-demo-{VERSION}.zip"
        benchmarks = stage / f"GameCueAI-benchmarks-{VERSION}.zip"
        package_unity(unity)
        package_godot(addon, False)
        package_godot(demo, True)
        package_tools(tools, stage / "tools")
        package_benchmarks(benchmarks, stage / "benchmarks-check")
        fit = stage / f"GameCueAI-Fit-{VERSION}.zip"
        package_fit(fit, stage / "fit-check")
        packages = (unity, tools, addon, demo, benchmarks, fit)
        sums = stage / "SHA256SUMS.txt"
        other = sorted(OUT.glob(f"GameCueAI-Windows*-{VERSION}.zip")) + sorted(OUT.glob(f"GameCueAI-source-{VERSION}.zip"))
        with sums.open("w", encoding="ascii", newline="\n") as stream:
            for path in [*packages, *other]:
                with path.open("rb") as src:
                    stream.write(f"{hashlib.file_digest(src, 'sha256').hexdigest()}  {path.name}\n")
        for item in (*packages, sums):
            print(item.name, item.stat().st_size, "bytes")
            item.replace(OUT / item.name)


if __name__ == "__main__":
    main()
