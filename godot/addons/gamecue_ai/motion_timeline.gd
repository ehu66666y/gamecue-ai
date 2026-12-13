extends RefCounted
## Opt-in timing only. Connect due to a clip player, animation tree, mixer or your own event sink.
## All times use one monotonic host clock. A timeline does not persist anything or move an actor.
signal due(cue: Dictionary)

const Rules := preload("res://addons/gamecue_ai/rules.gd")
const LIMIT := 32
const MAX_STAMP := 9007199254740991
const MAX_INT := 2147483647
var _actor := ""
var _revision := -1
var _sequence := 0
var _now := -1
var _rules: Array = []
var _pending: Array = []
var _cooldowns := {}
var _ticking := false


static func _number(value: Variant, top: int) -> bool:
	return (value is int or value is float) and value >= 0 and value <= top and int(value) == value


static func _tags(values: Variant) -> bool:
	if values == null:
		return true
	if not values is Array or values.size() > 16:
		return false
	for tag in values:
		if not Rules.valid_id(tag, 64) or values.count(tag) != 1:
			return false
	return true


func configure(actor_id: String, revision: int, rules: Array) -> bool:
	if _revision >= 0 or not Rules.valid_id(actor_id, 64) or not _number(revision, MAX_INT):
		return false
	if rules.is_empty() or rules.size() > 64:
		return false
	var frozen := rules.duplicate(true)
	for rule in frozen:
		if not rule is Dictionary or not Rules.valid_id(rule.get("eventId"), 64):
			return false
		for field in ["require", "exclude"]:
			if not _tags(rule.get(field)):
				return false
			if rule.get(field) == null:
				rule[field] = []
		for tag in rule.require:
			if tag in rule.exclude:
				return false
		if rule.get("repeat") == null or rule.repeat == "":
			rule.repeat = "replace"
		if rule.repeat not in ["replace", "queue", "ignore", "replay"]:
			return false
		if not _number(rule.get("cooldownMs", 0), 60000):
			return false
		if not rule.get("beats") is Array or rule.beats.is_empty() or rule.beats.size() > 8:
			return false
		for beat in rule.beats:
			if not beat is Dictionary or not Rules.valid_id(beat.get("intentId"), 64):
				return false
			if not _number(beat.get("delayMs", 0), 4000):
				return false
	_actor = actor_id
	_revision = revision
	_rules = frozen
	return true


func reset(next_revision: int) -> bool:
	if _revision < 0 or next_revision <= _revision or next_revision > MAX_INT:
		return false
	_revision = next_revision
	_sequence = 0
	_cooldowns.clear()
	_pending.clear()
	return true


func _match(event_id: String, tags: Array) -> int:
	for index in _rules.size():
		var rule: Dictionary = _rules[index]
		if rule.eventId != event_id:
			continue
		var match_all := true
		for tag in rule.require:
			if tag not in tags:
				match_all = false
		for tag in rule.exclude:
			if tag in tags:
				match_all = false
		if match_all:
			return index
	return -1


func trigger(event_id: String, tags: Variant, revision: int, now_ms: int) -> bool:
	if now_ms < 0 or now_ms < _now:
		return false
	_now = now_ms
	if revision != _revision or _revision < 0 or not _tags(tags) or now_ms > MAX_STAMP:
		return false
	var index := _match(event_id, [] if tags == null else tags)
	if index < 0 or now_ms < _cooldowns.get(index, 0):
		return false
	var rule: Dictionary = _rules[index]
	var base := now_ms
	var kept := []
	for item in _pending:
		if item.event == event_id:
			if rule.repeat == "ignore":
				return false
			if rule.repeat == "replace":
				continue
			if rule.repeat == "queue":
				base = maxi(base, int(item.time) + 1)
		kept.append(item)
	if kept.size() + rule.beats.size() > LIMIT:
		return false
	for beat in rule.beats:
		var stamp := base + int(beat.get("delayMs", 0))
		if stamp > MAX_STAMP:
			return false
		var slot := kept.size()
		while slot > 0 and kept[slot - 1].time > stamp:
			slot -= 1
		kept.insert(slot, {"event": event_id, "time": stamp, "id": beat.intentId})
	_pending = kept
	_cooldowns[index] = now_ms + int(rule.get("cooldownMs", 0))
	return true


func tick(now_ms: int) -> int:
	if _ticking or now_ms < 0 or now_ms < _now:
		return 0
	_now = now_ms
	if _pending.is_empty():
		return 0
	_ticking = true
	var generation := _revision
	var sent := 0
	while sent < LIMIT and generation == _revision and not _pending.is_empty() and _pending[0].time <= now_ms:
		var item: Dictionary = _pending.pop_front()
		if _sequence >= MAX_INT:
			_pending.clear()
			break
		_sequence += 1
		sent += 1
		due.emit({"actorId": _actor, "revision": _revision, "sequence": _sequence,
			"intentId": item.id, "issuedMs": item.time})
	_ticking = false
	return sent
