extends RefCounted
## One session per speaker. No action, scene reference, or raw transcript in the log.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Match := preload("res://addons/gamecue_ai/affordances.gd")

var _catalog := {}
var _locale := 0
var _facts := {}
var _exact := {}
var _choices := {}
var _events := []
var _serial := 0
var _open := {}
var _start := 0


static func _key(text: String, question := false) -> String:
	var key := text.strip_edges().to_lower().replace("’", "'")
	var trim := "。.!！?？" if question else "。.!！"
	while not key.is_empty() and trim.contains(key[-1]):
		key = key.left(-1).strip_edges()
	return key


static func _index(groups: Array, question: bool, index: Dictionary) -> bool:
	var ids := {}
	for group in groups:
		if not group is Dictionary or not Rules.valid_id(group.get("id"), 64) or ids.has(group.id):
			return false
		ids[group.id] = true
		if not Match._terms(group.get("phrases")) or group.phrases.is_empty():
			return false
		for phrase in group.phrases:
			var key := _key(phrase, question)
			if key.is_empty() or index.has(key):
				return false
			index[key] = group.id
	return true


func configure(pack: Dictionary, locale := 0) -> bool:
	invalidate()
	_catalog = {}
	_exact.clear()
	_choices.clear()
	_facts.clear()
	_events.clear()
	if pack.get("version") != 1 or not pack.get("facts") is Array or pack.facts.size() > 32:
		return false
	if not pack.get("choices") is Array or pack.choices.size() > 32 or not Match._terms(pack.get("stops")) or not Match._terms(pack.get("uncertain")):
		return false
	if not pack.get("fallback") is Array or locale < 0 or locale >= pack.fallback.size() or not Rules.plain(pack.fallback[locale], 256):
		return false
	var copy := pack.duplicate(true)
	if not _index(copy.facts, true, _exact) or not _index(copy.choices, false, _choices):
		return false
	for f in copy.facts:
		if not Match._terms(f.get("anchors")) or not Match._terms(f.get("exclude")):
			return false
		for field in ["answers", "labels"]:
			if not f.get(field) is Array or locale >= f[field].size() or not Rules.plain(f[field][locale], 128 if field == "labels" else 256):
				return false
		_facts[f.id] = f
	_locale = locale
	_catalog = copy
	return true


func invalidate() -> void:
	_serial += 1
	if not _open.is_empty():
		_finish("superseded", "")


func events() -> Array:
	return _events.duplicate(true)


func _finish(source: String, id: String, custom := "") -> Dictionary:
	var event: Dictionary = _events.back()
	event.source = source
	event.fact = id
	event.elapsedUs = Time.get_ticks_usec() - _start
	_open = {}
	var reply := event.duplicate()
	reply.text = custom if custom != "" else (_catalog.fallback[_locale] if id == "" else _facts[id].answers[_locale])
	return reply


func is_stop(input: String) -> bool:
	if _catalog.is_empty():
		return false
	var text := _key(input, true)
	for stop in _catalog.stops:
		var key := _key(stop)
		if text == key or (text.begins_with(key) and " ，,。.!！、".contains(text[key.length()])):
			return true
	return false


func _topics(text: String) -> Array:
	var ids := []
	for f in _facts.values():
		if Match._any(text, f.anchors):
			ids.append(f.id)
	return ids


func recognizes(input: String) -> bool:
	if _catalog.is_empty() or not Rules.plain(input, 256):
		return false
	var key := _key(input, true)
	return _exact.has(key) or not _topics(key).is_empty()


## Only whole authored replies may pick a choice. Provider modes are offline, rank, or
## text (explicit opt-in). A pending turn already contains a safe fallback to display.
func turn(input: String, context: String, waiting := true, mode := "offline", budget_ms := 120) -> Dictionary:
	invalidate()
	_start = Time.get_ticks_usec()
	if _catalog.is_empty() or not Rules.plain(input, 256) or not Rules.valid_id(context, 64):
		return {"route":"clarify"}
	if is_stop(input):
		return {"route":"cancel"}
	var key := _key(input)
	if waiting and _choices.has(key):
		return {"route":"choice", "choice":_choices[key]}
	var plain := _key(input, true)
	if plain.is_empty() or _choices.has(plain) or plain in _catalog.uncertain:
		return {"route":"clarify"}
	var ticket := "%d.%d" % [get_instance_id(),_serial]
	var event := {"route":"unrelated","context":context,"turn":ticket,"source":"pending","fact":""}
	_events.append(event)
	if _events.size() > 32:
		_events.pop_front()
	if _exact.has(plain):
		return _finish("authored", _exact[plain])
	var topics := _topics(plain)
	if topics.size() > 1 or (topics.size() == 1 and Match._any(plain, _facts[topics.front()].exclude)):
		return _finish("ambiguous","")
	if budget_ms <= 0 or not (mode == "text" or (mode == "rank" and topics.size() == 1)):
		return _finish("unknown","")
	var entries := []
	for f in _facts.values():
		entries.append({"id":f.id, "label":f.labels[_locale]})
	_open = {"turn":ticket,"deadline":_start + mini(budget_ms, 3000)*1000, "mode":mode, "topics":topics}
	var response := event.duplicate()
	response.text = _catalog.fallback[_locale]
	response.request = {"id":"aside", "input":input, "entries":entries, "limit":1}
	return response


func expire() -> Dictionary:
	if _open.is_empty() or Time.get_ticks_usec() < _open.deadline:
		return {}
	return _finish("timeout","")


## Finish on the game thread. A repeated, superseded or foreign result cannot reach the host.
func complete(ticket: String, value: Variant) -> Dictionary:
	if _open.is_empty() or _open.turn != ticket:
		return {}
	var late := expire()
	if not late.is_empty():
		return late
	if _open.mode == "text" and Rules.plain(value, 256):
		return _finish("provider", "", value)
	if _open.mode == "rank" and value is String and value in _open.topics:
		return _finish("model",value)
	return _finish("rejected","")
