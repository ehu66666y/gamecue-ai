# Only the verified, immutable sign table is passed to the local worker.
static func read_delivery(source: String, expected: String) -> Dictionary:
	if source.length() < 10 or source.length() > 163840 or expected.length() != 64 or \
			not source.ends_with("\n") or source.sha256_text() != expected:
		return {}
	var rows := source.split("\n", true, 4098)
	if rows.size() < 3 or rows.size() > 4098 or rows[0] != "GCVM1":
		return {}
	var previous := ""
	var cues := {}
	for i in range(1, rows.size()-1):
		var fields := rows[i].split("\t", true, 2)
		if fields.size() != 2 or not _marker(fields[0]) or fields[0] <= previous or \
				fields[1] not in ["+", "-", "?"]:
			return {}
		previous = fields[0]
		cues[previous] = 1 if fields[1] == "+" else (-1 if fields[1] == "-" else 0)
	cues.make_read_only()
	return cues
