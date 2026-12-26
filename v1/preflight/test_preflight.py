"""Exercise the generated command using only the standard library and source fixtures."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build

KIT = build.BASE / "Developer/DevKit"
INSTALLER = build.module("preflight_install", HERE / "install.py")


def generate():
    files = {build.SDK + name: (KIT / name).read_bytes()
             for name in ("run.py", "LESSON.md", "LESSON.zh-CN.md")}
    INSTALLER.install(files, build.SDK, build.unique_replace)
    return files


class PreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(cls.enterClassContext(TemporaryDirectory(prefix="gamecue-preflight-")))
        cls.script = cls.root / "validate.py"
        cls.script.write_bytes(generate()[build.SDK + "validate.py"])
        (cls.root / "lesson.json").write_bytes((KIT / "lesson.json").read_bytes())
        cls.validator = build.module("preflight_cli", cls.script)
        cls.runner = build.module("replay_comparison", KIT / "run.py")
        relay = build.module("preflight_relay", HERE.parent / "development/relay/relay_cases.py")
        spec, _ = relay.freeze()
        # Hold has two acceptable routes. Feed these turns without a single answer key.
        cls.data = dict(worlds=spec["worlds"], cases=[
            row["inputs"][:4] + ([] if row["truth"][0] == "hold" else row["truth"])
            for row in spec["rows"]])

    def setUp(self):
        self.scene = deepcopy(self.data)
        self.item = self.scene["worlds"][0]["items"][0]
        self.path = self.root / "scene.json"

    def invoke(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch.object(sys, "argv", [str(self.script), *args]):
            status = self.validator.main()
        return status, out.getvalue(), err.getvalue()

    def test_overlay_preserves_replay_and_refuses_collision(self):
        files = generate()
        self.assertEqual(files[build.SDK + "run.py"], (KIT / "run.py").read_bytes())
        self.assertEqual(files, generate())
        for name in ("LESSON.md", "LESSON.zh-CN.md"):
            self.assertIn(b"validate.py --scene mine.json", files[build.SDK + name])
            self.assertIn(b"v1/build.py --out", files[build.SDK + name])
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            INSTALLER.install(files, build.SDK, build.unique_replace)

    def test_standalone_no_host_or_project_imports(self):
        folder = self.root / "untrusted"
        folder.mkdir()
        for name in ("run.py", "json.py", "sitecustomize.py"):
            (folder / name).write_text("raise SystemExit(97)\n", encoding="utf8")
        (folder / "mine.json").write_text(json.dumps(self.scene), encoding="utf-8-sig")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        cmd = [sys.executable, "-I", "-B", "-S", str(self.script), "--scene", "mine.json", "--json"]
        child = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=15,
                               env={**os.environ, "PATH": "", "PYTHONPATH": str(folder)})
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(json.loads(child.stdout), dict(ok=True, worlds=3, items=6, cases=180))
        self.assertEqual(child.stderr, b"")
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_default_lesson_and_exact_relay_projection(self):
        code, out, err = self.invoke("--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), dict(ok=True, worlds=2, items=5, cases=14))
        self.assertTrue(all(len(t["names"]) == 16 for w in self.scene["worlds"] for t in w["items"]))
        self.assertEqual(self.validator.dataset(self.scene), self.runner.dataset(self.scene))

    def test_names_are_optional_and_duplicates_within_limit_remain_valid(self):
        names = self.item.pop("names")
        for values in (None, [], names[:15], names, [self.item["label"]] * 16):
            if values is not None:
                self.item["names"] = values
            with self.subTest(names=values):
                self.assertEqual(self.validator.dataset(self.scene), self.runner.dataset(self.scene))

    def test_utf16_case_limit_and_answer_key_match_replay(self):
        line = "\U0001f310" * 128
        case = ["rally", "en", line, "", "preview", "register", "river", "group"]
        self.scene["cases"] = [case]
        self.assertEqual(self.validator.dataset(self.scene), self.runner.dataset(self.scene))
        for index, value in ((2, line + "a"), (6, "absent")):
            self.scene["cases"] = [case.copy()]
            self.scene["cases"][0][index] = value
            for program in (self.validator, self.runner):
                with self.assertRaises(ValueError):
                    program.dataset(self.scene)

    def test_unencodable_alias_rejected_before_host_transfer(self):
        self.item["names"][0] = "\ud800"
        self.path.write_bytes(json.dumps(self.scene).encode())
        code, out, err = self.invoke("--scene", str(self.path))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Unicode", err)

    def test_overflow_has_locations_without_writes_or_dialogue(self):
        self.item["names"].append(self.item["label"])
        self.scene["cases"][0][2] = "private test dialogue"
        raw = json.dumps(self.scene).encode()
        self.path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "up to 16"):
            self.runner.dataset(self.scene)
        code, out, err = self.invoke("--scene", str(self.path))
        self.assertEqual((code, out), (1, ""))
        for part in ('world.id="rally"', 'item.id="river"', "17 entries", "limit 16",
                     "names[16] repeats label", "No entries were dropped"):
            self.assertIn(part, err)
        self.assertNotIn("private test", err)
        self.assertEqual(self.path.read_bytes(), raw)
        self.item["names"].append(self.item["names"][3])
        with self.assertRaisesRegex(ValueError, r"18 entries.*names\[17\] repeats names\[3\]"):
            self.validator.dataset(self.scene)
        self.assertEqual(len(self.item["names"]), 18)

    def test_rejects_wrong_alias_types_and_bad_entries(self):
        for values in (None, "single", {}, [False], [["nested"]], [None], [" "], ["a\nb"]):
            self.item["names"] = values
            with self.subTest(names=values):
                with self.assertRaises(ValueError):
                    self.runner.dataset(self.scene)
                with self.assertRaisesRegex(ValueError, 'item.id="river".*names'):
                    self.validator.dataset(self.scene)

    def test_bad_files_and_cases_fail_without_a_traceback(self):
        self.scene["cases"] = [["rally", "zh", "never print this", "unknown"]]
        missing = deepcopy(self.scene)
        del missing["worlds"][0]["actor"]
        malformed = (b"", b"{", b"\xff", b"[]", b"{}", b'{"worlds":[],"cases":[]}',
                     b'{"cases":0,"cases":[]}', b'{"worlds":NaN}', json.dumps(missing).encode(),
                     json.dumps(self.scene).encode(), json.dumps({**self.scene, "cases": []}).encode())
        for raw in malformed:
            self.path.write_bytes(raw)
            code, out, err = self.invoke("--scene", str(self.path), "--json")
            self.assertEqual((code, err), (1, ""))
            self.assertFalse(json.loads(out)["ok"])
            self.assertNotIn("never print this", out)
        code, out, err = self.invoke("--scene", str(self.root / "missing.json"))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("local scene file", err)


if __name__ == "__main__":
    unittest.main()
