@tool
extends RefCounted
## Text-only speech-act hint. No scene access, action selection or permission to act.
const LABELS := ["request", "history", "cancel", "clarify", "aside"]
const MAX_BYTES := 98304
const MAX_FEATURES := 1280

var _weights := {}
var _scale := 0.0


static func _number(value: Variant) -> bool:
	return (value is float or value is int) and is_finite(value)


func load_profile(path: String = "res://data/turn_model.json") -> bool:
	_weights = {}
	_scale = 0.0
	if path.is_empty() or not FileAccess.file_exists(path):
		return false
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() > MAX_BYTES:
		return false
	var data := JSON.new()
	if data.parse(file.get_as_text()) != OK:
		return false
	var p: Variant = data.data
	if not p is Dictionary or p.size() != 4 or not _number(p.get("version")) or p.version != 1:
		return false
	if not p.get("labels") is Array or p.labels != LABELS:
		return false
	if not _number(p.get("scale")) or p.scale <= 0 or p.scale > 64:
		return false
	var rows: Variant = p.get("weights")
	if not rows is Dictionary or rows.is_empty() or rows.size() > MAX_FEATURES:
		return false
	var has_signal := false
	for key in rows:
		var row: Variant = rows[key]
		if key.is_empty() or key.length() > 48 or not row is Array or row.size() != LABELS.size():
			return false
		for weight in row:
			if not _number(weight) or absf(weight) > 127 or int(weight) != weight:
				return false
			if weight != row[0]:
				has_signal = true
	if not has_signal:
		return false
	_weights = rows
	_scale = p.scale
	return true


# Keep token boundaries identical to tools/gamecue_fit/turn_model.py.
static func _tokens(text: String) -> Array[String]:
	var words: Array[String] = []
	if text.length() > 256 or text.to_utf16_buffer().size() > 512 or "<" in text or ">" in text or "```" in text:
		return []
	var start := -1
	for i in text.length():
		var c := text.unicode_at(i)
		if c < 32 or (c >= 127 and c <= 159) or (c >= 0x2028 and c <= 0x202e) or (c >= 0x2066 and c <= 0x2069):
			return []
		if (c >= 48 and c <= 57) or (c >= 65 and c <= 90) or (c >= 97 and c <= 122):
			if start < 0:
				start = i
			continue
		if start >= 0:
			words.append(text.substr(start, i - start).to_lower())
			start = -1
		if (c >= 0x3400 and c <= 0x4dbf) or (c >= 0x4e00 and c <= 0x9fff):
			words.append(text[i])
		elif c == 63 or c == 0xff1f:
			words.append("?")
		elif c == 33 or c == 0xff01:
			words.append("!")
	if start >= 0:
		words.append(text.substr(start).to_lower())
	for word in words:
		if word != "?" and word != "!":
			return words
	return []


func predict(text: String) -> Dictionary:
	if _weights.is_empty():
		return {}
	var words := _tokens(text)
	if words.is_empty():
		return {}
	var features := {}
	var previous := "^"
	for word in words:
		features[word] = true
		features[previous + " " + word] = true
		previous = word
	features[previous + " $"] = true
	var dots := [0, 0, 0, 0, 0]
	var hits := 0
	for key in features:
		if _weights.has(key):
			hits += 1
			var row: Array = _weights[key]
			for i in LABELS.size():
				dots[i] += int(row[i])
	if hits == 0:
		return {}
	var best := 0
	var second := -1
	for i in range(1, LABELS.size()):
		if dots[i] > dots[best]:
			second = best
			best = i
		elif second == -1 or dots[i] > dots[second]:
			second = i
	var factor := _scale / sqrt(float(hits))
	var total := 0.0
	for value in dots:
		total += exp((value - dots[best]) * factor)
	var runner_up := exp((dots[second] - dots[best]) * factor)
	return {"label":LABELS[best], "score":1.0 / total, "margin":(1.0 - runner_up) / total}
