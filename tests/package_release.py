"""Verify local developer archives and the separation of training and evaluation files."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package, package_fitted, store_addon

OUT, VERSION = package.OUT, package.VERSION


def asset(kind):
    return OUT / f"GameCueAI-{kind}-{VERSION}.zip"


class ReleaseTests(unittest.TestCase):
    def test_hashes_and_names(self):
        expected = {asset(kind) for kind in ("tools", "Godot", "Godot-Store", "Godot-demo", "Fit", "benchmarks")}
        expected.add(OUT / f"com.lsm.gameai-{VERSION}.tgz")
        expected.update(asset(kind) for kind in ("Press", "Playground", "source", "Edge-Study") if asset(kind).is_file())
        lines = (OUT / "SHA256SUMS.txt").read_text("ascii").splitlines()
        self.assertEqual(len(lines), len(expected))
        for path in expected:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            self.assertIn(f"{digest}  {path.name}", lines)

    def test_unity_host_is_separate_from_portable_sdk(self):
        with tarfile.open(OUT / f"com.lsm.gameai-{VERSION}.tgz") as archive:
            def read(name):
                return archive.extractfile("package/" + name).read()
            self.assertEqual(read("Components/Dialogue.json"), read("Samples~/Harbor/side_dialogue.json"))
            self.assertTrue(json.loads(read("Runtime/LSM.GameAI.asmdef"))["noEngineReferences"])
            self.assertEqual(json.loads(read("Components/LSM.GameAI.Unity.asmdef"))["references"], ["LSM.GameAI"])
            self.assertEqual(json.loads(read("Editor/LSM.GameAI.Editor.asmdef"))["includePlatforms"], ["Editor"])
            names = set(archive.getnames())
            for source in ("GroundedTurns", "RoleData", "RoleSignals", "SceneData", "SceneIntent",
                           "CommandLanguage", "LiveCommands"):
                for suffix in (".cs", ".cs.meta"):
                    path = "Runtime/" + source + suffix
                    self.assertEqual(read(path), (package.PACK / path).read_bytes())
            for name in ("COMMANDS.md", "COMMANDS.zh-CN.md"):
                self.assertEqual(read("Documentation~/" + name), (ROOT / "docs" / name).read_bytes())
            self.assertFalse(any(name.startswith(("package/benchmarks/", "package/tests/")) for name in names))
            guids = set()
            for name in names:
                self.assertFalse(name.lower().endswith((".dll", ".exe", ".gguf", ".local.json")))
                if name.endswith(".meta"):
                    data = archive.extractfile(name).read()
                    guid = re.search(rb"(?m)^guid: ([0-9a-f]{32})\r?$", data)
                    self.assertIsNotNone(guid, name)
                    self.assertNotIn(guid[1], guids)
                    guids.add(guid[1])
                elif name.startswith(("package/Components/", "package/Editor/", "package/Runtime/")):
                    self.assertIn(name + ".meta", names)

    def test_review_and_observation_distribution(self):
        instructions = (ROOT / "src/LSM.GameAI.Review/reviewer.txt").read_bytes()
        for kind in ("tools", "Fit", "benchmarks"):
            with self.subTest(kind=kind), zipfile.ZipFile(asset(kind)) as archive:
                for path in (*package.REVIEW_GUIDES, *package.REVIEW_SKILL, *package.REVIEW_CHECKS):
                    self.assertEqual(archive.read(path), (ROOT / path).read_bytes())
                self.assertFalse(any("providers08/" in name or "order08/" in name for name in archive.namelist()))
                self.assertEqual(archive.read("skills/gamecue-review/references/reviewer.txt"), instructions)
                servers = {path for path in archive.namelist() if path.startswith("review-host/")}
                self.assertEqual(servers, set(package.REVIEW_HOST) if kind == "tools" else set())
                if kind != "tools":
                    for name in ("examples/coordination/run.py", "examples/worldcheck/recorder.gd",
                                 "tests/scene_reference/run.py", "tools/gamecue_worldcheck/worldcheck.py"):
                        self.assertIn(name, archive.namelist())
        for kind in ("Godot", "Godot-demo", "Godot-Store"):
            with self.subTest(kind=kind), zipfile.ZipFile(asset(kind)) as archive:
                for module in ("perception", "perception_sensor_2d", "review_wire", "review_plan", "review_coordinator",
                               "review_client", "attribute_evidence", "scene_reference"):
                    self.assertIn(f"addons/gamecue_ai/{module}.gd", archive.namelist())

    def test_metadata_and_first_scene(self):
        store_addon.verify(asset("Godot-Store"))
        with tarfile.open(OUT / f"com.lsm.gameai-{VERSION}.tgz") as archive:
            self.assertEqual(VERSION, json.load(archive.extractfile("package/package.json"))["version"])
        with zipfile.ZipFile(asset("tools")) as archive:
            self.assertEqual(VERSION, json.loads(archive.read("docs/openapi.json"))["info"]["version"])
            sdk = archive.read("sdk/netstandard2.1/LSM.GameAI.dll")
            for host in ("cli", "bridge"):
                self.assertEqual(archive.read(host + "/LSM.GameAI.dll"), sdk)
            for name in ("docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md"):
                self.assertEqual(archive.read(name), (ROOT / name).read_bytes())
        for kind in ("Godot", "Godot-Store", "Godot-demo"):
            with zipfile.ZipFile(asset(kind)) as archive:
                source = archive.read("addons/gamecue_ai/plugin.cfg").decode("utf8")
                self.assertIn(f'version="{VERSION}"', source.splitlines())
                for name in package_fitted.FIRST_FILES:
                    key = package_fitted.FIRST_SCENE + name
                    self.assertEqual(archive.read(key), (ROOT / "godot" / key).read_bytes())
                self.assertFalse(any(n.startswith(("benchmarks/", "tools/")) or n.endswith(".tsv")
                                     for n in archive.namelist()))
                if kind != "Godot-Store":
                    for name in ("docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md"):
                        self.assertEqual(archive.read(name), (ROOT / name).read_bytes())
                for script in ("refined", "turn_model", "turn_guard", "review_cache", "scope",
                               "grounded", "role_data", "role_signals", "scene_data", "scene_turns",
                               "command_language", "live_commands"):
                    key = f"addons/gamecue_ai/{script}.gd"
                    self.assertEqual(archive.read(key), (ROOT / "godot" / key).read_bytes())
                    uid = ROOT / "godot" / (key + ".uid")
                    self.assertEqual(archive.read(key + ".uid"), uid.read_bytes())
                if kind == "Godot-demo":
                    self.assertIn(f'config/version="{VERSION}"'.encode(), archive.read("project.godot").splitlines())
                    self.assertIn(b"habits/habits.tscn", archive.read("README.md"))
                    for name in ("habits.gd", "habits.tscn", "harbour.gd"):
                        self.assertEqual(archive.read("habits/" + name), (ROOT / "examples/habits" / name).read_bytes())
                    for name in ("demo/lookout.tscn", "demo/lookout.gd", "demo/lookout_art.gd", "demo/lookout_room.gd",
                                 "tests/lookout.gd", "tests/perception.gd", "tests/catalog.gd", "tests/coordination.gd",
                                 "tests/adaptive.gd", "tests/adaptive_field.gd", "tests/studio.gd",
                                 "tests/refinement.gd", "tests/refined_session.gd", "demo/adaptive_session.gd",
                                 "demo/refined_session.gd", "data/turn_model.json", "demo/responsive_session.gd",
                                 "tests/cadence07.gd", "tests/review_repeats.gd", "demo/scoped_session.gd",
                                 "tests/scope07.gd", "tests/scope_guard.gd", "demo/grounded_session.gd",
                                 "tests/grounded07.gd", "tests/grounded_guard.gd", "tests/scene_ui.gd", "demo/scene_session.gd",
                                 "tests/scene_guard.gd", "tests/first_scene_ui.gd", "tests/observation_alignment.gd",
                                 "tests/live_commands.gd", "tests/command_reader.gd", "tests/command_cases.txt",
                                 "tests/command_strict_cases.txt", "tests/command_discourse_cases.txt",
                                 "tests/interrupt07.gd", "tests/interruption.gd"):
                        self.assertEqual(archive.read(name), (ROOT / "godot" / name).read_bytes(), name)
                        uid = ROOT / "godot" / (name + ".uid")
                        if name.endswith(".gd"):
                            self.assertEqual(archive.read(name + ".uid"), uid.read_bytes())
                else:
                    self.assertNotIn("project.godot", archive.namelist())
                    self.assertFalse(any(n.startswith("habits/") for n in archive.namelist()))
                    self.assertFalse(any(n.startswith("tests/") for n in archive.namelist()))
                    self.assertFalse(any(n.endswith(("turn_model.json", "refined_session.gd",
                                                     "responsive_session.gd", "scoped_session.gd",
                                                     "grounded_session.gd", "scene_session.gd"))
                                         for n in archive.namelist()))

    def test_fit_scene_and_command_sources(self):
        with zipfile.ZipFile(asset("Fit")) as archive:
            names = package.scene_training_files()
            for stem in ("demo/scene_session", "addons/gamecue_ai/scene_turns", "addons/gamecue_ai/scene_data",
                         "addons/gamecue_ai/live_commands", "addons/gamecue_ai/command_language",
                         "tests/scene_guard", "tests/scene_ui", "tests/first_scene_ui", "tests/observation_alignment",
                         "tests/live_commands", "tests/command_reader"):
                names.update("godot/" + stem + suffix for suffix in (".gd", ".gd.uid"))
            names.update(("godot/tests/command_cases.txt", "godot/tests/command_strict_cases.txt", "godot/tests/command_discourse_cases.txt"))
            for name in sorted(names):
                self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)

    def test_adaptive_kits(self):
        shared = {f"skills/gamecue-{skill}/SKILL.md" for skill in package.SKILLS}
        shared.update({
            "skills/gamecue-integrate/agents/openai.yaml", "docs/ADAPTIVE.md", "docs/ADAPTIVE-FIT.md",
            "docs/STUDIO.md", "docs/adaptive-results.svg", "tests/adaptive_fit.py",
            "examples/adaptive/measurements.json", "examples/adaptive/recommendation.json",
            "tools/gamecue_fit/adaptive_probe.gd", "tools/gamecue_fit/distill.py", "tools/gamecue_fit/optimize.py",
            "godot/tests/adaptive.gd", "godot/tests/adaptive_field.gd", "godot/tests/studio.gd",
            "godot/demo/adaptive_session.gd", "godot/addons/gamecue_ai/adaptive.gd",
            "godot/addons/gamecue_ai/adaptive_review.gd", "godot/addons/gamecue_ai/studio.gd",
            "godot/addons/gamecue_ai/studio_plugin.gd",
            "godot/demo/refined_session.gd", "godot/addons/gamecue_ai/refined.gd",
            "godot/addons/gamecue_ai/turn_model.gd", "godot/data/turn_model.json",
            "godot/tests/refined_session.gd", "godot/tests/refinement.gd",
            "tools/gamecue_fit/turn_model.py", "tests/turn_model.py", "examples/turns/intent.csv",
            "docs/TURN-MODEL.md", "docs/REFINEMENT.md",
            "docs/RESPONSIVE.md", "docs/responsive.svg", "godot/demo/responsive_session.gd",
            "godot/addons/gamecue_ai/turn_guard.gd", "godot/addons/gamecue_ai/review_cache.gd",
            "godot/tests/cadence07.gd", "godot/tests/review_repeats.gd",
            "docs/SCOPE.md", "docs/scope.svg", "godot/demo/scoped_session.gd",
            "godot/addons/gamecue_ai/scope.gd", "godot/tests/scope07.gd", "godot/tests/scope_guard.gd",
            "docs/GROUNDED.md", "docs/GROUNDED.zh-CN.md", "docs/grounded.svg", "godot/demo/grounded_session.gd",
            "godot/addons/gamecue_ai/grounded.gd", "godot/addons/gamecue_ai/role_signals.gd",
            "godot/addons/gamecue_ai/role_data.gd", "packages/com.lsm.gameai/Runtime/RoleData.cs",
            "tools/gamecue_fit/turn_roles.py", "tools/gamecue_fit/role_rules.py", "tests/turn_roles.py",
            "tools/gamecue_fit/data/turn_roles/README.md", "tools/gamecue_fit/data/turn_roles/zh.tsv",
            "tools/gamecue_fit/data/turn_roles/en.tsv",
        })
        shared.update(f"godot/tests/{test}.gd{suffix}" for suffix in ("", ".uid")
                      for test in ("grounded07", "grounded_guard", "interrupt07", "interruption"))
        shared.update(package.scene_training_files())
        shared.update(("godot/tests/command_cases.txt", "godot/tests/command_strict_cases.txt", "godot/tests/command_discourse_cases.txt"))
        independent = package.independent_files()
        for kind in ("Fit", "benchmarks"):
            with self.subTest(kind=kind), zipfile.ZipFile(asset(kind)) as archive:
                expected = independent if kind == "benchmarks" else set()
                evidence = {name for name in archive.namelist()
                            if name in independent or name.startswith(package.EVALUATION_FOLDERS)}
                self.assertEqual(evidence, expected)
                for name in shared | expected:
                    self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)

    def test_grounded_replay_sources_match_all_three_recordings(self):
        with zipfile.ZipFile(asset("benchmarks")) as archive:
            for folder in ("", "unity/", "interruptions/"):
                record = package.GROUNDED_RESULTS + folder + "metadata.json"
                for name, sha in json.loads(archive.read(record))["files"].items():
                    pinned = "benchmarks/pinned/grounded/" + Path(name).name + ".txt"
                    replay = pinned if pinned in archive.namelist() else name
                    self.assertEqual(hashlib.sha256(archive.read(replay)).hexdigest(), sha, name)

    def test_grounded_labels_stay_out_of_fit_and_engine_packages(self):
        # Check bytes too, so copying a labelled study file under a new name still fails.
        panels = (package.GROUNDED_INPUTS, package.INTERRUPT_INPUTS, *package.STUDY_INPUTS)
        raw = tuple(package.STUDY_RESULTS.values())
        labels = {hashlib.sha256((ROOT / name).read_bytes()).digest() for name in package.independent_files()
                  if (name.startswith(panels + raw) or name in package.OVERLAP_EVIDENCE or name in package.PLAYER_EVIDENCE)
                  and name.endswith((".txt", ".json", ".jsonl"))}
        for kind in ("Fit", "tools", "Godot", "Godot-Store", "Godot-demo"):
            with self.subTest(kind=kind), zipfile.ZipFile(asset(kind)) as archive:
                for name in archive.namelist():
                    self.assertFalse(name.startswith(package.EVALUATION_FOLDERS), name)
                    self.assertNotIn(hashlib.sha256(archive.read(name)).digest(), labels, name)
        with tarfile.open(OUT / f"com.lsm.gameai-{VERSION}.tgz") as archive:
            for entry in archive:
                if entry.isfile():
                    self.assertNotIn(hashlib.sha256(archive.extractfile(entry).read()).digest(), labels, entry.name)

    def test_offline_comparison_navigation(self):
        links = {"docs/GROUNDED.md", "docs/GROUNDED.zh-CN.md", "docs/grounded.svg", "benchmarks/GROUNDED07.md",
                 package.GROUNDED_INPUTS + "README.md", package.GROUNDED_INPUTS + "audit/summary.json",
                 package.INTERRUPT_INPUTS + "README.md", "docs/SCOPE.md", "docs/scope.svg", "benchmarks/SCOPE07.md",
                 package.SCOPE_INPUTS + "README.md", package.RESPONSIVE_INPUTS + "README.md",
                 package.SCOPE_RESULTS + "paired.csv", package.SCOPE_RESULTS + "summary.json",
                 package.SCOPE_RESULTS + "metadata.json", package.RESPONSIVE_RESULTS + "paired.csv",
                 package.RESPONSIVE_RESULTS + "summary.json"}
        links.update(package.GROUNDED_RESULTS + name for name in
                     ("paired.csv", "summary.json", "metadata.json", "unity/summary.json",
                      "unity/comparison.json", "interruptions/summary.json"))
        links.update(package.CADENCE_RESULTS + name for name in
                     ("repeats-first.json", "repeats-menu.json", "repeats-scope.json", "repeats.json",
                      "threads.json", "long-turns.json"))
        for study, folder in package.STUDY_RESULTS.items():
            links.update((f"docs/{study}.svg", folder + "summary.json"))
        links.add("benchmarks/results/2026-12-14-windows-07/summary.json")
        links.update(("docs/summary-07-en.svg", "docs/summary-07-zh.svg", "benchmarks/OVERLAP07.md"))
        with zipfile.ZipFile(asset("benchmarks")) as archive:
            page = archive.read("index.html")
            self.assertEqual(page, (ROOT / "scripts/benchmark-index.html").read_bytes())
            refs = set(re.findall(r'(?:src|href)="([^"]+)"', page.decode("utf-8")))
            self.assertFalse(links - refs, links - refs)
            self.assertFalse(links - set(archive.namelist()), links - set(archive.namelist()))
            local = {ref.partition("#")[0] for ref in refs if not ref.startswith(("#", "https://", "http://"))}
            self.assertFalse(local - set(archive.namelist()), local - set(archive.namelist()))
            self.assertIn(b"python benchmarks/grounded_chart.py --check", page)

    def test_optional_press_kit_preserves_submission_record(self):
        if not asset("Press").is_file():
            self.skipTest("Optional press kit was not requested")
        with zipfile.ZipFile(asset("Press")) as archive:
            readme = archive.read("README.md").decode("utf-8")
            self.assertIn(f"GameCue AI {VERSION}", readme)
            self.assertIn("0.6.1", readme)
            self.assertIn("0.6.0", readme)
            for language in ("en", "zh"):
                for key in [f"docs/brand/shelter-{language}.png",
                            *(f"benchmarks/digest08/{k}-{language}.svg" for k in ("commands", "context", "batches"))]:
                    self.assertEqual(archive.read(key), (ROOT / key).read_bytes(), key)
            self.assertEqual(archive.read("docs/LAUNCH.md"), (ROOT / "docs/LAUNCH.md").read_bytes())
            self.assertFalse(any(name.lower().endswith(".zip") for name in archive.namelist()))

    def test_distribution_evidence_keeps_the_measured_sources(self):
        record = "benchmarks/results/2026-12-13-field/environment.json"
        for kind in ("Fit", "benchmarks"):
            with zipfile.ZipFile(asset(kind)) as archive:
                self.assertEqual(archive.read(record), (ROOT / record).read_bytes())
                for name, sha in json.loads(archive.read(record))["files"].items():
                    pinned = "benchmarks/pinned/grounded/" + Path(name).name + ".txt"
                    replay = pinned if pinned in archive.namelist() else name
                    self.assertEqual(hashlib.sha256(archive.read(replay)).hexdigest(), sha, name)
                for name in package.experiment_files() | {
                    "docs/brand/gamecue.svg", "docs/brand/cover-en.jpg", "docs/brand/cover-zh.jpg",
                    "scripts/store_addon.py", "tests/store_addon.py",
                    "godot/addons/gamecue_ai/examples/first_scene/first_scene.tscn",
                }:
                    self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
