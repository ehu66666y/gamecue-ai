"""Inspect release manifests and export filters without building a package or loading a model."""
import ast
from fnmatch import fnmatchcase
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package, package_fitted


class AssetTests(unittest.TestCase):
    def test_runtime_dependencies(self):
        sources = package_fitted.project_sources()
        demo, addon = package.godot_files(True), package.godot_files(False)
        self.assertEqual(package.VERSION, package_fitted.VERSION)
        for folder in ("demo", "addons/gamecue_ai", "data", "data/edge"):
            for path in (package.GODOT / folder).iterdir():
                if path.is_file() and path.suffix in (".gd", ".tscn", ".cfg", ".json"):
                    self.assertIn(path.relative_to(package.GODOT).as_posix(), sources)
        for name, path in sources.items():
            self.assertEqual(demo[name], path)
            if name.startswith("data/"):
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
        for script in ("session", "crowd", "behavior", "cuepack", "nav_approach_3d"):
            self.assertIn(f"tests/{script}.gd", demo)
        for manifest in (demo, addon, package_fitted.project_files()):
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
        self.assertTrue({"data/behavior.json", "data/phrasing.json", "data/cabin.json"} <= data)
        for name in data:
            self.assertFalse(any(fnmatchcase(p, mask) for p in name.split("/") for mask in ignored), name)
            self.assertTrue(any(fnmatchcase(name, mask.strip()) for mask in include), name)
            self.assertFalse(any(fnmatchcase(name, mask.strip()) for mask in exclude), name)

    def test_offline_replay_manifest(self):
        files = package.training_files() | package.snapshot_files()
        for folder, names in {
            "benchmarks": ("field.py", "field.lock.json", "field_chart.py", "field_audit.py", "crowd.py", "overview.py"),
            "godot/tests": ("field.gd", "crowd.gd", "behavior.gd", "cuepack.gd", "session.gd"),
            "tools/gamecue_fit": ("cuepack.py", "behavior.py"),
            "docs": ("CUEPACK.md", "SESSION.md", "CROWD.md", "NAVIGATION.md", "BEHAVIOR.md"),
            "examples/behavior": ("events.csv", "phrases.csv"),
        }.items():
            for name in names:
                self.assertIn(f"{folder}/{name}", files)
        self.assertIn("README.zh-CN.md", files)
        self.assertIn("tests/cuepack.py", files)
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


if __name__ == "__main__":
    unittest.main()
