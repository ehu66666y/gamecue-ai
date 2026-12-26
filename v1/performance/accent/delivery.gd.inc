# Only the verified, immutable sign table is passed to the local worker.
static func read_delivery(source: String, expected: String) -> Dictionary:
	if source.length() < 10 or source.length() > 163840 or expected.length() != 64 or \
			not source.ends_with("\n") or source.sha256_text() != expected:
		return {}
	var rows := source.split("\n", true, 4098)
	var context := rows[0] == "GCVM2"
	if rows.size() < 3 or rows.size() > 4098 or (not context and rows[0] != "GCVM1"):
		return {}
	var previous := ""
	var cues := {}
	if context:
		cues[":"] = 2 # Outside the marker alphabet.
	for i in range(1, rows.size()-1):
		var fields := rows[i].split("\t", true, 2)
		if fields.size() != 2 or fields[0] <= previous:
			return {}
		previous = fields[0]
		if context:
			if (previous.length() < 3 or previous[1] != ":" or previous[0] not in ["t", "p", "o"]
					or not _marker(previous.substr(2))):
				return {}
		elif not _marker(previous):
			return {}
		match fields[1]:
			"+": cues[previous] = 1
			"-": cues[previous] = -1
			"?": cues[previous] = 0
			"++", "--":
				if not context or previous[0] != "t":
					return {}
				cues[previous] = 2 if fields[1] == "++" else -2
			_: return {}
	cues.make_read_only()
	return cues
