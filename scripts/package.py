"""Build local, framework-dependent distribution packages. No publishing or downloads."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

if __package__:
    from . import package_fitted
else:
    import package_fitted

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packages/com.lsm.gameai"
UNITY = json.loads((PACK / "package.json").read_text(encoding="utf-8"))
VERSION = UNITY["version"]
OUT = ROOT / "dist" / VERSION
GODOT = ROOT / "godot"
DEVELOPER_PACKAGES = (
    f"com.lsm.gameai-{VERSION}.tgz",
    *(f"GameCueAI-{kind}-{VERSION}.zip" for kind in
      ("tools", "Godot", "Godot-Store", "Godot-demo", "benchmarks", "Fit")),
)
EXTRA_PACKAGES = tuple(f"GameCueAI-{kind}-{VERSION}.zip" for kind in ("Press", "Playground", "source"))
HABITS_FILES = ("habits.tscn", "habits.gd", "harbour.gd")
SKILLS = ("integrate", "train", "debug", "benchmark", "character", "optimize", "package")
ADAPTIVE_INPUTS = "benchmarks/holdout07/"
ADAPTIVE_RESULTS = "benchmarks/results/2026-12-14-adaptive/"
REFINEMENT_INPUTS = "benchmarks/holdout07b/"
REFINEMENT_RESULTS = "benchmarks/results/2026-12-14-refinement/"
RESPONSIVE_INPUTS = "benchmarks/holdout07c/"
RESPONSIVE_RESULTS = "benchmarks/results/2026-12-14-responsive/"
CADENCE_RESULTS = "benchmarks/results/2026-12-14-cadence/"
SCOPE_INPUTS = "benchmarks/holdout07d/"
SCOPE_RESULTS = "benchmarks/results/2026-12-14-scope/"
GROUNDED_INPUTS = "benchmarks/holdout07e/"
INTERRUPT_INPUTS = "benchmarks/interrupt07/"
GROUNDED_RESULTS = "benchmarks/results/2026-12-14-grounded/"
EVALUATION_FOLDERS = (ADAPTIVE_INPUTS, ADAPTIVE_RESULTS, REFINEMENT_INPUTS, REFINEMENT_RESULTS,
                      RESPONSIVE_INPUTS, RESPONSIVE_RESULTS, CADENCE_RESULTS, SCOPE_INPUTS, SCOPE_RESULTS,
                      GROUNDED_INPUTS, INTERRUPT_INPUTS, GROUNDED_RESULTS)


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
                     "Runtime/ScopedTurns.cs", "Runtime/NativeBundleRuntime.cs", "Components/Dialogue.json",
                     "Runtime/GroundedTurns.cs", "Runtime/RoleData.cs", "Runtime/RoleSignals.cs",
                     "Components/GameCueCompanion.cs", "Components/GameCuePlayground.cs", "Editor/GameCueStudio.cs",
                     "Components/LSM.GameAI.Unity.asmdef", "Editor/LSM.GameAI.Editor.asmdef",
                     "Runtime/SideDialogue.cs", "Runtime/InteractionSession.cs", "Runtime/Affordances.cs", "Samples~/Harbor/SceneAffordance.cs",
                     "Runtime/Search.cs", "Runtime/Control.cs", "Runtime/ControlPanel.cs", "Runtime/ControlChecks.cs", "Runtime/Media.cs", "Samples~/Harbor/GuideMotor.cs",
                     "Samples~/Harbor/side_dialogue.json", "Samples~/Harbor/Edge/control.json", "Samples~/Harbor/Edge/checks.en.json",
                     "LICENSE.md", "NOTICE.md", "Samples~/LLMUnity/LLMUnityModel.cs"):
            archive.getmember("package/" + name)


def godot_tests():
    tests = ("adaptive", "adaptive_field", "refined_session", "refinement", "cadence07", "review_repeats",
             "scope07", "scope_guard", "grounded07", "grounded_guard", "interrupt07", "interruption", "studio",
             "behavior", "capture", "check", "companions", "crowd", "cuepack", "edge", "field",
             "interactions", "memory_provider", "nav_approach_3d", "read_probe", "session", "simulate", "turns_probe")
    folder = package_fitted.checked(GODOT / "tests")
    files = {"tests/" + name + ".gd": package_fitted.checked(folder / (name + ".gd")) for name in tests}
    uids = {name + ".uid": package_fitted.checked(GODOT / (name + ".uid")) for name in files
            if (GODOT / (name + ".uid")).exists()}
    return files | uids


def godot_files(demo):
    # Use one reviewed runtime list for standalone, fitted and source distributions.
    files = package_fitted.cuepack_files()
    for name, path in package_fitted.project_sources().items():
        # The demonstration owns this optional fitted head. A plugin install
        # must never inject a game's intent model into another project.
        if not demo and name == "data/turn_model.json":
            continue
        if not demo and name.startswith("data/"):
            name = "gamecue_examples/" + name.removeprefix("data/")
        elif not demo and not name.startswith("addons/"):
            continue
        files[name] = path
    if demo:
        habits = package_fitted.checked(ROOT / "examples/habits")
        files.update({"habits/" + name: package_fitted.checked(habits / name) for name in HABITS_FILES})
        files.update(godot_tests())
        files["README.md"] = GODOT / "README.md"
        files["LICENSE"] = ROOT / "LICENSE"
        files["NOTICE"] = ROOT / "NOTICE"
    return files


def demo_readme(path):
    intro = f"""# GameCue AI {VERSION} · Godot 4.8

Extract the whole ZIP, import `project.godot` in Godot 4.8 and wait for the first scan.
Press **F5** for Rain House. To run one example, open its scene and press **F6**.

完整解压后，在 Godot 4.8 导入 `project.godot`，等编辑器扫描完毕。按 **F5** 进入雨夜小屋。
单独体验下面的示例时，打开对应场景并按 **F6**。

- [First scene · 插件首例](addons/gamecue_ai/examples/first_scene/first_scene.tscn)
- [Habits · 小梅的习惯](habits/habits.tscn) — Switch between Caring, Friendly and Reserved.
  Click **Hand free** to block the gesture. Click **Hands full** to free Mei's hand, then try **Interrupt**.
  切换「体贴」「热情」「内敛」，再点「有手空闲」让小梅忙起来，看看相同线索下的反应有何不同。
  切回空闲后点「打断」即可撤销提示。

"""
    guide = path.read_text("utf8")
    return (intro + ("#" if guide.startswith("# ") else "") + guide).encode("utf8")


def package_godot(target, demo):
    files = godot_files(demo)
    with zipfile.ZipFile(target, "w") as archive:
        for name, path in sorted(files.items()):
            if not package_fitted.checked(path).resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected Godot asset: {path}")
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            if name == "project.godot":
                data = package_fitted.demo_config(path)
            elif name == "README.md":
                data = demo_readme(path)
            else:
                data = path.read_bytes()
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Godot archive failed its CRC check.")
        for name in ("adaptive.gd", "adaptive_review.gd", "refined.gd", "turn_model.gd",
                     "turn_guard.gd", "review_cache.gd", "scope.gd", "grounded.gd", "role_data.gd", "role_signals.gd",
                     "studio.gd", "studio_plugin.gd",
                     "actor_journal.gd", "behavior_heads.gd", "crowd.gd", "nav_approach_3d.gd", "cuepack.gd", "cuepack_schema.gd",
                     "side_dialogue.gd", "local_reader.gd", "spatial_choice.gd", "approach.gd", "smart_object.gd", "interaction.gd", "affordances.gd", "plugin.cfg", "client.gd", "rules.gd", "requests.gd", "control_checks.gd", "control_access.gd", "bundle.gd",
                     "frame_policy.gd", "specialists.gd", "motion_timeline.gd", "motion_clips.gd", "micro_motion.gd", "LICENSE.md", "NOTICE.md", "README.md"):
            archive.getinfo("addons/gamecue_ai/" + name)
        for name in ("ferry.en.json", "behavior.json", "phrasing.json"):
            archive.getinfo(("data/" if demo else "gamecue_examples/") + name)
        archive.getinfo("examples/cuepack/rain.cuepack")
        archive.getinfo("docs/CUEPACK.md")
        for name in package_fitted.FIRST_FILES:
            archive.getinfo(package_fitted.FIRST_SCENE + name)
        for sample in ("control", "checks", "image", "video", "search", "gameplay"):
            archive.getinfo(("data/" if demo else "gamecue_examples/") + "edge/" + sample + ".json")
        if demo:
            if archive.read("project.godot") != package_fitted.demo_config(GODOT / "project.godot"):
                raise RuntimeError("Wrong project in the demo archive.")
            for name in HABITS_FILES:
                archive.getinfo("habits/" + name)
            for cabin in ("cabin.tscn", "cabin.gd", "cabin_world.gd", "cabin_art.gd", "delivery.gd", "room_turns.gd",
                          "adaptive_session.gd", "refined_session.gd", "responsive_session.gd", "scoped_session.gd",
                          "grounded_session.gd", "companion_session.gd", "room_history.gd",
                          "crowd.tscn", "crowd.gd", "crowd_scenario.gd"):
                archive.getinfo("demo/" + cabin)
            archive.getinfo("data/cabin.json")
            archive.getinfo("data/turn_model.json")
            archive.getinfo("tests/scope07.gd")
            archive.getinfo("tests/scope_guard.gd")
            for test in ("grounded07", "grounded_guard", "interrupt07", "interruption"):
                archive.getinfo(f"tests/{test}.gd")
                archive.getinfo(f"tests/{test}.gd.uid")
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


def experiment_files():
    # Keep the offline articles and their diagrams together. No general-purpose script glob.
    root = package_fitted.checked(ROOT / "docs/experiments")
    names = {"docs/experiments/render.py"}
    folders = [root]
    while folders:
        for item in folders.pop().iterdir():
            if item.name.startswith(".") or item.name == "__pycache__":
                continue
            if package_fitted.checked(item).is_dir():
                folders.append(item)
            elif item.suffix in (".svg", ".md"):
                names.add(item.relative_to(ROOT).as_posix())
    return names


def training_files():
    locked = json.loads((ROOT / "benchmarks/transfer.lock.json").read_text("utf-8"))["files"]
    names = set(locked) | experiment_files() | {
        "README.md", "README.zh-CN.md", "CHANGELOG.md", "SECURITY.md", "SUPPORT.md", "TOOLS.md",
        "docs/brand/habit-en.png", "docs/brand/habit-zh.png",
        "docs/brand/gamecue.svg", "docs/brand/cover-en.jpg", "docs/brand/cover-zh.jpg",
        "scripts/store_addon.py", "tests/store_addon.py",
        "docs/CROWD.md", "docs/NAVIGATION.md", "docs/BEHAVIOR.md", "docs/SESSION.md", "docs/ALTERNATIVES.md",
        "docs/API.md", "docs/CONTROL-MEDIA.md", "docs/FEATURE-AUDIT.md", "docs/INTEGRATION.md",
        "docs/MODELS.md", "docs/ON-DEVICE.md", "docs/RESEARCH.md", "docs/openapi.json",
        "docs/north-bay-ferry.gif", "docs/godot-ferry.png", "docs/godot-ferry-en.png",
        "docs/godot-guide.png", "docs/godot-guide-en.png", "examples/python/game_ai.py",
        "packages/com.lsm.gameai/README.md", "src/LSM.GameAI.Bridge/Program.cs",
        "benchmarks/README.md", "benchmarks/overview.py", "benchmarks/runtime_figures.py",
        "benchmarks/crowd.py", "benchmarks/field.py",
        "benchmarks/field.lock.json", "benchmarks/field_chart.py", "benchmarks/field_audit.py",
        "tools/gamecue_fit/behavior.py", "examples/behavior/events.csv", "examples/behavior/phrases.csv",
        "tools/gamecue_fit/cuepack.py", "tests/cuepack.py",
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
        "examples/fit/query.json", "examples/adaptive/measurements.json", "examples/adaptive/recommendation.json",
        "tools/gamecue_fit/adaptive_probe.gd", "tools/gamecue_fit/distill.py", "tools/gamecue_fit/optimize.py",
        "tests/adaptive_fit.py", "docs/ADAPTIVE.md", "docs/ADAPTIVE-FIT.md", "docs/STUDIO.md",
        "tools/gamecue_fit/turn_model.py", "tests/turn_model.py", "examples/turns/intent.csv",
        "tools/gamecue_fit/turn_roles.py", "tools/gamecue_fit/role_rules.py", "tests/turn_roles.py",
        "tools/gamecue_fit/data/turn_roles/README.md", "tools/gamecue_fit/data/turn_roles/en.tsv",
        "tools/gamecue_fit/data/turn_roles/zh.tsv", "packages/com.lsm.gameai/Runtime/RoleData.cs",
        "docs/TURN-MODEL.md", "docs/REFINEMENT.md", "docs/refinement.svg",
        "docs/RESPONSIVE.md", "docs/responsive.svg", "docs/SCOPE.md", "docs/scope.svg",
        "docs/GROUNDED.md", "docs/GROUNDED.zh-CN.md", "docs/grounded.svg",
        "docs/adaptive-results.svg",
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
    names.update(f"skills/gamecue-{skill}/SKILL.md" for skill in SKILLS)
    names.update("godot/" + name for name in package_fitted.project_sources())
    names.update("godot/" + name for name in godot_tests())
    names.update(package_fitted.cuepack_files())
    charts = ("room", "transfer", "latency", "field", "architecture", "cache", "budget")
    names.update(f"docs/figures/{chart}-{lang}.svg" for chart in charts
                 for lang in ("en", "zh"))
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
    # Enumerate only the reviewed public outputs. Do not recurse into experiment workspaces.
    field = "benchmarks/results/2026-12-13-field/"
    files.update(field + name for name in ("original.json", "accepted.json", "environment.json", "summary.json",
                                          "trials.csv", "field.svg"))
    files.update(f"{field}{tier}-{variant}-{run}.json" for tier in ("generate", "intent", "offline")
                 for variant in ("candidate", "baseline") for run in (1, 2, 3))
    files.update("benchmarks/results/2026-12-13-crowd/" + name for name in
                 ("crowd.png", "crowd.jsonl", "frames.json", "summary.json"))
    windows = "benchmarks/results/2026-12-13-windows-x64/"
    files.update(windows + prefix + name for prefix in ("", "baseline/")
                 for name in ("runs.csv", "events.csv", "commands.csv", "environment.json"))
    files.update(windows + name for name in ("commands.svg", "performance.svg", "summary.json"))
    return files


def check_replays(work):
    # Run against the extracted files so a missing dependency cannot be masked by the source checkout.
    subprocess.run([sys.executable, "tests/cuepack.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/turn_roles.py"], cwd=work, check=True)
    for script in ("tools/gamecue_fit/turn_roles.py", "tools/gamecue_fit/behavior.py",
                   "benchmarks/crowd.py", "benchmarks/field.py",
                   "benchmarks/field_audit.py", "benchmarks/field_chart.py", "benchmarks/overview.py",
                   "benchmarks/runtime_figures.py", "docs/experiments/render.py"):
        subprocess.run([sys.executable, script, "--check"], cwd=work, check=True)


def adaptive_evidence_files():
    # The independent evaluation belongs only in the benchmark archive. Never
    # take generated drafts, run directories or arbitrary files from the study.
    names = {"benchmarks/adaptive.py", "benchmarks/adaptive_chart.py", "benchmarks/review07.py",
             ADAPTIVE_RESULTS + "review.json"}
    names.update(ADAPTIVE_INPUTS + name for name in
                 ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
    names.update(ADAPTIVE_RESULTS + name for name in ("metadata.json", "summary.json"))
    names.update(f"{ADAPTIVE_RESULTS}{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                 for policy in ("legacy", "adaptive"))
    return names


def refinement_evidence_files():
    names = {"benchmarks/refinement.py", "benchmarks/REFINEMENT.md",
             "benchmarks/refinement_report.py", REFINEMENT_RESULTS + "without-head.json"}
    names.update(REFINEMENT_INPUTS + name for name in
                 ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
    names.update(REFINEMENT_RESULTS + name for name in ("metadata.json", "summary.json"))
    names.update(f"{REFINEMENT_RESULTS}{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                 for policy in ("adaptive", "refined"))
    return names


def responsive_evidence_files():
    names = {"benchmarks/cadence07.py", "benchmarks/CADENCE07.md",
             "benchmarks/review_threads.py", "benchmarks/review_repeats.py",
             "benchmarks/paired07.py", RESPONSIVE_RESULTS + "paired.csv",
             "benchmarks/cadence_threads.py", CADENCE_RESULTS + "long-turns.json",
             CADENCE_RESULTS + "repeats-first.json", CADENCE_RESULTS + "repeats-menu.json",
             CADENCE_RESULTS + "repeats-scope.json", CADENCE_RESULTS + "threads.json",
             CADENCE_RESULTS + "repeats.json"}
    names.update(RESPONSIVE_INPUTS + name for name in
                 ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
    names.update(RESPONSIVE_RESULTS + name for name in ("metadata.json", "summary.json"))
    names.update(f"{RESPONSIVE_RESULTS}{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                 for policy in ("refined", "responsive"))
    return names


def scope_evidence_files():
    # The fourth comparison reuses two policies, never the previous study's rows.
    names = {"benchmarks/scope07.py", "benchmarks/SCOPE07.md"}
    names.update(SCOPE_INPUTS + name for name in
                 ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
    names.update(SCOPE_RESULTS + name for name in ("metadata.json", "summary.json", "paired.csv"))
    names.update(f"{SCOPE_RESULTS}{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                 for policy in ("refined", "responsive", "scoped"))
    return names


def grounded_evidence_files():
    names = {"benchmarks/grounded07.py", "benchmarks/unity07.py", "benchmarks/interruptions07.py",
             "benchmarks/grounded_chart.py",
             "benchmarks/GROUNDED07.md", "tests/unity/RoleReplay.cs",
             "packages/com.lsm.gameai/Components/GameCueCompanion.cs",
             "packages/com.lsm.gameai/Components/Dialogue.json"}
    # Complete the pinned Mono source set alongside the seven Runtime files in Fit.
    names.update(f"packages/com.lsm.gameai/Runtime/{stem}.cs" for stem in (
        "Control", "ControlChecks", "ControlPanel", "GameAIClient", "GameBundle", "GameCue",
        "GroundedTurns", "IntentMatcher", "Media", "Model", "NativeBundleRuntime", "Prompts",
        "RoleSignals", "ScopedTurns", "Search"))
    names.update(GROUNDED_INPUTS + name for name in
                 ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
    names.update(GROUNDED_INPUTS + "audit/" + name for name in
                 ("recompute.py", "independent.json", "independent.sha256", "comparison.json", "summary.json"))
    names.update(INTERRUPT_INPUTS + name for name in ("README.md", "build.py", "cases.json", "lock.json"))
    names.update(GROUNDED_RESULTS + name for name in ("paired.csv", "unity/comparison.json"))
    names.update(GROUNDED_RESULTS + folder + name for folder in ("", "unity/", "interruptions/")
                 for name in ("summary.json", "metadata.json"))
    names.update(f"{GROUNDED_RESULTS}{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                 for policy in ("scoped", "rules", "grounded"))
    names.update(f"{GROUNDED_RESULTS}unity/{policy}-{trial}.json" for policy in ("scoped", "grounded")
                 for trial in (1, 2, 3))
    names.update(f"{GROUNDED_RESULTS}interruptions/{engine}-{policy}.json" for engine in ("godot", "mono")
                 for policy in ("scoped", "grounded"))
    return names


def independent_files():
    return (adaptive_evidence_files() | refinement_evidence_files() | responsive_evidence_files()
            | scope_evidence_files() | grounded_evidence_files())


def package_fit(target, work):
    names = training_files() | snapshot_files()
    if (not names.isdisjoint(independent_files())
            or any(name.startswith(EVALUATION_FOLDERS) for name in names)):
        raise ValueError("Independent evaluation evidence cannot enter the training kit.")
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
    subprocess.run([sys.executable, "tests/adaptive_fit.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/turn_model.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/package_fitted.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/motion.py"], cwd=work, check=True)
    subprocess.run([sys.executable, "tests/drafts.py"], cwd=work, check=True)
    check_replays(work)
    subprocess.run([sys.executable, "benchmarks/cabin.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/run_locked.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "tools/gamecue_fit/fit.py", "inspect", "--spec", "examples/fit/ferry.json"],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)


def package_benchmarks(target, work):
    # The evidence ZIP includes the fitting and replay sources plus the offline chart index.
    files = {name: ROOT / name for name in (
        "LICENSE", "NOTICE", "AUTHORS.md", "benchmarks/README.md", "benchmarks/render.py",
        "benchmarks/commands.json", "benchmarks/holdout.json", "godot/data/edge/checks.json",
        "godot/data/edge/checks.en.json", "godot/data/edge/control.json", "godot/data/edge/control.en.json",
    )}
    files["index.html"] = ROOT / "scripts/benchmark-index.html"
    for name in snapshot_files() | training_files() | independent_files():
        files[name] = ROOT / name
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
    check_replays(work)
    subprocess.run([sys.executable, "benchmarks/holdout07e/audit/recompute.py"], cwd=work, check=True)
    for check in ("adaptive", "adaptive_chart", "review07", "refinement", "refinement_report",
                  "cadence07", "review_threads", "review_repeats", "paired07", "cadence_threads", "scope07",
                  "holdout07e/build", "interrupt07/build", "grounded07", "unity07", "interruptions07",
                  "grounded_chart"):
        subprocess.run([sys.executable, f"benchmarks/{check}.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/cabin.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/turns.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/render.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/compare.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/resource_report.py", "--check"], cwd=work, check=True)
    subprocess.run([sys.executable, "benchmarks/motion.py", "--check"], cwd=work, check=True)


def verify_versions():
    props = ET.parse(ROOT / "Directory.Build.props")
    info = json.loads((ROOT / "docs/openapi.json").read_text(encoding="utf-8"))["info"]
    if len({VERSION, props.findtext(".//Version"), info["version"], package_fitted.VERSION}) != 1:
        raise RuntimeError("Version mismatch between SDK, Unity, OpenAPI and the distribution scripts.")
    if {UNITY["license"], props.findtext(".//PackageLicenseExpression"), info["license"]["identifier"]} != {"Apache-2.0"}:
        raise RuntimeError("License mismatch between SDK, Unity and OpenAPI.")
    plugin = GODOT / "addons/gamecue_ai"
    for name in ("LICENSE", "NOTICE"):
        expected = (ROOT / name).read_bytes()
        for location in (PACK, plugin):
            if (location / (name + ".md")).read_bytes() != expected:
                raise RuntimeError(f"{name} mismatch in {location.name}.")
    if f'version="{VERSION}"' not in (plugin / "plugin.cfg").read_text("utf-8").splitlines():
        raise RuntimeError("Godot plugin version mismatch.")
    package_fitted.demo_config(GODOT / "project.godot")


def checksum_table(developer, extras):
    """Hash exactly this release. A stray version, backup ZIP or Windows build is never selected."""
    lines = []
    for name in (*DEVELOPER_PACKAGES, *EXTRA_PACKAGES):
        optional = name in EXTRA_PACKAGES
        path = (extras if optional else developer) / name
        if optional and not os.path.lexists(path):
            continue
        if not package_fitted.checked(path).is_file() or path.resolve().name != name:
            raise ValueError(f"Expected a regular release archive: {name}")
        if name.endswith(".zip"):
            with zipfile.ZipFile(path) as archive:
                if not archive.namelist() or archive.testzip() is not None:
                    raise ValueError(f"Invalid release archive: {name}")
        else:
            with tarfile.open(path, "r:gz") as archive:
                archive.getmember("package/package.json")
        with path.open("rb") as stream:
            lines.append(f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {name}\n")
    return "".join(lines).encode("ascii")


def build_developer_packages(stage):
    unity, tools, addon, store, demo, benchmarks, fit = (stage / name for name in DEVELOPER_PACKAGES)
    package_unity(unity)
    package_godot(addon, False)
    subprocess.run([sys.executable, ROOT / "scripts/store_addon.py", "--output", store], cwd=ROOT, check=True)
    package_godot(demo, True)
    package_tools(tools, stage / "tools")
    package_benchmarks(benchmarks, stage / "benchmarks-check")
    package_fit(fit, stage / "fit-check")


def main(checksums_only=False):
    verify_versions()
    for folder in (OUT.parent, OUT):
        if os.path.lexists(folder):
            package_fitted.checked(folder)
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        stage = Path(folder)
        packages = []
        if not checksums_only:
            build_developer_packages(stage)
            packages = [stage / name for name in DEVELOPER_PACKAGES]
        sums = stage / "SHA256SUMS.txt"
        sums.write_bytes(checksum_table(OUT if checksums_only else stage, OUT))
        for item in (*packages, sums):
            print(item.name, item.stat().st_size, "bytes")
            item.replace(OUT / item.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checksums-only", action="store_true",
                        help="Refresh SHA256SUMS.txt for existing developer archives and optional Press, Playground and source ZIPs")
    main(**vars(parser.parse_args()))
