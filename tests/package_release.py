"""Verify local developer archives and the separation of training and evaluation files."""
import hashlib
import json
from pathlib import Path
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
        expected.update(asset(kind) for kind in ("Press", "Playground", "source") if asset(kind).is_file())
        lines = (OUT / "SHA256SUMS.txt").read_text("ascii").splitlines()
        self.assertEqual(len(lines), len(expected))
        for path in expected:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            self.assertIn(f"{digest}  {path.name}", lines)

    def test_metadata_and_first_scene(self):
        store_addon.verify(asset("Godot-Store"))
        with tarfile.open(OUT / f"com.lsm.gameai-{VERSION}.tgz") as archive:
            self.assertEqual(VERSION, json.load(archive.extractfile("package/package.json"))["version"])
        with zipfile.ZipFile(asset("tools")) as archive:
            self.assertEqual(VERSION, json.loads(archive.read("docs/openapi.json"))["info"]["version"])
        for kind in ("Godot", "Godot-Store", "Godot-demo"):
            with zipfile.ZipFile(asset(kind)) as archive:
                source = archive.read("addons/gamecue_ai/plugin.cfg").decode("utf8")
                self.assertIn(f'version="{VERSION}"', source.splitlines())
                for name in package_fitted.FIRST_FILES:
                    key = package_fitted.FIRST_SCENE + name
                    self.assertEqual(archive.read(key), (ROOT / "godot" / key).read_bytes())
                if kind == "Godot-demo":
                    self.assertIn(f'config/version="{VERSION}"'.encode(), archive.read("project.godot").splitlines())
                    self.assertIn(b"habits/habits.tscn", archive.read("README.md"))
                    for name in ("habits.gd", "habits.tscn", "harbour.gd"):
                        self.assertEqual(archive.read("habits/" + name), (ROOT / "examples/habits" / name).read_bytes())
                    for name in ("tests/adaptive.gd", "tests/adaptive_field.gd", "tests/studio.gd",
                                 "demo/adaptive_session.gd"):
                        self.assertEqual(archive.read(name), (ROOT / "godot" / name).read_bytes(), name)
                else:
                    self.assertNotIn("project.godot", archive.namelist())
                    self.assertFalse(any(n.startswith("habits/") for n in archive.namelist()))
                    self.assertFalse(any(n.startswith("tests/") for n in archive.namelist()))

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
        })
        for kind in ("Fit", "benchmarks"):
            with self.subTest(kind=kind), zipfile.ZipFile(asset(kind)) as archive:
                expected = package.adaptive_evidence_files() if kind == "benchmarks" else set()
                evidence = {name for name in archive.namelist() if name in {
                    "benchmarks/adaptive.py", "benchmarks/adaptive_chart.py", "benchmarks/review07.py"}
                            or name.startswith((package.ADAPTIVE_INPUTS, package.ADAPTIVE_RESULTS))}
                self.assertEqual(evidence, expected)
                for name in shared | expected:
                    self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)

    def test_optional_press_kit_preserves_submission_record(self):
        if not asset("Press").is_file():
            self.skipTest("Optional press kit was not requested")
        with zipfile.ZipFile(asset("Press")) as archive:
            readme = archive.read("README.md").decode("utf-8")
            self.assertIn(f"GameCue AI {VERSION}", readme)
            self.assertIn("0.6.1", readme)
            self.assertIn("0.6.0", readme)
            self.assertEqual(archive.read("docs/LAUNCH.md"), (ROOT / "docs/LAUNCH.md").read_bytes())
            self.assertFalse(any(name.lower().endswith(".zip") for name in archive.namelist()))

    def test_distribution_evidence_keeps_the_measured_sources(self):
        record = "benchmarks/results/2026-12-13-field/environment.json"
        for kind in ("Fit", "benchmarks"):
            with zipfile.ZipFile(asset(kind)) as archive:
                self.assertEqual(archive.read(record), (ROOT / record).read_bytes())
                for name, sha in json.loads(archive.read(record))["files"].items():
                    self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), sha, name)
                for name in package.experiment_files() | {
                    "docs/brand/gamecue.svg", "docs/brand/cover-en.jpg", "docs/brand/cover-zh.jpg",
                    "scripts/store_addon.py", "tests/store_addon.py",
                    "godot/addons/gamecue_ai/examples/first_scene/first_scene.tscn",
                }:
                    self.assertEqual(archive.read(name), (ROOT / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
