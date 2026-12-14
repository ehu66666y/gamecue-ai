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
from scripts import package, package_fitted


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
            altered.write_bytes(original.replace(b"cabin.tscn", b"ferry.tscn"))
            with self.assertRaises(ValueError):
                package_fitted.demo_config(altered)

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
                if path.is_file() and path.suffix in (".gd", ".tscn", ".cfg", ".json"):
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
                       "grounded07", "grounded_guard", "interrupt07", "interruption"):
            self.assertIn(f"tests/{script}.gd", demo)
            self.assertNotIn(f"tests/{script}.gd", addon)
        habits = {"habits/habits.tscn", "habits/habits.gd", "habits/harbour.gd"}
        self.assertEqual({name for name in demo if name.startswith("habits/")}, habits)
        self.assertTrue(habits.isdisjoint(addon))
        for name in habits:
            for ref in re.findall(r'"res://([w./-]+)"', demo[name].read_text("utf8")):
                self.assertIn(ref, demo, name)
        for manifest in (demo, addon, package_fitted.project_files()):
            for filename in ("first_scene.tscn", "first_scene.gd", "ferry_art.gd"):
                self.assertIn("addons/gamecue_ai/examples/first_scene/" + filename, manifest)
            self.assertIn("examples/cuepack/rain.cuepack", manifest)
            self.assertIn("docs/CUEPACK.md", manifest)
            self.assertFalse(any(name.startswith("benchmarks/") for name in manifest))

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
        files = package.training_files() | package.snapshot_files()
        for folder, names in {
            "benchmarks": ("field.py", "field.lock.json", "field_chart.py", "field_audit.py", "crowd.py", "overview.py"),
            "godot/tests": ("field.gd", "crowd.gd", "behavior.gd", "cuepack.gd", "session.gd",
                            "adaptive.gd", "adaptive_field.gd", "refined_session.gd", "refinement.gd", "studio.gd",
                            "cadence07.gd", "review_repeats.gd", "scope07.gd", "scope_guard.gd"),
            "godot/demo": ("responsive_session.gd", "scoped_session.gd", "grounded_session.gd"),
            "godot/addons/gamecue_ai": ("turn_guard.gd", "review_cache.gd", "scope.gd",
                                        "grounded.gd", "role_signals.gd", "role_data.gd"),
            "tools/gamecue_fit": ("cuepack.py", "behavior.py", "distill.py", "optimize.py", "adaptive_probe.gd",
                                  "turn_model.py", "turn_roles.py", "role_rules.py"),
            "tools/gamecue_fit/data/turn_roles": ("README.md", "en.tsv", "zh.tsv"),
            "packages/com.lsm.gameai/Runtime": ("RoleData.cs",),
            "docs": ("CUEPACK.md", "SESSION.md", "CROWD.md", "NAVIGATION.md", "BEHAVIOR.md",
                     "ADAPTIVE.md", "ADAPTIVE-FIT.md", "STUDIO.md", "adaptive-results.svg",
                     "TURN-MODEL.md", "REFINEMENT.md", "refinement.svg", "RESPONSIVE.md", "responsive.svg",
                     "SCOPE.md", "scope.svg", "GROUNDED.md", "GROUNDED.zh-CN.md", "grounded.svg"),
            "examples/behavior": ("events.csv", "phrases.csv"),
            "examples/adaptive": ("measurements.json", "recommendation.json"),
            "examples/turns": ("intent.csv",),
            "tests": ("adaptive_fit.py", "turn_model.py", "turn_roles.py"),
        }.items():
            for name in names:
                self.assertIn(f"{folder}/{name}", files)
        self.assertIn("README.zh-CN.md", files)
        for test in ("grounded07", "grounded_guard", "interrupt07", "interruption"):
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
        fit = package.training_files() | package.snapshot_files()
        self.assertEqual({f"skills/gamecue-{name}/SKILL.md" for name in
                          ("integrate", "train", "debug", "benchmark", "character", "optimize", "package")},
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
        fit = package.training_files() | package.snapshot_files()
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
        fit = package.training_files() | package.snapshot_files()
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
        fit = package.training_files() | package.snapshot_files()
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
        self.assertEqual(package.independent_files(), previous | expected | package.grounded_evidence_files())
        self.assertTrue({inputs, results} <= set(package.EVALUATION_FOLDERS))
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, results)) for name in fit))

    def test_grounded_evaluation_is_separate_and_has_pinned_replay_sources(self):
        fit = package.training_files() | package.snapshot_files()
        inputs = "benchmarks/holdout07e/"
        interruptions = "benchmarks/interrupt07/"
        results = "benchmarks/results/2026-12-14-grounded/"
        expected = {"benchmarks/GROUNDED07.md", "benchmarks/grounded07.py", "benchmarks/unity07.py",
                    "benchmarks/interruptions07.py", "benchmarks/grounded_chart.py", "tests/unity/RoleReplay.cs",
                    "packages/com.lsm.gameai/Components/Dialogue.json",
                    "packages/com.lsm.gameai/Components/GameCueCompanion.cs",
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
        self.assertEqual({Path(name).stem for name in runtime & fit},
                         {"Affordances", "InteractionSession", "MicroMotion", "MotionClips",
                          "MotionPersonality", "RoleData", "SideDialogue"})
        expected.update(runtime - fit)
        previous = (package.adaptive_evidence_files() | package.refinement_evidence_files()
                    | package.responsive_evidence_files() | package.scope_evidence_files())
        self.assertEqual(package.grounded_evidence_files(), expected)
        self.assertTrue(previous.isdisjoint(expected))
        self.assertEqual(package.independent_files(), previous | expected)
        self.assertFalse(recorded - (fit | package.independent_files()))
        self.assertTrue({inputs, interruptions, results} <= set(package.EVALUATION_FOLDERS))
        self.assertTrue(fit.isdisjoint(expected))
        self.assertFalse(any(name.startswith((inputs, interruptions, results)) for name in fit))


if __name__ == "__main__":
    unittest.main()
