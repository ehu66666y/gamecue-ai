"""Negative checks for the portable SDK, independent of model runtimes."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_kit import references, skill


class TextTests(unittest.TestCase):
    def test_no_link_leaves_kit_even_encoded(self):
        files = {"skills/f/SKILL.md": b"", "Guide/start.md": b""}
        def scan(link):
            return references(files, "skills/f/SKILL.md", f"[Use]({link})")
        self.assertEqual(scan("../../Guide/start.md#step"), 1)
        self.assertEqual(scan("../../Guide"), 1)
        self.assertEqual(scan("https://example.org/docs"), 0)
        for value in ("../../guide/start.md", "../../../Guide", "../../%2e%2e/Guide", "../missing",
                      "/Guide", "//example.org/Guide", "file:x", "C:%5cGuide", "javascript:run"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                scan(value)

    def test_engine_guide_version(self):
        import export
        for title in ("# GameCue AI in your project", "# 在自己的项目里使用 GameCue AI"):
            data = (title + "\n\nGameCue AI\n").encode()
            expected = title.replace("GameCue AI", "GameCue AI " + export.VERSION)
            stamped = export.engine_guide(data)
            self.assertEqual(stamped, (expected + "\n\nGameCue AI\n").encode())
            with self.assertRaises(ValueError):
                export.engine_guide(stamped)
        for header in (b"# Other\n", b"GameCue AI\n", b"# GameCue AI 0.9.7\n"):
            with self.assertRaises(ValueError):
                export.engine_guide(header)

    def test_skill_metadata(self):
        def check(name, value, extra=""):
            skill(name, f"---\nname: {name}\ndescription: {value}\n{extra}---\n\n# Task\n")
        check("my-role", '"Use for: one task. 换模型。"')
        check("my-role", "A simple phrase.")
        for value in ("", "A: B", "A # B", '"bad\\tformat"', "z" * 1025, '"<tag>"'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check("my-role", value)
        for name in ("-role", "my--role", "role-", "a_b", "MY", "a" * 65):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check(name, "Role")
        for extra in ("description: Other\n", "foo: bad\n"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                check("my-role", "A role", extra)
        with self.assertRaises(ValueError):
            skill("wrong", "---\nname: my-role\ndescription: okay\n---\n\n# Task\n")


class ProbeDirectoryTests(unittest.TestCase):
    def test_resolve_system_parent_before_allocating_private_directory(self):
        import tempfile
        from unittest.mock import patch
        import regression

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(strict=True)
            child = root / "child"
            child.mkdir()
            alias = child / ".."
            with patch.object(tempfile, "tempdir", str(alias)):
                with regression.probe_directory() as folder:
                    path = Path(folder)
                    self.assertEqual(path.parent, root)
                    regression.ledger.write(path / "probe", b"ok")
                    self.assertEqual((path / "probe").read_bytes(), b"ok")
                    with self.assertRaisesRegex(ValueError, "linked destination"):
                        regression.ledger.write(alias / path.name / "redirect", b"bad")
                    self.assertFalse((path / "redirect").exists())
                self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
