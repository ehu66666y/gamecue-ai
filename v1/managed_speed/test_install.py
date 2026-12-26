"""Check conservative search bounds independently of any speech corpus."""
from base64 import b64decode
from itertools import product
from pathlib import Path
import re
import struct
import sys
import unittest

if __package__:
    from . import dfa, install
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import dfa
    import install


def unpack(data):
    raw = b64decode(data, validate=True)
    return struct.unpack("<%dH" % (len(raw) // 2), raw)


def candidate(table, text):
    """Read the packed layout using linear dispatch instead of binary search."""
    mode = table[0]
    if mode == 5:
        return max(0, len(text)-table[1])
    if mode >= 2:
        for i, c in enumerate(text):
            buckets = [1 + (ord(c) & 127)]
            if i+1 < len(text):
                buckets.append(129 + ((ord(c)*197 + ord(text[i+1])) & 255))
            for bucket in buckets:
                k = table[bucket]
                while k:
                    word = "".join(map(chr, table[k+2:k+2+table[k+1]]))
                    if text.startswith(word, i):
                        return 0 if mode == 6 else max(0, i-mode+2)
                    k = table[k]
        return -1
    if table[1] & 1:
        return 0
    n, result = 1, -1
    indices = range(len(text))
    for i in reversed(indices) if mode else indices:
        c = text[i]
        if c != " " and c.isspace() or 0xd800 <= ord(c) <= 0xdfff:
            return 0
        moves = {table[k]: table[k+1] for k in range(n+2, n+2+(table[n] & ~1), 2)}
        n = moves.get(ord(c), table[n+1])
        if not n:
            break
        if table[n] & 1:
            if mode == 0:
                return 0
            result = i
    return result


@unittest.skipIf(dfa.ast is None, "No optional CPython regex parser")
class ConservativeScreens(unittest.TestCase):
    def covers(self, compiler, patterns):
        alphabet = "abc你 \n"
        texts = ["".join(row) for n in range(5) for row in product(alphabet, repeat=n)]
        texts.extend(["a\tb", "a\u3000b", "a\u00a0b", "a\ud800b", "ababa", "你好abc\n"])
        for pattern in patterns:
            table = unpack(compiler(pattern))
            regex = re.compile(pattern.replace(r"\z", r"\Z"))
            for text in texts:
                match = regex.search(text)
                if match:
                    start = candidate(table, text)
                    self.assertTrue(0 <= start <= match.start(), (pattern, text, start, match.start()))

    def test_every_possible_start_survives(self):
        self.covers(dfa.packed, [
            r"ab|c你", r"(?:a|b)?[ab]{1,3}c\z", r"^(?:[ab]+|b?c)$", r"a[^bc]*b$",
            r"(?:[^a]c|[^b]c)\z", r"(?:(?<!a)b|(?=c)c)[\s,]*\z",
            r"(?:(?:ab)+|a{2,3}|[a-c]你)", r"^a(?:bc)?", r"\A\s*b\z",
            r"[a-z-]+", r"(?=ab)ab", r"^$|b", r"(|b?c)", r"(?<!你)(a|b)c",
        ])

    def test_prefix_delay_and_hash_collisions(self):
        self.covers(dfa.prefix, [
            r"ab|a[bc]|你", r"(?:^|[^a-z])ab", r".?c你", r"\b(?:abc|bca|cab)",
            r"[\s.,]b", r"(?:(?=ab)a|c)b", r"(?<!a)你(?:b|c)", r"a{1,2}b",
        ])

    def test_substring_witnesses(self):
        self.covers(dfa.witness, [
            r"(?:a.{0,2}b|c[^a]*你)", r"(?=b)b|(?<=a)c", r"[ac]b+",
            r"(?:\s|你)?a[bc]", r"(?:(?:a|b)?你|[abc]{2,3}c)", r"a(?:b?c)*",
        ])

    def test_tail_has_room_for_final_newline(self):
        self.covers(dfa.tail, [r"ab$", r"(?:你$|[ab]c$)", r"(?:^$|[^a]$|abc\z)"])

    def test_unproven_patterns_defer(self):
        for pattern in (r"(?i)a", r"(?i:a)", r"(?<word>abc)", r"\p{Letter}", r"\Gfoo",
                        r"(a)\1", r"\123", r"[a-z-[bd]]", r"(?s:.)"):
            with self.assertRaises(dfa.Unsupported, msg=pattern):
                dfa.packed(pattern)
        for compiler, pattern in ((dfa.prefix, r".*b"), (dfa.witness, r"(a|.*)"),
                                  (dfa.tail, r"ab$|ba"), (dfa.tail, r"b.*$")):
            with self.assertRaises(dfa.Unsupported, msg=pattern):
                compiler(pattern)


class ModelOverlay(unittest.TestCase):
    def test_all_five_heads_keep_binary_data_and_validation(self):
        home = Path(__file__).resolve().parents[2] / "next/Developer/DevKit/CSharp/Runtime"
        names = ["SegmentHead", "CommitmentHead", "ExplanationHead", "SpeechActHead", "MentionHead"]
        files = {name+".cs": (home/(name+".cs")).read_bytes() for name in names}
        before = dict(files)

        def replace(data, key, old, new):
            self.assertEqual(data[key].count(old.encode()), 1)
            data[key] = data[key].replace(old.encode(), new.encode())

        install._models(files, "", replace)
        for key, raw in before.items():
            self.assertEqual(raw.split(b"Convert.FromBase64String(")[1].split(b");")[0],
                             files[key].split(b"Convert.FromBase64String(")[1].split(b");")[0])
            self.assertEqual(raw.count(b"throw new InvalidDataException"),
                             files[key].count(b"throw new InvalidDataException"))
            self.assertIn(b"features.Scores(text, phase, shared)", files[key])
        with self.assertRaises(ValueError):
            install._models(files, "", replace)


if __name__ == "__main__":
    unittest.main()
