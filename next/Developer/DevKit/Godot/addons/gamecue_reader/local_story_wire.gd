extends RefCounted
## Small, bounded JSON subset. Reject duplicate or escaped keys before any
## dictionary can collapse two competing instructions or decisions.
const Advisor := preload("story_advisor.gd")
const WEEKS := "weeks_same_beat_tone_weight"
const FIELDS := ["v","traits","choices","recent","habits","scene","plot","beat","tone",WEEKS]
const ENVELOPE := ["id","choices","created","model","object","system_fingerprint","service_tier","usage","timings"]
const LIMIT := 9223372036854775807

var _text := ""
var _at := 0
var _left := 0
var _bad := false


func _read(text: String) -> Dictionary:
	_text = text
	_at = 0
	_left = 512
	_bad = false
	var data: Variant = _value(0)
	_space()
	if _bad or _at != _text.length() or not data is Dictionary:
		return {}
	return data


func _space() -> void:
	while _at < _text.length() and _text[_at] in " \r\n\t":
		_at += 1


func _take(c: String) -> bool:
	_space()
	if _at == _text.length() or _text[_at] != c:
		return false
	_at += 1
	return true


func _quoted(key: bool) -> String:
	var s := ""
	if _take('"'):
		while _at < _text.length() and s.length() <= 1024:
			var c := _text[_at]
			_at += 1
			if c == '"':
				return s
			if c.unicode_at(0) < 32 or c.unicode_at(0) > 126:
				break
			if c == "\\":
				if key or _at == _text.length():
					break
				var index := "\"\\/nrt".find(_text[_at])
				if index < 0:
					break
				c = "\"\\/\n\r\t"[index]
				_at += 1
			s += c
	_bad = true
	return ""


func _number() -> Variant:
	var begin := _at
	while _at < _text.length() and _text[_at] in "0123456789":
		_at += 1
	if _at == begin or (_at - begin > 1 and _text[begin] == "0"):
		_bad = true
		return null
	if _at < _text.length() and _text[_at] == ".":
		_at += 1
		var fraction := _at
		while _at < _text.length() and _text[_at] in "0123456789":
			_at += 1
		if _at == fraction or _at - begin > 24:
			_bad = true
			return null
		return _text.substr(begin, _at - begin).to_float()
	var digits := _text.substr(begin, _at - begin)
	if digits.length() > 19 or (digits.length() == 19 and digits > str(LIMIT)):
		_bad = true
		return null
	return digits.to_int()


func _value(depth: int) -> Variant:
	_left -= 1
	if depth > 8 or _left < 0:
		_bad = true
		return null
	if _take("{"):
		var row := {}
		if _take("}"):
			return row
		while not _bad:
			var key := _quoted(true)
			if key.is_empty() or key.length() > 64 or row.has(key) or not _take(":"):
				_bad = true
				return null
			row[key] = _value(depth + 1)
			if _take("}"):
				return row
			if not _take(","):
				_bad = true
		return null
	if _take("["):
		var items := []
		if _take("]"):
			return items
		while not _bad:
			items.append(_value(depth + 1))
			if _take("]"):
				return items
			if not _take(","):
				_bad = true
		return null
	if _at == _text.length():
		_bad = true
		return null
	if _text[_at] == '"':
		return _quoted(false)
	if _text.substr(_at, 4) == "null":
		_at += 4
		return null
	return _number()


static func _only(row: Dictionary, fields: Array) -> bool:
	for key in row:
		if key not in fields:
			return false
	return true


static func _marker(value: Variant) -> bool:
	if not value is String or value.is_empty() or value.length() > 32:
		return false
	for c in value:
		if c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-":
			return false
	return true


static func _context(row: Dictionary) -> bool:
	return _marker(row.get("scene")) and _marker(row.get("plot")) and \
			_marker(row.get("beat")) and _marker(row.get("tone"))


static func _ids(values: Variant) -> bool:
	if not values is Array or values.size() > 8:
		return false
	var seen := {}
	for id in values:
		if not _marker(id) or seen.has(id):
			return false
		seen[id] = true
	return true


static func _bounded(value: Variant, maximum: int) -> bool:
	return value is int and value >= 0 and value <= maximum


## The normal advisor and the optional eight-week summary share the same
## public format. Do not send arbitrary prompts or extra fields to the server.
func permitted(instructions: String, prompt: String, count: int) -> bool:
	if instructions != Advisor.INSTRUCTIONS or prompt.length() > 4096 or "\\" in prompt or count < 1 or count > 8:
		return false
	var p := _read(prompt)
	if not _only(p, FIELDS) or not is_same(p.get("v"), 1) or not _context(p) or not _ids(p.get("traits")) or \
			not _ids(p.get("choices")) or p.choices.size() != count or "none" in p.choices or \
			not p.get("recent") is Array or p.recent.size() > 6 or not p.get("habits") is Array or p.habits.size() > 9:
		return false
	for e in p.recent:
		if not e is Dictionary or e.size() != 7 or not _context(e) or not _marker(e.get("id")) or \
				not _bounded(e.get("age_s"), 604800) or e.get("kind") not in ["observed","played","none"]:
			return false
	var seen := {}
	for h in p.habits:
		if not h is Dictionary or h.size() != 3 or not _marker(h.get("id")) or seen.has(h.id) or \
				not _bounded(h.get("count"),16) or not _bounded(h.get("weight"),16000):
			return false
		seen[h.id] = true
	if not seen.has("none") or not seen.has_all(p.choices):
		return false
	if not p.has(WEEKS):
		return true
	if not p[WEEKS] is Dictionary or p[WEEKS].size() != count + 1:
		return false
	for key in p[WEEKS]:
		if (key != "none" and key not in p.choices) or not _bounded(p[WEEKS][key],9180):
			return false
	return true


static func _metadata(value: Variant, inner := false) -> bool:
	if value is Dictionary:
		for key in value:
			for c in key:
				if c not in "abcdefghijklmnopqrstuvwxyz0123456789_":
					return false
			if key in ["choices","choice","message","content","tool_calls","tools","function_call"] or \
					not _metadata(value[key], true):
				return false
		return true
	return value == null or (inner and (value is int or value is float))


func reply(body: String, model: String, count: int) -> String:
	var data := _read(body)
	if not _only(data, ENVELOPE) or not is_same(data.get("model"), model) or \
			not is_same(data.get("object", "chat.completion"), "chat.completion") or \
			not data.get("created", 0) is int or not _metadata(data.get("usage")) or not _metadata(data.get("timings")):
		return ""
	for key in ["id","system_fingerprint","service_tier"]:
		if data.get(key) != null and not data[key] is String:
			return ""
	if not data.get("choices") is Array or data.choices.size() != 1 or not data.choices[0] is Dictionary:
		return ""
	var result: Dictionary = data.choices[0]
	if not _only(result, ["index","finish_reason","message","logprobs"]) or not is_same(result.get("index"),0) or \
			not is_same(result.get("finish_reason"), "stop") or result.get("logprobs") != null or \
			not result.get("message") is Dictionary:
		return ""
	var msg: Dictionary = result.message
	if not _only(msg, ["role","content","refusal"]) or msg.get("refusal") != null or \
			not is_same(msg.get("role"), "assistant") or not msg.get("content") is String or msg.content.length() > 64:
		return ""
	var answer := _read(msg.content)
	if answer.size() != 1 or not _bounded(answer.get("choice"),count):
		return ""
	return '{"choice":%d}' % answer.choice
