"""Inspect release manifests and export filters without building a package or loading a model."""
import ast
from fnmatch import fnmatchcase
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package, package_fitted, store_addon


class AssetTests(unittest.TestCase):
    def test_frozen_measurement_and_release_version(self):
        package.verify_versions()
        measured = json.loads((ROOT / "benchmarks/results/2026-12-13-field/environment.json").read_text("utf8"))
        path = package.GODOT / "project.godot"
        original = path.read_bytes()
        self.assertEqual(measured["files"]["godot/project.godot"], hashlib.sha256(original).hexdigest())
        expected = original.replace(b'config/version="0.6.0"', f'config/version="{package.VERSION}"'.encode())
        self.assertNotEqual(original, expected)
        self.assertEqual(package_fitted.demo_config(path), expected)
        self.assertEqual(path.read_bytes(), original)
        with tempfile.TemporaryDirectory() as folder:
            altered = Path(folder) / "project.godot"
            altered.write_bytes(expected)
            self.assertEqual(package_fitted.demo_config(altered), expected)
            self.assertEqual(altered.read_bytes(), expected)
            release = f'config/version="{package.VERSION}"'.encode("ascii")
            for changed in (original.replace(b"cabin.tscn", b"ferry.tscn"),
                            expected.replace(b"cabin.tscn", b"ferry.tscn"),
                            expected.replace(release, b'config/version="0.7.1"'),
                            expected + b"\n" + release + b"\n"):
                altered.write_bytes(changed)
                with self.assertRaises(ValueError):
                    package_fitted.demo_config(altered)
                self.assertEqual(altered.read_bytes(), changed)

    def test_release_checksum_allowlist(self):
        def write_zip(path):
            with zipfile.ZipFile(path, "x") as archive:
                archive.writestr("fixture.txt", path.name)

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for name in package.DEVELOPER_PACKAGES:
                if name.endswith(".tgz"):
                    with tarfile.open(out / name, "w:gz") as tar:
                        item = tarfile.TarInfo("package/package.json")
                        item.size = 2
                        tar.addfile(item, io.BytesIO(b"{}"))
                else:
                    write_zip(out / name)
            for name in (f"GameCueAI-Windows-Full-{package.VERSION}.zip",
                         f"GameCueAI-Press-draft-{package.VERSION}.zip", "GameCueAI-source-0.6.0.zip"):
                write_zip(out / name)
            self.assertEqual(len(package.checksum_table(out, out).splitlines()), 7)
            for name in package.EXTRA_PACKAGES:
                write_zip(out / name)
            expected = "".join(f"{hashlib.sha256((out / name).read_bytes()).hexdigest()}  {name}\n"
                               for name in (*package.DEVELOPER_PACKAGES, *package.EXTRA_PACKAGES))
            with patch.object(package, "OUT", out), patch.object(package, "build_developer_packages") as build:
                package.main(checksums_only=True)
                build.assert_not_called()
                self.assertEqual((out / "SHA256SUMS.txt").read_bytes(), expected.encode("ascii"))
                (out / package.EXTRA_PACKAGES[0]).write_bytes(b"truncated")
                with self.assertRaises(zipfile.BadZipFile):
                    package.main(checksums_only=True)
                self.assertEqual((out / "SHA256SUMS.txt").read_bytes(), expected.encode("ascii"))

    def test_runtime_dependencies(self):
        sources = package_fitted.project_sources()
        demo, addon = package.godot_files(True), package.godot_files(False)
        self.assertEqual(package.VERSION, package_fitted.VERSION)
        for folder in ("demo", "addons/gamecue_ai", package_fitted.FIRST_SCENE, "data", "data/edge"):
            for path in (package.GODOT / folder).iterdir():
                if path.is_file() and path.suffix in (".gd", ".uid", ".tscn", ".cfg", ".json"):
                    self.assertIn(path.relative_to(package.GODOT).as_posix(), sources)
        for name, path in sources.items():
            self.assertEqual(demo[name], path)
            if name == "data/turn_model.json":
                self.assertNotIn("gamecue_examples/turn_model.json", addon)
                self.assertNotIn(name, addon)
            elif name.startswith("data/"):
                self.assertEqual(addon["gamecue_examples/" + name[5:]], path)
            elif name.startswith("addons/"):
                self.assertEqual(addon[name], path)
            else:
                self.assertNotIn(name, addon)
            if path.suffix in (".gd", ".tscn", ".godot"):
                links = re.findall(r'res://((?:addons/gamecue_ai|demo|data)/[\w./-]+\.(?:gd|tscn|json))"',
                                   path.read_text("utf8"))
                for link in links:
                    self.assertIn(link, sources, name)
        for script in ("session", "crowd", "behavior", "cuepack", "nav_approach_3d",
                       "adaptive", "adaptive_field", "refined_session", "refinement",
                       "cadence07", "review_repeats", "scope07", "scope_guard", "studio",
                       "grounded07", "grounded_guard", "interrupt07", "interruption", "scene_ui", "scene_guard",
                       "first_scene_ui", "observation_alignment", "live_commands", "command_reader"):
            for suffix in (".gd", ".gd.uid"):
                self.assertIn(f"tests/{script}{suffix}", demo)
                self.assertNotIn(f"tests/{script}{suffix}", addon)
        for name, count in (("command_cases.txt", 275), ("command_strict_cases.txt", 192), ("command_discourse_cases.txt", 344)):
            key = "tests/" + name
            self.assertEqual(demo[key], package.GODOT / key)
            self.assertNotIn(key, addon)
            rows = demo[key].read_text("utf-8-sig").splitlines()
            self.assertEqual(sum(1 for row in rows if row.strip() and not row.lstrip().startswith("#")), count, name)
        habits = {"habits/habits.tscn", "habits/habits.gd", "habits/harbour.gd"}
        self.assertEqual({name for name in demo if name.startswith("habits/")}, habits)
        self.assertTrue(habits.isdisjoint(addon))
        for name in habits:
            for ref in re.findall(r'"res://([w./-]+)"', demo[name].read_text("utf8")):
                self.assertIn(ref, demo, name)
        for manifest in (demo, addon, package_fitted.project_files()):
            for name in ("command_language", "live_commands", "scene_turns", "scene_data"):
                for suffix in (".gd", ".gd.uid"):
                    self.assertIn(package_fitted.ADDON + name + suffix, manifest)
            for name in ("docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md"):
                self.assertEqual(manifest[name], ROOT / name)
            for filename in ("first_scene.tscn", "first_scene.gd", "ferry_art.gd"):
                self.assertIn("addons/gamecue_ai/examples/first_scene/" + filename, manifest)
            self.assertIn("examples/cuepack/rain.cuepack", manifest)
            self.assertIn("docs/CUEPACK.md", manifest)
            self.assertFalse(any(name.startswith("benchmarks/") for name in manifest))

    def test_godot_builds_require_command_uids(self):
        missing = package_fitted.ADDON + "live_commands.gd.uid"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name, path in package_fitted.project_sources().items():
                if name != missing:
                    target = root / "godot" / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
            for module, collect in ((package_fitted, package_fitted.project_sources), (store_addon, store_addon.sources)):
                with patch.object(module, "ROOT", root), self.assertRaises(FileNotFoundError) as error:
                    collect()
                self.assertEqual(Path(error.exception.filename), root / "godot" / missing)

    def test_scene_training_sources(self):
        names = package.scene_training_files()
        for source in ("SceneData", "SceneIntent", "CommandLanguage", "LiveCommands"):
            for suffix in (".cs", ".cs.meta"):
                self.assertIn("packages/com.lsm.gameai/Runtime/" + source + suffix, names)
        for source in ("scene_intent", "scene_compile", "scene_phrases", "scene_policy", "scene_prefilter",
                       "scene_checks", "scene_focus", "scene_words", "role_rules", "command_grammar"):
            self.assertIn("tools/gamecue_fit/" + source + ".py", names)
        folder = "tools/gamecue_fit/data/scene/"
        self.assertEqual({name for name in names if name.startswith(folder)},
                         {folder + name for name in ("README.md", "en.tsv", "zh.tsv")})
        for name in ("tests/scene_intent.py", "tests/command_language.py", "tests/unity_compile.py",
                     "tests/unity/SceneSafety.cs", "tests/unity/SceneUiSmoke.cs", "tests/unity/SceneUiHost.cs",
                     "tests/unity/ObservationAlignment.cs", "tests/GameAI.Tests/LiveCommandSafety.cs",
                     "tests/GameAI.Tests/CommandReaderTests.cs"):
            self.assertIn(name, names)
        for name in names:
            self.assertFalse(name.startswith("benchmarks/"), name)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_windows_json_staging(self):
        # Inspect the copy exclusions and the actual non-resource export filter independently.
        tree = ast.parse((ROOT / "scripts/export_windows.py").read_text("utf8"))
        ignored = [ast.literal_eval(arg) for call in ast.walk(tree)
                   if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                   and call.func.attr == "ignore_patterns" for arg in call.args]
        self.assertIn("tests", ignored)
        preset = (ROOT / "native/export_presets.cfg").read_text("utf8")
        self.assertIn('export_filter="all_resources"', preset)
        include = re.search(r'(?m)^include_filter="([^"]*)"', preset).group(1).split(",")
        exclude = re.search(r'(?m)^exclude_filter="([^"]*)"', preset).group(1).split(",")
        data = {n for n in package_fitted.project_sources() if n.endswith(".json")}
        self.assertTrue({"data/behavior.json", "data/phrasing.json", "data/cabin.json", "data/turn_model.json"} <= data)
        for name in data:
            self.assertFalse(any(fnmatchcase(p, mask) for p in name.split("/") for mask in ignored), name)
            self.assertTrue(any(fnmatchcase(name, mask.strip()) for mask in include), name)
            self.assertFalse(any(fnmatchcase(name, mask.strip()) for mask in exclude), name)

    def test_offline_replay_manifest(self):
        files = package.fit_files()
        for folder, names in {
            "benchmarks": ("replay_room.py", "cabin.py", "field.py", "field.lock.json", "field_chart.py",
                           "field_audit.py", "crowd.py", "overview.py"),
            "benchmarks/pinned/grounded": ("smart_object.gd.txt", "cabin_world.gd.txt"),
            "godot/tests": ("field.gd", "crowd.gd", "behavior.gd", "cuepack.gd", "session.gd",
                            "adaptive.gd", "adaptive_field.gd", "refined_session.gd", "refinement.gd", "studio.gd",
                            "cadence07.gd", "review_repeats.gd", "scope07.gd", "scope_guard.gd"),
            "godot/demo": ("responsive_session.gd", "scoped_session.gd", "grounded_session.gd", "scene_session.gd"),
            "godot/addons/gamecue_ai": ("turn_guard.gd", "review_cache.gd", "scope.gd",
                                        "grounded.gd", "role_signals.gd", "role_data.gd", "scene_data.gd",
                                        "scene_turns.gd", "live_commands.gd", "command_language.gd"),
            "tools/gamecue_fit": ("cuepack.py", "behavior.py", "distill.py", "optimize.py", "adaptive_probe.gd",
                                  "turn_model.py", "turn_roles.py", "role_rules.py"),
            "tools/gamecue_fit/data/turn_roles": ("README.md", "en.tsv", "zh.tsv"),
            "packages/com.lsm.gameai/Runtime": ("RoleData.cs", "SceneData.cs", "SceneIntent.cs",
                                               "LiveCommands.cs", "CommandLanguage.cs"),
            "docs": ("CUEPACK.md", "SESSION.md", "CROWD.md", "NAVIGATION.md", "BEHAVIOR.md",
                     "ADAPTIVE.md", "ADAPTIVE-FIT.md", "STUDIO.md", "adaptive-results.svg",
                     "TURN-MODEL.md", "REFINEMENT.md", "refinement.svg", "RESPONSIVE.md", "responsive.svg",
                     "SCOPE.md", "scope.svg", "GROUNDED.md", "GROUNDED.zh-CN.md", "grounded.svg"),
            "examples/behavior": ("events.csv", "phrases.csv"),
            "examples/adaptive": ("measurements.json", "recommendation.json"),
            "examples/turns": ("intent.csv",),
            "tests": ("adaptive_fit.py", "turn_model.py", "turn_roles.py", "scene_intent.py", "command_language.py"),
        }.items():
            for name in names:
                self.assertIn(f"{folder}/{name}", files)
        self.assertIn("README.zh-CN.md", files)
        self.assertIn("godot/tests/command_cases.txt", files)
        self.assertIn("godot/tests/command_strict_cases.txt", files)
        for test in ("grounded07", "grounded_guard", "interrupt07", "interruption", "scene_ui", "scene_guard",
                     "first_scene_ui", "observation_alignment", "live_commands", "command_reader"):
            self.assertIn(f"godot/tests/{test}.gd", files)
            self.assertIn(f"godot/tests/{test}.gd.uid", files)
        self.assertIn("tests/cuepack.py", files)
        for name in ("scripts/store_addon.py", "tests/store_addon.py", "docs/experiments/render.py",
                     "docs/brand/gamecue.svg", "docs/brand/cover-en.jpg", "docs/brand/cover-zh.jpg"):
            self.assertIn(name, files)
        for path in (ROOT / "docs/experiments").rglob("*"):
            if path.is_file() and path.suffix in (".md", ".svg"):
                self.assertIn(path.relative_to(ROOT).as_posix(), files)
        for chart in ("field", "room", "transfer", "latency"):
            for lang in ("zh", "en"):
                self.assertIn(f"docs/figures/{chart}-{lang}.svg", files)
        for name in package_fitted.project_sources():
            self.assertIn("godot/" + name, files)
        for name in package_fitted.cuepack_files():
            self.assertIn(name, files)
        field = {"original.json", "accepted.json", "environment.json", "trials.csv", "field.svg", "summary.json"}
        field.update(f"{tier}-{v}-{trial}.json" for tier in ("generate", "intent", "offline")
                     for v in ("baseline", "candidate") for trial in (1, 2, 3))
        for key, expected in (("field", field), ("crowd", {"crowd.jsonl", "crowd.png", "frames.json", "summary.json"})):
            prefix = f"benchmarks/results/2026-12-13-{key}/"
            self.assertEqual(expected, {n.removeprefix(prefix) for n in files if n.startswith(prefix)})
        self.assertEqual(len(files), len({s.casefold() for s in files}))
        for name in files:
            self.assertFalse(name.startswith(".") or ".." in Path(name).parts or Path(name).is_absolute(), name)
            self.assertNotIn(Path(name).suffix.lower(), (".dll", ".exe", ".gguf", ".env", ".zip"))

    def test_adaptive_evaluation_is_separate_from_fit(self):
        # Check path names only. This test needs neither acceptance data nor inference.
        fit = package.fit_files()
        self.assertEqual({f"skills/gamecue-{name}/SKILL.md" for name in
                          ("integrate", "review", "train", "debug", "benchmark", "character", "optimize", "package")},
                         {name for name in fit if name.startswith("skills/") and name.endswith("/SKILL.md")})
        inputs = "benchmarks/holdout07/"
        results = "benchmarks/results/2026-12-14-adaptive/"
        expected = {"benchmarks/adaptive.py", "benchmarks/adaptive_chart.py", "benchmarks/review07.py",
                    results + "review.json", results + "metadata.json", results + "summary.json"}
        expected.update(inputs + name for name in
                        ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
        expected.update(results + f"{tier}-{mode}.json" for mode in ("legacy", "adaptive")
                        for tier in ("offline", "intent", "generate"))
        self.assertEqual(package.adaptive_evidence_files(), expected)
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, results)) for name in fit))

    def test_refinement_evaluation_is_separate_from_fit(self):
        fit = package.fit_files()
        inputs = "benchmarks/holdout07b/"
        results = "benchmarks/results/2026-12-14-refinement/"
        expected = {"benchmarks/refinement.py", "benchmarks/REFINEMENT.md",
                    "benchmarks/refinement_report.py", results + "without-head.json",
                    results + "metadata.json", results + "summary.json"}
        expected.update(inputs + name for name in
                        ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
        expected.update(results + f"{tier}-{mode}.json" for mode in ("adaptive", "refined")
                        for tier in ("offline", "intent", "generate"))
        self.assertEqual(package.refinement_evidence_files(), expected)
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, results)) for name in fit))

    def test_responsive_evaluation_is_separate_from_fit(self):
        fit = package.fit_files()
        inputs = "benchmarks/holdout07c/"
        results = "benchmarks/results/2026-12-14-responsive/"
        cadence = "benchmarks/results/2026-12-14-cadence/"
        expected = {"benchmarks/cadence07.py", "benchmarks/CADENCE07.md",
                    "benchmarks/review_threads.py", "benchmarks/review_repeats.py",
                    "benchmarks/paired07.py", results + "paired.csv", cadence + "repeats-first.json",
                    cadence + "repeats-menu.json", cadence + "repeats-scope.json",
                    "benchmarks/cadence_threads.py", cadence + "long-turns.json",
                    cadence + "threads.json", cadence + "repeats.json",
                    results + "metadata.json", results + "summary.json"}
        expected.update(inputs + name for name in
                        ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
        expected.update(results + f"{tier}-{mode}.json" for mode in ("refined", "responsive")
                        for tier in ("offline", "intent", "generate"))
        self.assertEqual(package.responsive_evidence_files(), expected)
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, results, cadence)) for name in fit))

    def test_scope_evaluation_is_separate_from_fit_and_previous_rounds(self):
        fit = package.fit_files()
        inputs = "benchmarks/holdout07d/"
        results = "benchmarks/results/2026-12-14-scope/"
        expected = {"benchmarks/scope07.py", "benchmarks/SCOPE07.md",
                    results + "metadata.json", results + "summary.json", results + "paired.csv"}
        expected.update(inputs + name for name in
                        ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json"))
        expected.update(results + f"{tier}-{policy}.json" for tier in ("offline", "intent", "generate")
                        for policy in ("refined", "responsive", "scoped"))
        previous = (package.adaptive_evidence_files() | package.refinement_evidence_files()
                    | package.responsive_evidence_files())
        self.assertEqual(package.scope_evidence_files(), expected)
        self.assertTrue(previous.isdisjoint(expected))
        later = (package.grounded_evidence_files() | package.scene_evidence_files()
                 | package.transfer_evidence_files() | package.scale_evidence_files()
                 | package.OVERLAP_EVIDENCE | package.SNAPSHOT_EVIDENCE | package.PLAYER_EVIDENCE)
        self.assertEqual(package.independent_files(), previous | expected | later)
        self.assertTrue({inputs, results} <= set(package.EVALUATION_FOLDERS))
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, results)) for name in fit))

    def test_grounded_evaluation_is_separate_and_has_pinned_replay_sources(self):
        fit = package.fit_files()
        inputs = "benchmarks/holdout07e/"
        interruptions = "benchmarks/interrupt07/"
        results = "benchmarks/results/2026-12-14-grounded/"
        expected = {"benchmarks/GROUNDED07.md", "benchmarks/grounded07.py", "benchmarks/unity07.py",
                    "benchmarks/interruptions07.py", "benchmarks/grounded_chart.py", "tests/unity/RoleReplay.cs",
                    results + "paired.csv", results + "unity/comparison.json"}
        expected.update(inputs + name for name in
                        ("README.md", "build.py", "accepted.json", "groups.json", "zh.txt", "en.txt", "lock.json",
                         "audit/recompute.py", "audit/independent.json", "audit/independent.sha256",
                         "audit/comparison.json", "audit/summary.json"))
        expected.update(interruptions + name for name in ("build.py", "README.md", "cases.json", "lock.json"))
        expected.update(results + f"{tier}-{policy}.json" for policy in ("scoped", "rules", "grounded")
                        for tier in ("offline", "intent", "generate"))
        expected.update(results + f"unity/{policy}-{n}.json" for n in (1, 2, 3)
                        for policy in ("scoped", "grounded"))
        expected.update(results + f"interruptions/{engine}-{policy}.json" for policy in ("scoped", "grounded")
                        for engine in ("godot", "mono"))
        recorded = set()
        for folder in ("", "unity/", "interruptions/"):
            metadata = results + folder + "metadata.json"
            expected.update((metadata, results + folder + "summary.json"))
            recorded.update(json.loads((ROOT / metadata).read_bytes())["files"])
        runtime = {name for name in recorded if name.startswith("packages/com.lsm.gameai/Runtime/")}
        self.assertEqual(len(runtime), 22)
        self.assertTrue(runtime <= fit)
        self.assertTrue({"packages/com.lsm.gameai/Components/Dialogue.json",
                         "packages/com.lsm.gameai/Components/GameCueCompanion.cs"} <= fit)
        expected.add("benchmarks/replay07e.py")
        expected.add("benchmarks/pinned/grounded/previous.json")
        expected.update("benchmarks/pinned/grounded/" + name + ".txt" for name in
                        ("ScopedTurns.cs", "InteractionSession.cs", "GameCueCompanion.cs", "plugin.cfg", "studio.gd", "cabin.gd", "adaptive.gd",
                         "adaptive_session.gd"))
        previous = (package.adaptive_evidence_files() | package.refinement_evidence_files()
                    | package.responsive_evidence_files() | package.scope_evidence_files())
        self.assertEqual(package.grounded_evidence_files(), expected)
        self.assertTrue(previous.isdisjoint(expected))
        later = (package.scene_evidence_files() | package.transfer_evidence_files()
                 | package.scale_evidence_files() | package.OVERLAP_EVIDENCE | package.SNAPSHOT_EVIDENCE | package.PLAYER_EVIDENCE)
        self.assertEqual(package.independent_files(), previous | expected | later)
        self.assertFalse(recorded - (fit | package.independent_files()))
        self.assertTrue({inputs, interruptions, results} <= set(package.EVALUATION_FOLDERS))
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, interruptions, results)) for name in fit))

    def test_scene_transfer_and_scale_evidence_is_complete_and_separate(self):
        # Derive the expected paths from the published experiment layouts. Never
        # enumerate an experiment workspace or import a held-out data builder.
        scene = {"benchmarks/revision07-lock.json", "benchmarks/revision07-development.json",
                 "benchmarks/focus07-lock.json"}
        folders = {"benchmarks/drivers07/"}
        for study, panel, stops, prior in (("scene", "holdout07f", "interrupt07b", "grounded"),
                                          ("revision", "holdout07g", "interrupt07c", "baseline"),
                                          ("focus", "holdout07h", "interrupt07d", "baseline")):
            base = f"benchmarks/results/2026-12-14-{study}/"
            folders.update((base, f"benchmarks/{panel}/", f"benchmarks/{stops}/"))
            scene.update((f"benchmarks/{study}07.py", f"benchmarks/{study}_chart.py",
                          f"benchmarks/{study.upper()}07.md", f"docs/{study}.svg"))
            scene.update(f"benchmarks/{panel}/{name}" for name in
                         ("accepted.json", "groups.json", "en.txt", "zh.txt", "build.py", "lock.json", "README.md"))
            scene.update(f"benchmarks/{stops}/{name}" for name in ("cases.json", "build.py", "lock.json", "README.md"))
            scene.update(base + name for name in ("blind.json", "metadata.json", "summary.json"))
            scene.update(f"{base}{kind}/{host}-{arm}.json" for kind in ("turns", "interruptions")
                         for host in ("godot", "mono") for arm in (prior, "scene"))
        self.assertEqual(package.scene_evidence_files(), scene)
        transfer = {"benchmarks/transfer_eval.py", "benchmarks/transfer_chart.py", "benchmarks/transfer_revision.py",
                    "benchmarks/transfer_revision_chart.py", "benchmarks/transfer_launch.py",
                    "benchmarks/transfer07b-protocol.json", "benchmarks/transfer07c-protocol.json",
                    "benchmarks/drivers07/TransferReplay.cs", "benchmarks/drivers07/transfer_replay.gd"}
        for panel, study, arms in (("transfer07", "transfer", ("",)),
                                   ("transfer07b", "transfer-b", ("baseline/", "candidate/")),
                                   ("transfer07c", "transfer-c", ("baseline/", "candidate/"))):
            base = f"benchmarks/results/2026-12-14-{study}/"
            folders.update((base, f"benchmarks/{panel}/"))
            transfer.update((f"benchmarks/{panel.upper()}.md", f"docs/{study}.svg"))
            transfer.update(f"benchmarks/{panel}/{name}" for name in
                            ("README.md", "build.py", "worlds.json", "cases.json", "lock.json"))
            transfer.update(base + name for name in ("input.json", "metadata.json", "summary.json"))
            transfer.update(base + arm + host for arm in arms for host in ("godot.json", "unity.json"))
        self.assertEqual(package.transfer_evidence_files(), transfer)
        scale = {"benchmarks/scale07.py", "benchmarks/scale_chart.py", "benchmarks/SCALE07.md",
                 "docs/scale.svg", "docs/scale-final.svg",
                 "benchmarks/drivers07/ScaleReplay.cs", "benchmarks/drivers07/scale_replay.gd"}
        for base in ("benchmarks/results/2026-12-14-scale/", "benchmarks/results/2026-12-14-scale-final/"):
            folders.add(base)
            scale.update(base + name for name in ("godot.jsonl", "mono.jsonl", "metadata.json", "summary.json"))
        self.assertEqual(package.scale_evidence_files(), scale)
        audit = {"benchmarks/overlap07.py", "benchmarks/overlap07.json", "benchmarks/OVERLAP07.md"}
        self.assertEqual(package.OVERLAP_EVIDENCE, audit)
        snapshot = {"benchmarks/snapshot07.py", "docs/summary-07-en.svg", "docs/summary-07-zh.svg"}
        self.assertEqual(package.SNAPSHOT_EVIDENCE, snapshot)
        players = {"benchmarks/player07.py", "benchmarks/results/2026-12-14-windows-07/summary.json"}
        self.assertEqual(package.PLAYER_EVIDENCE, players)
        expected = scene | transfer | scale | audit | snapshot | players
        fit, independent = package.fit_files(), package.independent_files()
        self.assertTrue(expected <= independent)
        self.assertTrue(folders <= set(package.EVALUATION_FOLDERS))
        self.assertFalse(fit & independent)
        self.assertFalse(any(n.startswith(package.EVALUATION_FOLDERS) for n in fit))
        self.assertEqual(len(fit | independent), len({s.casefold() for s in fit | independent}))

    def test_shared_room_sources_match_both_recordings(self):
        pinned = {name for name in package.fit_files() if name.startswith("benchmarks/pinned/")}
        sources = ("godot/demo/cabin_world.gd", "godot/addons/gamecue_ai/smart_object.gd",
                   "godot/addons/gamecue_ai/client.gd", "godot/addons/gamecue_ai/bundle.gd",
                   "godot/addons/gamecue_ai/interaction.gd", "godot/addons/gamecue_ai/specialists.gd",
                   "godot/addons/gamecue_ai/frame_policy.gd")
        expected = {name: "benchmarks/pinned/grounded/" + Path(name).name + ".txt" for name in sources}
        self.assertEqual(pinned, set(expected.values()))
        for record, section in (("cabin/records.json", "sources"), ("field/environment.json", "files")):
            metadata = ROOT / "benchmarks/results" / ("2026-12-13-" + record)
            hashes = json.loads(metadata.read_bytes())[section]
            # Field also measures the specialist and frame-budget policies.
            required = sources if record.startswith("field/") else sources[:5]
            self.assertEqual(set(hashes).intersection(sources), set(required))
            for name in required:
                self.assertEqual(hashlib.sha256((ROOT / expected[name]).read_bytes()).hexdigest(), hashes[name], name)

    def test_benchmark_manifest_rejects_unsafe_members_before_writing(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(package, "fit_files", return_value=set()):
            target = Path(folder) / "unsafe.zip"
            for name in ("../NOTICE", "docs/../NOTICE", "docs\\..\\NOTICE", "docs/sample.gguf",
                         "benchmarks/tool.dll", "benchmarks/tool.exe", "docs/.env", "docs/.private/file.md",
                         "benchmarks/model.bin", "benchmarks/task.so", "license"):
                with self.subTest(name=name), patch.object(package, "independent_files", return_value={name}):
                    with self.assertRaises(ValueError):
                        package.package_benchmarks(target, Path(folder))
                    self.assertFalse(target.exists())

    def test_offline_study_commands_match_ci_and_published_hashes(self):
        checks = {"scene": ("scene07", "scene_chart"), "revision": ("revision07", "revision_chart"),
                  "transfer": ("transfer_eval",), "transfer-b": ("transfer_revision",),
                  "scale": ("scale07", "scale_chart"), "scale-final": ("scale07",),
                  "focus": ("focus07", "focus_chart"), "transfer-c": ("transfer_launch",)}
        self.assertEqual(set(checks), set(package.HISTORICAL_SUMMARIES))
        commands = [(f"benchmarks/{name}.py", "--check") for name in
                    ("overlap07", "snapshot07", "player07")]
        for study, scripts in checks.items():
            summary = ROOT / f"benchmarks/results/2026-12-14-{study}/summary.json"
            pin = hashlib.sha256(summary.read_bytes()).hexdigest()
            self.assertEqual(package.HISTORICAL_SUMMARIES[study], pin)
            source = ("--out", summary.parent.relative_to(ROOT).as_posix()) if study == "scale-final" else ()
            commands.extend((f"benchmarks/{script}.py", "--check", *source, "--archive", pin) for script in scripts)
            if study == "scale-final":
                commands.append(("-B", "benchmarks/scale_chart.py", "--check", "--evidence",
                                 "benchmarks/results/2026-12-14-scale-final", "--out", "docs/scale-final.svg",
                                 "--archive", pin))
        self.assertCountEqual(package.study_replays(), commands)
        workflow = (ROOT / ".github/workflows/ci.yml").read_text("utf8").splitlines()
        ci = [line.strip().removeprefix("- run: python ") for line in workflow
              if line.strip().startswith("- run: python ")]
        for args in commands:
            self.assertEqual(ci.count(" ".join(args)), 1, args)
        for command in ("benchmarks/replay07e.py --check", "benchmarks/replay_room.py --check",
                        "tools/gamecue_fit/scene_intent.py --check",
                        "tools/gamecue_fit/command_grammar.py", "tests/command_language.py", "tests/scene_intent.py",
                        "tests/check_commands.py --dotnet"):
            self.assertIn(command, ci)


if __name__ == "__main__":
    unittest.main()
