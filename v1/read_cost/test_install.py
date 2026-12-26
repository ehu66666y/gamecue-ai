"""Verify search positions independently of the C# binary-search reader."""
from base64 import b64decode
from itertools import product
from pathlib import Path
import re
import struct
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import reader

compiler = reader.component("read_cost/install")
dfa = reader.component("managed_speed/dfa")


def unpack(data):
    raw = b64decode(data, validate=True)
    return struct.unpack("<%dH" % (len(raw) // 2), raw)


def locate(table, text):
    steps = 6 * len(text)
    for start in range(1 if table[0] & 1 else len(text)):
        state = 1
        for i in range(start, len(text)):
            steps -= 1
            unit = ord(text[i])
            if steps < 0 or 0xd800 <= unit <= 0xdfff or text[i] != " " and text[i].isspace():
                return 0
            count = table[state] & ~1
            edges = range(state + 2, state + 2 + count, 2)
            state = next((table[j+1] for j in edges if unit == table[j]), table[state+1])
            if not state:
                break
            if table[state] & 1 and (not table[0] & 2 or i == len(text)-1):
                return start
    return -1


@unittest.skipIf(dfa.ast is None, "Optional CPython regex parser unavailable")
class SearchTests(unittest.TestCase):
    def test_leftmost_match_not_lost(self):
        texts = ["".join(row) for n in range(5) for row in product("a你! \ue001\n", repeat=n)]
        texts += ["a\t你", "a\u00a0你", "\ud800你a", "\ue001一", "鿿\ue001", "你a\n", "aa你aa!"]
        for pattern in (
            r"(?:^| )a(?!a)", r"(?<!a)你|(?=!)!", r"a{1,4}你$",
            r"(?:你[! ]$|a\z)", r"(?:[!a]*你){1,3}a", r"\A[一-鿿]{1,3}?\ue001",
            r"(?:\A([一-鿿]{1,3})\z|\A\ue001([一-鿿]+)\z)", r"[^你!]+a\z",
            r"(?:(?:a|你){1,3}|\s)!?", r"^a\b", r"(?<=a)(你+)",
        ):
            regex = re.compile(pattern.replace(r"\z", r"\Z"))
            table = unpack(compiler.compile_search(dfa, pattern))
            for text in texts:
                match = regex.search(text)
                if match:
                    first = locate(table, text)
                    self.assertTrue(0 <= first <= match.start(), (pattern, text, first, match.start()))

    def test_late_candidates_and_linear_fallback(self):
        table = unpack(compiler.compile_search(dfa, r"ab|你好"))
        self.assertEqual(locate(table, "a你好ab"), 1)
        self.assertEqual(locate(table, "aaa"), -1)
        self.assertEqual(locate(table, "\ud800ab"), 0)
        table = unpack(compiler.compile_search(dfa, r"a+b"))
        self.assertEqual(locate(table, "a" * 200), 0)

    def test_wide_range_never_rejects_a_han_character(self):
        table = unpack(compiler.compile_search(dfa, r"\A[一-鿿]\z"))
        for unit in range(0x4e00, 0xa000):
            self.assertEqual(locate(table, chr(unit)), 0)
        self.assertEqual(locate(table, "\ue001"), -1)

    def test_unproved_syntax_and_empty_matches_fall_back(self):
        for pattern in (r"\Gfoo", r"(a)\1", r"(?i:a)", r"\p{L}", r"(?<key>x)", r"^$", r"(?:a|b?)"):
            with self.assertRaises(dfa.Unsupported, msg=pattern):
                compiler.compile_search(dfa, pattern)

    def test_installer_preserves_pattern_timeout_and_other_host(self):
        runtime = reader.component("managed_speed/install").snippet("Screen")
        files = {"cs/LiteralGuard.cs": runtime.encode(), "gd/reader.gd": b"unchanged"}
        for file, names in compiler.RULES.items():
            files["cs/" + file + ".cs"] = "".join(
                f'    readonly LiteralGuard {name} = new LiteralGuard("a+b", 20, "a");\n'
                for name in names.split()).encode()
        before = dict(files)
        compiler.install(files, "cs/", "gd/", build.unique_replace, reader.component)
        self.assertEqual(files["gd/reader.gd"], before["gd/reader.gd"])
        for file, names in compiler.RULES.items():
            key = "cs/" + file + ".cs"
            restored, count = re.subn(rb', filter: "[A-Za-z0-9+/=]+"', b"", files[key])
            self.assertEqual(count, len(names.split()))
            self.assertEqual(restored, before[key])
        with self.assertRaises(ValueError):
            compiler.install(files, "cs/", "gd/", build.unique_replace, reader.component)


if __name__ == "__main__":
    unittest.main()
