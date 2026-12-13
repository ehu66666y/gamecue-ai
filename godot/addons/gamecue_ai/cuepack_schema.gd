extends RefCounted
## No archive extraction or ResourceLoader. Only the fixed records below can enter the runtime.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Timeline := preload("res://addons/gamecue_ai/motion_timeline.gd")
const Clips := preload("res://addons/gamecue_ai/motion_clips.gd")
const NAMES := ["vocabulary.json", "reactions.json", "clips.json", "checks.json", "head.json"]
const MAX_PACK := 262144
const MAX_RECORD := 196608


static func fields(value: Variant, names: Array) -> bool:
	return value is Dictionary and value.size() == names.size() and value.has_all(names)


static func identifier(value: Variant) -> bool:
	if not Rules.valid_id(value, 48) or "." in value:
		return false
	var code: int = value.unicode_at(0)
	return (65 <= code and code <= 90) or (97 <= code and code <= 122)


static func _rows(value: Variant, low: int, high: int) -> bool:
	return value is Array and low <= value.size() and value.size() <= high


static func _ids(values: Variant, low := 0, high := 16) -> bool:
	if not _rows(values, low, high):
		return false
	for value in values:
		if not identifier(value) or values.count(value) != 1:
			return false
	return true


static func numeric(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= low and value <= high


static func _int(value: Variant, low: int, high: int) -> bool:
	return numeric(value, low, high) and int(value) == value


static func _digest(value: Variant) -> bool:
	if not value is String or value.length() != 64:
		return false
	for i in 64:
		if value[i] not in "0123456789abcdef":
			return false
	return true


static func _phrase(text: Variant) -> bool:
	if not text is String or text.length() > 160 or text.strip_edges().is_empty():
		return false
	for i in text.length():
		var c: int = text.unicode_at(i)
		if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or (c >= 48 and c <= 57):
			continue
		if not (c >= 0x4e00 and c <= 0x9fff) and text[i] not in " '!?,，。！？、-":
			return false
	return true


static func _record(line: String) -> Variant:
	if line.is_empty() or line.to_utf8_buffer().size() > MAX_RECORD:
		return null
	# No string field allows braces or brackets. Bound depth before parsing untrusted text.
	var depth := 0
	for i in line.length():
		var c := line.unicode_at(i)
		if c == 91 or c == 123:
			depth += 1
		elif c == 93 or c == 125:
			depth -= 1
		elif c == 46:
			# Packed numbers have up to nine fractional digits. The license is the
			# only string field that may contain a period.
			var end := i + 1
			while end < line.length() and line.unicode_at(end) >= 48 and line.unicode_at(end) <= 57:
				if end - i > 9:
					return null
				end += 1
		if depth < 0 or depth > 12:
			return null
	var parser := JSON.new()
	if parser.parse(line) != OK or JSON.stringify(parser.data, "", true, false) != line:
		return null # Reject duplicate keys, trailing commas, noncanonical or ambiguous values.
	return parser.data


static func _manifest(m: Variant) -> bool:
	if not fields(m, ["version", "id", "revision", "author", "license", "capabilities", "role", "rig", "unit", "languages", "files"]):
		return false
	return _int(m.version, 1, 1) and _int(m.revision, 1, 2147483647) and identifier(m.id) and \
		identifier(m.role) and identifier(m.rig) and _phrase(m.author) and _ids(m.languages, 1, 8) and \
		m.license is String and m.license in ["Apache-2.0", "MIT", "CC0-1.0", "CC-BY-4.0"] and \
		m.unit is String and m.unit == "normalized" and m.capabilities is Array and \
		m.capabilities == ["timeline", "curves"] and _rows(m.files, 4, 5)


static func _words(words: Variant, languages: Array) -> bool:
	if not words is Dictionary or words.is_empty() or words.size() > 32:
		return false
	for event in words:
		if not identifier(event) or not fields(words[event], languages):
			return false
		for item in words[event].values():
			if not fields(item, ["terms", "prompt"]) or not _phrase(item.prompt) or not _rows(item.terms, 1, 8):
				return false
			for term in item.terms:
				if not _phrase(term):
					return false
	return true


static func _curves(data: Variant, bank: RefCounted) -> bool:
	if not fields(data, ["version", "clips"]) or not _int(data.version, 1, 1) or not bank.load_pack(data):
		return false
	for clip in data.clips:
		if not fields(clip, ["id", "durationMs", "channels"]) or not identifier(clip.id):
			return false
		for track in clip.channels:
			if not fields(track, ["name", "keys"]) or not identifier(track.name):
				return false
			for point in track.keys:
				if not fields(point, ["ms", "value"]):
					return false
	return true


static func _exercise(rules: Variant, tests: Variant, words: Dictionary, bank: RefCounted) -> bool:
	if not _rows(rules, 1, 64) or not _rows(tests, 1, 64):
		return false
	for rule in rules:
		if not fields(rule, ["eventId", "require", "exclude", "repeat", "cooldownMs", "beats"]) or \
				not identifier(rule.eventId) or not words.has(rule.eventId) or not _ids(rule.require) or \
				not _ids(rule.exclude) or rule.repeat not in ["replace", "ignore", "queue", "replay"] or \
				not _rows(rule.beats, 1, 8):
			return false
		for beat in rule.beats:
			if not fields(beat, ["intentId", "delayMs"]) or not identifier(beat.intentId) or bank.duration_ms(beat.intentId) == 0:
				return false
	var covered := {}
	for test in tests:
		if not fields(test, ["eventId", "tags", "atMs", "expected"]) or not identifier(test.eventId) or \
				not words.has(test.eventId) or not _ids(test.tags) or not _int(test.atMs, 0, 4000) or \
				not _rows(test.expected, 0, 8):
			return false
		var probe := Timeline.new()
		if not probe.configure("probe", 0, rules):
			return false
		var received := []
		probe.due.connect(func(cue: Dictionary) -> void: received.append(cue.intentId))
		probe.trigger(test.eventId, test.tags, 0, 0)
		probe.tick(int(test.atMs))
		if received != test.expected:
			return false
		if not received.is_empty():
			covered[test.eventId] = true
	return covered.size() == words.size()


static func _head(data: Variant, words: Dictionary) -> bool:
	if not fields(data, ["encoder", "bindingSha256", "labels", "weights", "bias", "margin"]) or \
			not _digest(data.bindingSha256) or not _ids(data.labels, 2, 16) or \
			not words.has_all(data.labels) or not numeric(data.margin, 0.000001, 8):
		return false
	var enc: Variant = data.encoder
	if not fields(enc, ["modelSha256", "tokenizerSha256", "pooling", "width", "normalization"]) or \
			not _digest(enc.modelSha256) or not _digest(enc.tokenizerSha256) or \
			not enc.normalization is String or enc.normalization != "l2" or \
			enc.pooling not in ["mean", "last", "cls"] or not _int(enc.width, 1, 2048):
		return false
	var size: int = data.labels.size()
	if not _rows(data.weights, size, size) or not _rows(data.bias, size, size):
		return false
	for i in size:
		if not numeric(data.bias[i], -8, 8) or not _rows(data.weights[i], int(enc.width), int(enc.width)):
			return false
		for w in data.weights[i]:
			if not numeric(w, -8, 8):
				return false
	return true


static func read_pack(path: String) -> Dictionary:
	if path.get_extension() != "cuepack":
		return {"error": "extension"}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > MAX_PACK:
		return {"error": "file_or_size"}
	var raw := file.get_buffer(MAX_PACK + 1)
	file.close()
	var text := raw.get_string_from_utf8()
	if raw.size() > MAX_PACK or text.to_utf8_buffer() != raw or not text.ends_with("\n") or text.count("\n") not in [6, 7]:
		return {"error": "layout"}
	var lines := text.split("\n")
	if lines[0] != "CUEPACK/1 " + lines[1].sha256_text():
		return {"error": "manifest_digest"}
	var meta: Variant = _record(lines[1])
	if not _manifest(meta) or meta.files.size() != lines.size() - 3:
		return {"error": "manifest"}
	var data := []
	for i in meta.files.size():
		var entry: Variant = meta.files[i]
		var line := lines[i + 2]
		if not fields(entry, ["name", "bytes", "sha256"]) or not entry.name is String or \
				entry.name != NAMES[i] or not _digest(entry.sha256) or \
				not _int(entry.bytes, 1, MAX_RECORD) or entry.bytes != line.to_utf8_buffer().size() or entry.sha256 != line.sha256_text():
			return {"error": "entry_or_digest"}
		data.append(_record(line))
	var bank := Clips.new()
	if not _words(data[0], meta.languages):
		return {"error": "vocabulary"}
	if not _curves(data[2], bank):
		return {"error": "curves"}
	if not _exercise(data[1], data[3], data[0], bank):
		return {"error": "reaction_or_check"}
	if data.size() == 5 and not _head(data[4], data[0]):
		return {"error": "head"}
	var basis := (lines[2] + "\n" + lines[3] + "\n" + lines[4] + "\n").sha256_text()
	return {"meta": meta, "words": data[0], "rules": data[1], "clips": data[2].clips, "bank": bank,
		"head": data[4] if data.size() == 5 else {}, "basis": basis, "sha256": text.sha256_text()}
