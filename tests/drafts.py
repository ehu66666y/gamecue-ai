"""Offline developer-tool checks for the cabin vocabulary."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from drafts import export, make, read


class Review(unittest.TestCase):
    def setUp(self):
        self.data = make(read(ROOT / "examples/cabin/drafts.json"))

    def test_no_implicit_consent(self):
        self.assertEqual(len(self.data["rows"]), 72)
        self.assertEqual(set(self.data["labels"]), {"wait", "bring", "warm", "visit"})
        self.data["rows"][1]["approved"] = "true"
        with self.assertRaises(ValueError):
            export(self.data, [])

    def test_reviewed_only(self):
        row = self.data["rows"][1]
        row["approved"] = True
        result = export(self.data, [])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["expected"], "wait")
        self.assertEqual(set(result[0]), {"id", "language", "input", "expected"})

    def test_protected_phrases(self):
        row = self.data["rows"][0]
        row["approved"] = True
        with self.assertRaisesRegex(ValueError, "protected"):
            export(self.data, read(ROOT / "benchmarks/cabin-inputs.json"))
        with self.assertRaisesRegex(ValueError, "protected"):
            export(self.data, [{"input": row["input"] + "？"}])


if __name__ == "__main__":
    unittest.main()
