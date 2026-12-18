"""Exercise Fit recipe path boundaries with synthetic JSON only. No model or engine."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "Developer/autofit"))
import encoder_recipe as recipe


class RecipePaths(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE, prefix="fit-paths-")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.root = self.folder / "Project"
        self.file = self.root / "recipe.json"
        self.data = self.root / "inputs"
        self.data.mkdir(parents=True)
        self.task = {"id": "ask", "kind": "answer", "fallback": "other",
                     "sources": {"en": "inputs/desk.json"}, "train": "inputs/train.json",
                     "calibration": "inputs/calibration.json", "validation": "inputs/validation.json",
                     "test": "absent/reserved.json"}
        self.specs = [self.task]
        self.save(self.data / "desk.json", {"cues": [
            {"id": "ask", "kind": "dialogue", "fallback": "Unknown", "routes": [
                {"id": "up", "label": "Up", "text": "Go upstairs."},
                {"id": "down", "label": "Down", "text": "Go downstairs."}]}]})
        for split in ("train", "calibration", "validation"):
            self.save(self.root / self.task[split], [
                {"id": split + label, "language": "en", "input": split + " " + label, "expected": label}
                for label in ("up", "down", "other")])

    @staticmethod
    def save(path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def configure(self):
        self.save(self.file, {"version": 1, "environment": "demo", "tasks": self.specs})

    def opened(self, allowed):
        original = Path.open

        def watch(path, *args, **kwargs):
            self.assertIn(path, allowed, f"unexpected read: {path.name}")
            return original(path, *args, **kwargs)

        return patch.object(Path, "open", watch)

    def refused(self, reason):
        self.configure()
        with self.opened([self.file]), self.assertRaisesRegex(ValueError, "^" + reason + "$"):
            recipe.load(self.file)

    def link(self, src, dest):
        try:
            dest.symlink_to(src, target_is_directory=src.is_dir())
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            self.skipTest("Windows symlink privilege unavailable")

    def test_local_nested_paths_and_absent_test(self):
        self.task["train"] = "inputs/./sub/../train.json"
        self.task["calibration"] = r"inputs\calibration.json"
        self.configure()
        development = [self.file, *(self.data / (name + ".json") for name in ("desk", "train", "calibration"))]
        with self.opened(development):
            environment, tasks = recipe.load(self.file)
        self.assertEqual(environment, "demo")
        with self.opened([self.data / "validation.json"]):
            self.assertEqual(len(recipe.held_out(tasks)["ask"]), 3)

    def test_present_test_is_never_opened(self):
        self.task["test"] = "inputs/reserved.json"
        (self.data / "reserved.json").write_bytes(b"not a JSON document")
        self.configure()
        with self.opened([self.file, *(self.data / (name + ".json")
                                       for name in ("desk", "train", "calibration", "validation"))]):
            _, tasks = recipe.load(self.file)
            recipe.held_out(tasks)

    def test_external_test_is_only_a_name(self):
        self.task["test"] = "../unavailable/private-test.json"
        self.configure()

        def guard(method):
            def wrapped(path, *args, **kwargs):
                self.assertFalse({"unavailable", "private-test.json"}.intersection(path.parts))
                return method(path, *args, **kwargs)
            return wrapped

        with patch.multiple(Path, **{key: guard(getattr(Path, key))
                                    for key in ("stat", "lstat", "open", "resolve")}):
            _, tasks = recipe.load(self.file)
            self.assertEqual(len(recipe.held_out(tasks)["ask"]), 3)

    def test_external_paths(self):
        for name in ("../outside.json", r"..\outside.json", "/outside.json", "C:/outside.json",
                     "//host/share/x.json", "inputs/file:stream.json", "inputs./train.json"):
            with self.subTest(name=name):
                self.task["train"] = name
                self.refused("expected-relative-json")

    def test_reservations_cover_every_task_before_context_read(self):
        for field in ("sources", "train", "calibration", "validation"):
            with self.subTest(field=field):
                path = "desk" if field == "sources" else field
                self.specs = [self.task, {**self.task, "id": "second",
                                         "test": f"inputs/sub/../{path}.json"}]
                self.refused("overlapping-files")
        self.specs = [self.task, {**self.task, "id": "second", "validation": "inputs/train.json"}]
        self.refused("overlapping-files")

    def test_linked_ancestor_and_leaf(self):
        self.link(self.data, self.root / "alias")
        self.task["train"] = "alias/train.json"
        self.task["test"] = "inputs/train.json"
        self.refused("linked-file")
        self.task["train"] = "inputs/train.json"
        self.task["test"] = "alias/train.json"
        self.refused("linked-file")
        self.task["test"] = "absent/reserved.json"
        self.link(self.data / "train.json", self.root / "alias.json")
        self.task["train"] = "alias.json"
        self.refused("linked-file")

    def test_hard_link(self):
        os.link(self.data / "train.json", self.folder / "outside.json")
        self.refused("linked-file")

    def test_file_identity_also_reserves_short_name_aliases(self):
        self.task["test"] = "inputs/TRAIN~1.JSON"
        original = Path.lstat

        def metadata(path):
            return original(self.data / "train.json" if path.name == "TRAIN~1.JSON" else path)

        with patch.object(Path, "lstat", metadata):
            self.refused("overlapping-files")

    def test_reparse_directory_without_symlink_mode(self):
        original = Path.lstat

        def metadata(path):
            if path == redirected:
                return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            return original(path)

        redirected = self.data
        with patch.object(Path, "lstat", metadata):
            self.refused("linked-file")
        _, tasks = recipe.load(self.file)
        redirected = self.root
        with patch.object(Path, "lstat", metadata), self.opened([]), self.assertRaisesRegex(ValueError, "linked-file"):
            recipe.held_out(tasks)

    def test_recheck_delayed_validation(self):
        self.configure()
        _, tasks = recipe.load(self.file)
        os.link(self.data / "validation.json", self.folder / "new-link.json")
        with self.opened([]), self.assertRaisesRegex(ValueError, "linked-file"):
            recipe.held_out(tasks)

    def test_explicit_parent_can_be_a_system_alias(self):
        self.configure()
        self.link(self.root, self.folder / "tmp")
        _, tasks = recipe.load(self.folder / "tmp" / "recipe.json")
        self.assertEqual(len(recipe.held_out(tasks)["ask"]), 3)


if __name__ == "__main__":
    unittest.main()
