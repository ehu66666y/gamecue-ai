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


if __name__ == "__main__":
    unittest.main()
