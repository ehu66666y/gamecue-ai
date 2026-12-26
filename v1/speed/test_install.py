"""Tests for the compiler's rejection logic, independent of measured prompts."""
from itertools import product
from pathlib import Path
import re
import unittest

if __package__:
    from . import hints, install
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import hints, install


class ReaderCompiler(unittest.TestCase):
    def test_grouped_boolean_search(self):
        terms = ["r", "ra", "he", "hello", "hello ", "hel", "held", "help", "hello",
                 "你", "他俩", "他", "我们", "一会儿", "we'll", " and ", "、"]
        compact = re.compile(hints.words(terms))
        for sample in terms + ["x", "a", "🚪", "还没", "we", " others ", "你们先走"]:
            for prefix, tail in product(("", "a", " ", "我", "🚪"), ("", "x", ".", "先")):
                line = prefix + sample + tail
                self.assertEqual(any(s in line for s in terms), bool(compact.search(line)), line)
        for invalid in ([], [""], ["he?"], ["a|b"], ["(a)"], ["[ik]"], [r"w\d"]):
            with self.assertRaises(ValueError):
                hints.words(invalid)

    def test_unproved_branches_do_not_filter(self):
        for pattern in (r"(?i)stop", r"(?i:go)", r"\p{Letter}", r"(go)\1",
                        r"(?:stop|.*)", r"(?:ab)?", r"(?=test)", r"(?!never)"):
            self.assertFalse(install._proof(pattern, False), pattern)

    @unittest.skipIf(install.tree is None, "No optional regex syntax tree")
    def test_every_matching_arm_has_a_witness(self):
        examples = (
            r"(?:a|[b你])c?", r"(?:a{2,3}|你[ab]c)", r"(?=[ab])a[bc]*你",
            r"^a(?:[bc]|你)?b$", r"ab(?=c)c", r"ab[^x]c", r"(?:a你|b){2,}",
            r"abc你a|c[ab]你ca", r"ab(?<!x)ca", r"(?:a|b).{0,2}c", r"ab[0-3]c", r"(?:^|\W)ab|bc",
        )
        alphabet = "abc你0!"
        subjects = ["".join(t) for n in range(1, 6) for t in product(alphabet, repeat=n)]
        for surface in (False, True):
            for pattern in examples:
                proof = install._proof(pattern, surface)
                self.assertTrue(proof, pattern)
                regex = re.compile(pattern)
                for line in filter(regex.search, subjects):
                    keys = set()
                    raw, letters = 1, 0
                    for c in line:
                        raw = ((raw & 0xffffffff) << 16) | ord(c)
                        keys.update(((0, ord(c)), (0, raw & 0xffffffff), (0, raw)))
                        if not surface and (letters or "a" <= c <= "z"):
                            letters = ((letters << 5) | (ord(c)-96 if "a" <= c <= "z" else 0)) & 0x1ffffff
                            keys.update(((1, letters & 0xfffff), (2, letters)))
                    self.assertTrue(any((t, k) in keys for _, t, k in proof), (pattern, line))

    def test_mask_extension_keeps_existing_lanes(self):
        base = Path(__file__).resolve().parents[2] / "next" / "Developer" / "DevKit"
        gd = "Godot/addons/gamecue_reader/"
        reader = gd + "speech_reader.gd"
        files = {k: (base/k).read_bytes() for k in (reader, gd+"speech_signals.gd")}

        def replace(data, key, before, after):
            self.assertEqual(data[key].count(before.encode()), 1)
            data[key] = data[key].replace(before.encode(), after.encode(), 1)

        old = files[reader].decode()
        install._filters(files, gd, replace)
        new = files[reader].decode()
        for name in ("MASK_WORDS", "LETTERS4", "LETTERS5", "SURFACE_TESTS"):
            original = install._table(old, name)[1]
            compiled = install._table(new, name)[1]
            for key in original.keys() | compiled.keys():
                if name == "SURFACE_TESTS":
                    a, b, c = compiled[key]
                    self.assertEqual(original.get(key, [0, 0, 0]), [a, b, c & ((1 << 30)-1)])
                else:
                    self.assertEqual(original.get(key, []), [x for x in compiled[key] if x >> 56 < 20])
        self.assertEqual(new.count("_hear_result(text,frame,tick,offered_verb,subject,scan,shown)"), 1)


    @unittest.skipIf(install.tree is None, "No optional regex syntax tree")
    def test_clause_proof_uses_only_the_original_marked_line(self):
        sample = '''const MASK_WORDS := {
}
const LETTERS4 := {
}
const LETTERS5 := {
}
static var _cl_retract := RegEx.create_from_string("(?:cancel|停下)")
static var _cl_future := RegEx.create_from_string("(?i)notyet")
func _passes():
	turn._required = required
func _read_scope():
	var line: String = u.line
	if _cl_retract.search(line) != null:
		return _cl_retract.search(text)
	return _cl_future.search(line)
func _complement():
	var line: String = u.line
	line = "new"
	return _cl_retract.search(line)
'''

        def patch(source):
            files = {"speech_reader.gd": source.encode()}

            def replace(table, key, before, after):
                self.assertEqual(table[key].count(before.encode()), 1)
                table[key] = table[key].replace(before.encode(), after.encode())

            install.scope_filters(files, "", replace)
            return files["speech_reader.gd"].decode()

        result = patch(sample)
        self.assertEqual(result.count("if (hints &"), 1)
        self.assertIn('u.get("_required", -1)', result)
        self.assertIn("return _cl_future.search(line)", result)
        self.assertIn("return _cl_retract.search(text)", result)
        self.assertIn("return _cl_retract.search(line)", result)
        self.assertEqual(patch(sample.replace("turn._required", "unknown")), sample.replace("turn._required", "unknown"))
        with self.assertRaisesRegex(ValueError, "Recheck clause subject"):
            patch(sample.replace("if _cl_retract", 'line = "other"\n\tif _cl_retract'))


    @unittest.skipIf(install.tree is None, "No optional regex syntax tree")
    def test_answer_uses_spare_bits_same_subject_and_proved_arms_only(self):
        sample = '''const SURFACE_TESTS := {
	119: [1, 4, 9],
}
static var _cl_stance_hint := RegEx.create_from_string("try|先别")
static var _cl_roles_hint := RegEx.create_from_string("(?:wait|.*)")
func _surface_tests(line: String, scan: Dictionary) -> void:
	scan.surface_mask = -1
	var dialogue := 2
	scan._dialogue = dialogue
	if get_script().get_base_script() == null:
		scan._raw_proof = surface

func _answer():
	var folded: String = scan.text if scan.has("text") else Language._normalize(text)
	if _cl_stance_hint.search(folded) != null:
		return _cl_stance_hint.search(other)
	return _cl_roles_hint.search(folded)
'''

        def patch(source):
            files = {"speech_reader.gd": source.encode()}

            def replace(table, key, before, after):
                self.assertEqual(table[key].count(before.encode()), 1)
                table[key] = table[key].replace(before.encode(), after.encode())

            install.answer_filters(files, "", replace)
            return files["speech_reader.gd"].decode()

        generated = patch(sample)
        self.assertIn('if scan.get("_answer_line") == folded else -1', generated)
        self.assertEqual(generated.count("if (answer_bits &"), 1)
        self.assertIn("return _cl_roles_hint.search(folded)", generated)
        self.assertIn("return _cl_stance_hint.search(other)", generated)
        rows = install._table(generated, "SURFACE_TESTS")[1]
        self.assertEqual(rows[119], [1, 4, 9])
        self.assertEqual(sum(bool(row[1] >> 52) for row in rows.values()), 2)
        with self.assertRaisesRegex(ValueError, "subject"):
            patch(sample.replace("if _cl_stance_hint", 'folded = "other"\n\tif _cl_stance_hint'))
        with self.assertRaisesRegex(ValueError, "column width"):
            patch(sample.replace("[1, 4, 9]", f"[1, {1 << 52}, 9]"))


if __name__ == "__main__":
    unittest.main()
