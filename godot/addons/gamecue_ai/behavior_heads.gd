extends RefCounted
## Local cosmetic modulation and optional help prompts. No action, transcript or object registry.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const CUES := ["need", "look_back", "pause", "retry"]
const AXES := ["intensity", "urgency", "spatialDelta"]
const WINDOW_MS := 3000
const PROMPT_MS := 1800
const MAX_CLOCK := 9007199254740991

var silent := false:
	set(value):
		silent = value
		if silent:
			cancel()

var _profile := {}
var _clock := -1
var _through := -1
var _last_offer := -1
var _active := false


func _valid_head(head: Variant, width: int) -> bool:
	if not head is Dictionary or not head.get("weights") is Array or head.weights.size() != width:
		return false
	for key in ["scale", "bias"]:
		var x: Variant = head.get(key)
		if not (x is int or x is float) or not is_finite(x) or absf(x) > 64:
			return false
	if head.scale <= 0:
		return false
	for w in head.weights:
		if not (w is int or w is float) or not is_finite(w) or w < -127 or w > 127 or int(w) != w:
			return false
	return true


func load_profile(path := "res://data/behavior.json") -> bool:
	reset()
	_profile = {}
	if not FileAccess.file_exists(path):
		return false
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() > 65536:
		return false
	var parsed := JSON.new()
	if parsed.parse(file.get_as_text()) != OK:
		return false
	var p: Variant = parsed.data
	if not p is Dictionary or p.get("version") != 1 or not _valid_head(p.get("help"), 26):
		return false
	var groups: Variant = p.get("lexicon")
	if not groups is Array or groups.size() != 11 or not p.get("axes") is Dictionary:
		return false
	for group in groups:
		if not group is Array or group.is_empty() or group.size() > 32:
			return false
		for word in group:
			if not Rules.plain(word, 48):
				return false
	for axis in AXES:
		if not _valid_head(p.axes.get(axis), 15):
			return false
	_profile = p
	return true


func _score(head: Dictionary, features: PackedFloat64Array) -> float:
	var dot := 0.0
	for i in features.size():
		dot += features[i] * head.weights[i]
	return head.bias + head.scale * dot


func modulate(text: String) -> Dictionary:
	var neutral := {"intensity": 0.5, "urgency": 0.5, "spatialDelta": 0.0}
	if _profile.is_empty() or not Rules.plain(text, 160):
		return neutral
	var lower := text.to_lower()
	var english := " "
	for i in lower.length():
		var c := lower.unicode_at(i)
		if (c >= 97 and c <= 122) or (c >= 48 and c <= 57):
			english += lower[i]
		elif not english.ends_with(" "):
			english += " "
	english += " "
	var x := PackedFloat64Array()
	for group in _profile.lexicon:
		var found := false
		for word: String in group:
			var c := word.unicode_at(0)
			found = (" " + word + " " in english) if c >= 97 and c <= 122 else (word in text)
			if found:
				break
		x.append(1.0 if found else 0.0)
	for i in [0, 1]:
		for j in [2, 3]:
			x.append(x[i] * x[j])
	for axis in AXES:
		var low := -1.0 if axis == "spatialDelta" else 0.0
		neutral[axis] = clampf(_score(_profile.axes[axis], x), low, 1.0)
	return neutral


func reset() -> void:
	_active = false
	_clock = -1
	_through = -1
	_last_offer = -1


func cancel() -> void:
	_active = false
	_through = _clock


func _observe(now_ms: int) -> bool:
	if now_ms < 0 or now_ms < _clock or now_ms > MAX_CLOCK:
		cancel()
		return false
	_clock = now_ms
	if silent:
		cancel()
	elif _active and now_ms - _last_offer >= PROMPT_MS:
		_active = false
	return true


func pending(now_ms: int) -> bool:
	return _observe(now_ms) and _active


## Feed an ordered rolling window for one visible subject. Retain only the clock and cooldown.
## A true result is an invitation to show UI. The game owns the answer and all effects.
func suggest(events: Array, now_ms: int, cooldown_ms := 10000) -> bool:
	if not _observe(now_ms) or silent or _profile.is_empty():
		return false
	if cooldown_ms < 0 or events.size() > 32:
		cancel()
		return false
	var first := -1
	var last := -1
	var subject := ""
	var previous := -1
	var count := 0
	var x := PackedFloat64Array()
	x.resize(26)
	for event in events:
		if not event is Dictionary or not event.get("ms") is int or event.ms < 0 or event.ms < last or event.ms > now_ms:
			cancel()
			return false
		last = event.ms
		if _active and last >= _last_offer and (event.get("cue") in ["leave", "cancel", "resolved"]
				or event.get("visible") != true):
			cancel()
			return false
		if last < now_ms - WINDOW_MS or last <= _through:
			continue
		var cue := CUES.find(event.get("cue"))
		if cue < 0 or event.get("visible") != true or not Rules.valid_id(event.get("subject"), 64):
			cancel()
			return false
		if first < 0:
			first = last
			subject = event.subject
		elif subject != event.subject:
			cancel()
			return false
		if previous >= 0:
			x[4 + previous * 4 + cue] = 1
		x[cue] = 1
		previous = cue
		count += 1
	if _active or (_last_offer >= 0 and now_ms - _last_offer < cooldown_ms):
		_through = now_ms
		return false
	if count < 2:
		return false
	x[20 + previous] = 1
	x[24] = (last - first) / float(WINDOW_MS)
	x[25] = 1 if last - first < 150 else 0
	if _score(_profile.help, x) < 0.5:
		return false
	_through = now_ms
	_last_offer = now_ms
	_active = true
	return true
