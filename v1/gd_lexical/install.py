"""Avoid clause-local parsing whose result cannot affect the outer decision."""
from hashlib import sha256


# The dependency reduction below is specific to these three pure stages.
# Recheck the proof if cancellation, attribution or any scoped rule changes.
RULES = "ee060812b16180dd44e5b66ad753c9ceb85ff957c5ff0f46fb953f1ada5d2aa6"


def install(files: dict[str, bytes], cs: str, gd: str, replace):
    path = gd.removesuffix("gamecue_reader/") + "gamecue_ai/command_language.gd"
    source = files[path].decode("utf8")

    def section(first, after):
        start = source.index("static func " + first + "(")
        return source[start:source.index("\n" + after, start)].strip()

    joined = section("_joined", "# END command_grammar.py")
    rules = "\n".join((section("_hit", "const BIT_INDEX"),
                       section("_boundary", "static func _veto("), joined))
    if sha256(rules.encode("utf8")).hexdigest() != RULES:
        raise ValueError("Recheck clause dependencies against the new command grammar")

    replace(files, path, """	var seen := false
	for span: RegExMatch in parts:""", """	var seen := false
	var preview := ":" not in pick
	var correction := not preview and has_item and has_verb
	var comments := preview and many_items and (gate[9] != 0 or gate[57] != 0)
	for span: RegExMatch in parts:""")
    start = joined.index("\t\tvar local := candidates(part)")
    stop = joined.index('\t\tvar plan := ""', start)
    replace(files, path, joined[start:stop], """		# For a single-item preview only vetoes and attributed commands
		# can override the result. A named clause is neither a source nor
		# a veto. It resets earlier vetoes and closes the source prefix.
		# Keep any earlier source and process every following clause.
		if n > 0 and preview and not many_items and not deny:
			veto = false
			seen = true
			continue
		var local := candidates(part)
		# _boundary reads only the plan's cancel and preview flags. Keep
		# every possible soft stop (rule 6) and group choice (rule 13).
		# Remark, predicate and blocked flags feed the correction branch.
		# Commentary also matters to a multi-item preview. Attribution
		# needs a source before the first named or verbal clause.
		var need := (
				(n == 0 and ((local[6] != 0 and _hit(6, local, part)) or
						(correction and v == 0 and local[132] != 0))) or
				(n > 1 and local[13] != 0) or
				(v == 0 and n > 0 and (correction or
						(comments and (local[2] != 0 or local[101] != 0)))) or
				(v > 0 and n <= 1 and (correction or (preview and deny and n > 0)) and
						(local[133] != 0 or local[44] != 0 or local[42] != 0)))
""")
