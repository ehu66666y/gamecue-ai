extends RefCounted
## One instance per actor and save. The host stamps each fresh observation batch.
## An anonymous signal may direct attention but cannot create a target or a receipt.
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const CLEAR := 70
const LOCALIZED := 35
const MAX_ITEMS := 128
const MAX_CUES := 32
const DIRECTIONS := ["unknown", "left", "right", "front"]
const KINDS := ["sight", "sound", "proximity", "glimpse"]

## Optional per-world cache of static public rows. Preparing a row grants no
## permission. Always supply fresh evidence and an explicit live list.
class Catalog:
	# Keep the identity map inside the functions that enforce registration.
	# Do not expose a mutable dictionary, including via Object.get().
	var _owns: Callable:
		set(value):
			if _owns.is_null():
				_owns = value
	var _prepare: Callable
	var _forget: Callable
	var _clear: Callable

	func _init(capacity := 1024) -> void:
		if not _owns.is_null():
			return
		var rows := {}
		_owns = func(item: Dictionary) -> bool:
			var key: Variant = item.get("id")
			return key is String and key.length() <= 64 and is_same(rows.get(key), item)
		_prepare = func(source: Dictionary) -> Dictionary:
			var row := _freeze(source)
			if row.is_empty() or (rows.size() >= capacity and not rows.has(row.id)):
				return {}
			rows[row.id] = row
			return row
		_forget = func(snapshot: Dictionary) -> bool:
			var key: Variant = snapshot.get("id")
			return key is String and key.length() <= 64 and is_same(rows.get(key), snapshot) and rows.erase(key)
		_clear = func() -> void: rows.clear()

	## Rebuild after a generation, position or descriptor change.
	func prepare(source: Dictionary) -> Dictionary:
		return _prepare.call(source)

	func forget(snapshot: Dictionary) -> bool:
		return _forget.call(snapshot)

	func clear() -> void:
		_clear.call()

	static func _freeze(item: Variant) -> Dictionary:
		if not item is Dictionary or not item.get("label") is String or item.label.length() > 128:
			return {}
		if item.has("search") and (not item.search is String or item.search.length() > 128):
			return {}
		# Bound strings before the ledger measures their UTF-16 length.
		if not item.get("names") is Array or item.names.size() > 16:
			return {}
		for term in item.names:
			if not term is String or term.length() > 64:
				return {}
		if not Ledger._valid(item):
			return {}
		var result := {"id": item.id, "generation": item.generation, "label": item.label,
			"search": item.get("search", item.label), "distance": item.distance, "alignment": item.alignment}
		# Optional axes must come from the same authorized observation. Dropping
		# either one would hide changes between preview and confirmation.
		for field in ["player_distance", "horizontal"]:
			if item.has(field):
				var value: Variant = item[field]
				if not (value is int or value is float) or not is_finite(value) or (field == "player_distance" and value < 0):
					return {}
				result[field] = value
		for field in ["tags", "names", "verbs"]:
			result[field] = item[field].duplicate()
			result[field].make_read_only()
		result.make_read_only()
		return result


var _actor := ""
var _epoch := 0
var _revision := -1
var _tick := -1
var _sequence := -1
var _memory_ticks := 12
var _capacity := 8
var _memory := []
var _current := {}


func _init(actor: String, epoch: int, memory_ticks := 12, capacity := 8) -> void:
	if not Rules.valid_id(actor, 64) or epoch <= 0 or memory_ticks < 1 or memory_ticks > 3600 or capacity < 0 or capacity > 32:
		return
	_actor = actor
	_epoch = epoch
	_memory_ticks = memory_ticks
	_capacity = capacity


func reset(new_epoch: int) -> bool:
	if _actor.is_empty() or new_epoch <= _epoch:
		return false
	_epoch = new_epoch
	_revision = -1
	_tick = -1
	_sequence = -1
	_current = {}
	_memory.clear()
	return true


func is_current(frame: Dictionary, actor: String, epoch: int, revision: int, tick: int, sequence: int) -> bool:
	return not _current.is_empty() and is_same(frame, _current) and _actor == actor and _epoch == epoch \
		and _revision == revision and _tick == tick and _sequence == sequence


static func _cue(kind: String, direction: String, strength: int) -> Dictionary:
	if direction not in DIRECTIONS or strength < 1 or strength > 100:
		return {}
	return {"kind": kind, "direction": direction if strength >= LOCALIZED else "unknown", "strength": strength}


static func sound(direction := "unknown", strength := 50) -> Dictionary:
	return _cue("sound", direction, strength)


static func proximity(direction := "unknown", strength := 50) -> Dictionary:
	return _cue("proximity", direction, strength)


static func glimpse(direction := "unknown", strength := 50) -> Dictionary:
	return _cue("glimpse", direction, strength)


## Only exact snapshots registered by this owner can skip projection. An ID,
## read-only flag, foreign snapshot or retired row always goes through validation.
static func _project(item: Variant, catalog: Catalog = null) -> Dictionary:
	if catalog != null and item is Dictionary and is_same(catalog.get_script(), Catalog) and catalog._owns.call(item):
		return item
	return Catalog._freeze(item)


static func sight(item: Dictionary, strength := 100, direction := "unknown", catalog: Catalog = null) -> Dictionary:
	if strength < CLEAR:
		return glimpse(direction, strength)
	var pulse := _cue("sight", direction, strength)
	if pulse.is_empty():
		return {}
	var projected := _project(item, catalog)
	if projected.is_empty():
		return {}
	pulse.item = projected
	return pulse


static func _reject(reason: String) -> Dictionary:
	return {"valid": false, "next": "abstain", "reason": reason, "items": [], "cues": [],
		"age": 0, "memory_count": 0, "confidence": 0, "direction": "unknown"}


## For questions about a signal, never nominate an unrelated visible object as its source.
static func for_signal(frame: Dictionary) -> Dictionary:
	if frame.get("valid") != true or not frame.get("cues") is Array or frame.cues.size() > MAX_CUES:
		return _reject("invalid_frame")
	var answer := _reject("no_evidence")
	answer.valid = true
	for raw in frame.cues:
		if not raw is Dictionary or not raw.get("kind") is String or raw.kind not in ["sound", "proximity", "glimpse"] \
				or not raw.get("direction") is String or not raw.get("strength") is int:
			return _reject("invalid_event")
		var pulse := _cue(raw.kind, raw.direction, raw.strength)
		if pulse.is_empty():
			return _reject("invalid_event")
		pulse.make_read_only()
		answer.cues.append(pulse)
	if not answer.cues.is_empty():
		_advise(answer)
	answer.items.make_read_only()
	answer.cues.make_read_only()
	answer.make_read_only()
	return answer


## The independent allowed list contains only currently observable, permitted, unblocked live items.
## A same-tick rescan needs a new sequence. A revision change clears previous room knowledge.
func sample(actor: String, epoch: int, revision: int, tick: int, sequence: int, evidence: Array,
		allowed: Array, catalog: Catalog = null) -> Dictionary:
	if _actor.is_empty() or actor != _actor or epoch != _epoch:
		return _reject("scope")
	if revision < 0 or tick < 0 or revision < _revision or tick < _tick or sequence <= _sequence:
		return _reject("stale")
	_current = {}
	if revision != _revision:
		_memory.clear()
	_revision = revision
	_tick = tick
	_sequence = sequence
	for i in range(_memory.size() - 1, -1, -1):
		if tick - _memory[i].tick >= _memory_ticks:
			_memory.remove_at(i)
	if allowed.size() > MAX_ITEMS or evidence.size() > MAX_ITEMS + MAX_CUES:
		return _reject("invalid_batch")
	var live := {}
	for raw in allowed:
		var item := _project(raw, catalog)
		if item.is_empty() or live.has(item.id):
			return _reject("invalid_live")
		live[item.id] = item
	var cues := []
	var seen := {}
	var conflict := false
	var sight_count := 0
	for raw in evidence:
		if not raw is Dictionary or not raw.get("kind") is String or raw.kind not in KINDS \
				or not raw.get("direction") is String or not raw.get("strength") is int:
			return _reject("invalid_event")
		var pulse := _cue(raw.kind, raw.direction, raw.strength)
		if pulse.is_empty():
			return _reject("invalid_event")
		if pulse.kind == "sight" and pulse.strength < CLEAR:
			pulse.kind = "glimpse"
		if pulse.kind != "sight":
			if cues.size() >= MAX_CUES:
				return _reject("invalid_batch")
			pulse.make_read_only()
			cues.append(pulse)
			continue
		sight_count += 1
		if sight_count > MAX_ITEMS:
			return _reject("invalid_batch")
		var observed: Variant = raw.get("item")
		var item := {}
		# The full public row already passed validation on the live side. Reuse it on exact agreement.
		if observed is Dictionary and observed.get("id") is String and observed.get("generation") is int \
				and live.has(observed.id) and observed == live[observed.id]:
			item = live[observed.id]
		else:
			item = _project(observed, catalog)
		if item.is_empty():
			return _reject("invalid_event")
		if not live.has(item.id):
			continue
		pulse.item = item
		if seen.has(item.id):
			var prior: Dictionary = seen[item.id]
			if prior.item != item or prior.direction != pulse.direction:
				conflict = true
			if prior.strength >= pulse.strength:
				continue
		seen[item.id] = pulse
	var frame := {"valid": true, "actor": actor, "epoch": epoch, "revision": revision, "tick": tick,
		"sequence": sequence, "next": "abstain", "reason": "no_evidence", "direction": "unknown",
		"confidence": 0, "age": 0, "memory_count": _memory.size(), "items": [], "cues": cues}
	if conflict:
		frame.next = "ask"
		frame.reason = "conflicting_sight"
	else:
		_resolve(frame, seen, live)
	frame.items.make_read_only()
	frame.cues.make_read_only()
	frame.make_read_only()
	_current = frame
	return frame


func _resolve(frame: Dictionary, seen: Dictionary, live: Dictionary) -> void:
	# Dictionaries retain insertion order. Repeated sightings never add another option.
	for id in seen:
		var pulse: Dictionary = seen[id]
		if live[id] != pulse.item:
			continue
		frame.items.append(live[id])
		if frame.items.size() == 1:
			frame.direction = pulse.direction
			frame.confidence = pulse.strength
	# Each accepted ID appears once, in observation order. If the new
	# sightings fill the bounded history, only its suffix can survive.
	if _capacity > 0 and frame.items.size() >= _capacity:
		_memory.clear()
		for i in range(frame.items.size() - _capacity, frame.items.size()):
			var pulse: Dictionary = seen[frame.items[i].id]
			_memory.append({"id": pulse.item.id, "direction": pulse.direction, "strength": pulse.strength, "tick": _tick})
	elif _capacity > 0:
		for item in frame.items:
			_remember(seen[item.id])
	frame.memory_count = _memory.size()
	if frame.items.size() == 1:
		frame.next = "preview"
		frame.reason = "fresh_sight"
	elif frame.items.size() > 1:
		frame.next = "ask"
		frame.reason = "multiple_visible"
		frame.direction = "unknown"
		frame.confidence = 0
	elif not frame.cues.is_empty():
		_advise(frame)
	else:
		_recall(frame)


func _remember(pulse: Dictionary) -> void:
	if _capacity == 0:
		return
	for i in _memory.size():
		if _memory[i].id == pulse.item.id:
			_memory.remove_at(i)
			break
	if _memory.size() >= _capacity:
		_memory.pop_front()
	# IDs only deduplicate prior clear sightings. No remembered ID enters an output.
	_memory.append({"id": pulse.item.id, "direction": pulse.direction, "strength": pulse.strength, "tick": _tick})


func _recall(frame: Dictionary) -> void:
	for i in range(_memory.size() - 1, -1, -1):
		var trace: Dictionary = _memory[i]
		var age: int = _tick - trace.tick
		var confidence := ceili(float(trace.strength * (_memory_ticks - age)) / _memory_ticks)
		if confidence <= frame.confidence:
			continue
		frame.next = "reobserve"
		frame.reason = "last_seen"
		frame.direction = trace.direction
		frame.confidence = confidence
		frame.age = age


static func _advise(frame: Dictionary) -> void:
	var best: Dictionary = frame.cues[0]
	for cue in frame.cues:
		if cue.strength > best.strength:
			best = cue
	var direction := "unknown"
	for cue in frame.cues:
		if cue.direction == "unknown" or best.strength - cue.strength > 12:
			continue
		if direction != "unknown" and direction != cue.direction:
			frame.next = "ask"
			frame.reason = "conflicting_cues"
			return
		direction = cue.direction
	frame.next = "listen" if best.kind == "sound" else "reobserve"
	frame.reason = best.kind
	frame.direction = best.direction
	frame.confidence = best.strength
