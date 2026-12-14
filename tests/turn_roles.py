"""Determinism, grammar and fast-path parity. No evaluation inputs are read here."""

from collections import Counter
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from gamecue_fit import turn_roles as roles


class RoleProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = roles.data()
        cls.weights = roles.fit(cls.rows)

    def test_repeatable_quantization(self):
        self.assertEqual(self.weights, roles.fit(list(reversed(self.rows))))
        self.assertTrue(all(len(row) == len(roles.LABELS) and
                            all(type(q) is int and -127 <= q <= 127 for q in row)
                            for row in self.weights.values()))
        self.assertEqual(roles.gd(self.weights).encode(), roles.GD.read_bytes())
        self.assertEqual(roles.cs(self.weights).encode(), roles.CS.read_bytes())

    def test_authored_classes(self):
        counts = Counter(tag for tag, _ in self.rows)
        self.assertEqual(set(counts), set(roles.LABELS))
        self.assertGreaterEqual(min(counts.values()), 10)
        self.assertIn("can't tell", roles.features("I can’t tell"))
        self.assertIn("拿 伞", roles.features("先拿伞吧"))
        self.assertEqual(roles.infer("###", self.weights), ("", 0))
        for line in ("zxcvbnm", "never mind", "今天吃什么", "please 手边"):
            name, margin = roles.infer(line, self.weights)
            self.assertTrue(name in roles.LABELS or name == "")
            self.assertTrue(0 <= margin <= 1000)

    def test_monolingual_fast_paths(self):
        lines = [s.lower() for _, s in self.rows] + [
            "?", '"', "?!", "123", "it is fine", "停下", "你在说\"停下\"吗？",
            "i don't want that one", "换成 BLUE".lower(), "等一等...", "ok，that's fine",
        ]
        for name, source in roles.RULES.items():
            self.assertIsNone(re.search(source, ""), name)
            split = roles.SPLITS[name]
            if not split:
                continue
            left = re.compile(source[:abs(split)-1])
            right = re.compile(source[split:] if split > 0 else source)
            both = re.compile(source)
            for line in lines:
                pattern = left if not re.search(r"[a-z]", line) else right if line.isascii() else both
                self.assertEqual([m.span() for m in both.finditer(line)],
                                 [m.span() for m in pattern.finditer(line)], name)


if __name__ == "__main__":
    unittest.main()
