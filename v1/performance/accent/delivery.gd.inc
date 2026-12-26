static func _table_int(text: String, lower: int, upper: int) -> bool:
	if text.length() < 1 or text.length() > 5 or not text.is_valid_int():
		return false
	var value := text.to_int()
	return lower <= value and value <= upper and str(value) == text


# Only the verified, immutable table is passed to the local worker.
static func read_delivery(source: String, expected: String) -> Dictionary:
	if source.length() < 10 or source.length() > 180240 or expected.length() != 64 or \
			not source.ends_with("\n") or source.sha256_text() != expected:
		return {}
	var rows := source.split("\n", true, 4098)
	var compare := rows[0].begins_with("GCVM3\t")
	if not compare and source.length() > 163840:
		return {}
	var context := compare or rows[0] == "GCVM2"
	if rows.size() < 3 or rows.size() > 4098 or (not context and rows[0] != "GCVM1"):
		return {}
	var previous := ""
	var cues := {}
	if context:
		cues[":"] = 3 if compare else 2 # Outside the marker alphabet.
	if compare:
		var header := rows[0].split("\t", true, 3)
		if header.size() != 3 or not _table_int(header[1], 1, 4000) or not _table_int(header[2], 1, 300):
			return {}
		cues[":shift"] = header[1].to_int()
		cues[":seconds"] = header[2].to_int()
	for i in range(1, rows.size()-1):
		var fields := rows[i].split("\t", true, 3)
		if fields.size() != (3 if compare else 2) or fields[0] <= previous:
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
		if compare:
			if not _table_int(fields[2], -2000, 2000):
				return {}
			cues[":" + previous] = fields[2].to_int()
	cues.make_read_only()
	return cues
