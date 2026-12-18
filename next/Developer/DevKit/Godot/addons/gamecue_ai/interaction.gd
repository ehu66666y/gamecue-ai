extends RefCounted
## Host-owned interaction ledger. Invoke on the game thread with monotonic simulation ticks.
## The sole mutation hook is a synchronous, non-yielding host callback after a second check.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const KEEP := 128
# Two independent worlds can legitimately load the same save epoch. A
# delayed button release from the first must never authorize the second.
var _session := Crypto.new().generate_random_bytes(12).hex_encode()
var _epoch := 0
var _seq := 0
var _now := 0
var _rev := {}
var _open := {}
var _claimed := {}
var _closed := {}
var _inside := false


func reset(epoch: int) -> bool:
	if _inside or epoch <= _epoch:
		return false
	_epoch = epoch
	_seq = 0
	_now = 0
	_rev.clear()
	_open.clear()
	_claimed.clear()
	_closed.clear()
	return true


static var _invalid_text := RegEx.create_from_string("[\\x{0}-\\x{1f}\\x{7f}-\\x{9f}\\x{2028}-\\x{202e}\\x{2066}-\\x{2069}<>]|```")


static func _plain(input: Variant, limit: int) -> bool:
	if not input is String:
		return false
	var value: String = input
	if value.strip_edges().is_empty() or value.length() > limit:
		return false
	if value.is_valid_ascii_identifier():
		return true
	var first: int = value.unicode_at(0)
	if (first == 32 or (first >= 0xa0 and first <= 0x3000)) and Rules._only_spaces.search(value) != null:
		return false
	if value.length() * 2 > limit and Rules.units(value) > limit:
		return false
	return _invalid_text.search(value) == null


static func _ids(values: Variant) -> bool:
	if not values is Array or values.size() > 32:
		return false
	for value in values:
		if not Rules.valid_id(value, 64):
			return false
	return true


static func _valid(source: Variant) -> bool:
	if not source is Dictionary:
		return false
	var item: Dictionary = source
	if not Rules.valid_id(item.get("id"), 64) or not _plain(item.get("label"), 128):
		return false
	if item.has("search") and not _plain(item.search, 128):
		return false
	if not item.get("generation") is int or item.generation < 1 or not _ids(item.get("verbs")) or item.verbs.is_empty():
		return false
	if not _ids(item.get("tags")) or not item.get("names") is Array or item.names.size() > 16:
		return false
	for term in item.names:
		if not _plain(term, 64):
			return false
	for field in ["distance", "alignment"]:
		var x: Variant = item.get(field)
		if not (x is float or x is int) or not is_finite(x):
			return false
	return item.distance >= 0 and absf(item.alignment) <= 1


## Only include objects the actor may know. Low-quality sounds carry no object identifiers.
func observe(actor: String, tick: int, visible: Array, sounds: Array = [], ttl := 300) -> Dictionary:
	if _inside or _epoch == 0 or tick < _now or ttl < 1 or ttl > 36000 or not Rules.valid_id(actor, 64):
		return {}
	advance(tick)
	if _open.has(actor):
		return {}
	if visible.size() > 128 or sounds.size() > 32:
		return {}
	var items := {}
	for item in visible:
		if not _valid(item) or items.has(item.id):
			return {}
		items[item.id] = {"id": item.id, "generation": item.generation, "label": item.label, "search": item.get("search", item.label),
			"tags": item.tags.duplicate(), "names": item.names.duplicate(), "verbs": item.verbs.duplicate(),
			"distance": item.distance, "alignment": item.alignment}
	var cues := []
	for cue in sounds:
		if not cue is Dictionary or cue.get("direction") not in ["left", "right", "unknown"] or cue.get("level") not in ["faint", "clear"]:
			return {}
		cues.append({"direction": cue.direction, "level": cue.level})
	_seq += 1
	_rev[actor] = _rev.get(actor, 0) + 1
	var frame := {"epoch": _epoch, "actor": actor, "revision": _rev[actor], "tick": tick,
		"token": "%s.%d.%d" % [_session, _epoch, _seq], "expires": tick + ttl, "objects": items, "sounds": cues}
	_open[actor] = {"frame": frame, "state": "observed"}
	return frame.duplicate(true)


func _get_row(actor: String, token: String) -> Dictionary:
	var row: Dictionary = _open.get(actor, {})
	return row if not row.is_empty() and row.frame.token == token else {}


func _result(row: Dictionary) -> Dictionary:
	var frame: Dictionary = row.frame
	var result := {"actor": frame.actor, "epoch": _epoch, "revision": frame.revision, "tick": _now,
		"token": frame.token, "state": row.state, "reason": row.get("reason", ""), "verb": row.get("verb", "")}
	if row.has("target"):
		result.target = row.target
		result.generation = frame.objects[row.target].generation
	return result


func _end(row: Dictionary, state: String, reason: String) -> Dictionary:
	row.state = state
	row.reason = reason
	var result := _result(row)
	if row.has("target") and _claimed.get(row.target) == result.token:
		_claimed.erase(row.target)
	_open.erase(result.actor)
	_closed[result.token] = result
	if _closed.size() > KEEP:
		_closed.erase(_closed.keys()[0])
	return result.duplicate(true)


func advance(tick: int) -> Array:
	var expired := []
	if _inside or tick < _now:
		return expired
	_now = tick
	for row in _open.values():
		if tick >= row.frame.expires:
			expired.append(_end(row, "cancelled", "expired"))
	return expired


func receipt(actor: String, token: String) -> Dictionary:
	var result: Dictionary = _closed.get(token, {})
	return result.duplicate(true) if result.get("actor") == actor else {}


func cancel(actor: String, token: String, tick: int) -> Dictionary:
	if _inside or tick < _now:
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	return receipt(actor, token) if row.is_empty() else _end(row, "cancelled", "cancelled")


## Accept a shortlist produced by rules or by a developer's own model. No host effects.
func propose(actor: String, token: String, tick: int, verb: String, ids: Array, clarify := false) -> Dictionary:
	if _inside or tick < _now:
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	if row.get("state") != "observed" or not Rules.valid_id(verb, 64) or not _ids(ids) or ids.is_empty():
		return {}
	var valid := []
	for id in ids:
		if id in valid or not row.frame.objects.has(id) or verb not in row.frame.objects[id].verbs:
			return {}
		valid.append(id)
	row.verb = verb
	if valid.size() > 1 or clarify:
		row.state = "clarify"
		row.options = valid
		var result := _result(row)
		result.options = valid.duplicate()
		return result
	row.state = "preview"
	row.target = valid[0]
	return _result(row)


func choose(actor: String, token: String, tick: int, id: String) -> Dictionary:
	if _inside or tick < _now:
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	if row.get("state") != "clarify" or id not in row.options:
		return {}
	row.state = "preview"
	row.target = id
	return _result(row)


## Guard(command) returns "" if still permitted, a public reason ID if blocked, null if unknown.
func _check(row: Dictionary, guard: Callable) -> String:
	if not guard.is_valid():
		return "unavailable"
	_inside = true
	var reason: Variant = guard.call(_result(row))
	_inside = false
	if reason is String and reason.is_empty():
		return ""
	return reason if Rules.valid_id(reason, 64) else "unavailable"


func confirm(actor: String, token: String, tick: int, guard: Callable) -> Dictionary:
	if _inside or tick < _now:
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	if row.get("state") != "preview":
		return receipt(actor, token)
	var reason := _check(row, guard)
	if not reason.is_empty():
		return _end(row, "blocked", reason)
	if _claimed.has(row.target):
		return _end(row, "blocked", "busy")
	_claimed[row.target] = token
	row.state = "running"
	return _result(row)


func fail(actor: String, token: String, tick: int, reason: String) -> Dictionary:
	if _inside or tick < _now or not Rules.valid_id(reason, 64):
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	if row.get("state") != "running":
		return receipt(actor, token)
	return _end(row, "failed", reason)


## The host applies the effect and verifies its postcondition in a single, non-reentrant turn.
func settle(actor: String, token: String, tick: int, guard: Callable, effect: Callable) -> Dictionary:
	if _inside or tick < _now:
		return {}
	advance(tick)
	var row := _get_row(actor, token)
	if row.get("state") != "running":
		return receipt(actor, token)
	var reason := _check(row, guard)
	if not reason.is_empty():
		return _end(row, "failed", reason)
	if not effect.is_valid():
		return _end(row, "failed", "unavailable")
	_inside = true
	var verified: Variant = effect.call(_result(row))
	_inside = false
	if verified is bool and verified:
		return _end(row, "succeeded", "verified")
	return _end(row, "failed", "unverified")
