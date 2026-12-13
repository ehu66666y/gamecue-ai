extends RefCounted
## Cosmetic intent mixer. One instance per actor, sampled on the game thread.
## The game owns the catalog, clock, active revision and all rig mappings.

const Rules := preload("res://addons/gamecue_ai/rules.gd")
const CHANNELS := ["gaze", "nod", "blink", "shift", "breath"]
const MAX_INT := 2147483647
const MAX_STAMP := 9007199254740991
var _actor := ""
var _revision := -1
var _sequence := 0
var _now := -1
var _catalog := {}
var _supported := []
var _active := {}


static func _integer(n: Variant, low: int, high: int) -> bool:
	return (n is float or n is int) and n >= low and n <= high and int(n) == n


func configure(actor_id: String, revision: int, intents: Array, supported: Array = CHANNELS) -> bool:
	if _revision >= 0 or not Rules.valid_id(actor_id, 64) or not _integer(revision, 0, MAX_INT):
		return false
	if intents.is_empty() or intents.size() > 64 or supported.size() > CHANNELS.size():
		return false
	for channel in supported:
		if channel not in CHANNELS or supported.count(channel) != 1:
			return false
	var catalog := {}
	for spec in intents:
		if not spec is Dictionary or not Rules.valid_id(spec.get("id"), 64) or catalog.has(spec.id):
			return false
		var amount: Variant = spec.get("amount")
		if spec.get("channel") not in CHANNELS or not (amount is int or amount is float):
			return false
		if not is_finite(amount) or absf(amount) > 1.0 or (spec.channel == "blink" and amount < 0):
			return false
		if not _integer(spec.get("attackMs"), 1, 2000) or not _integer(spec.get("holdMs"), 0, 4000):
			return false
		if not _integer(spec.get("releaseMs"), 1, 2000) or not _integer(spec.get("validForMs"), 1, 2000):
			return false
		if not _integer(spec.get("priority"), 0, 10):
			return false
		catalog[spec.id] = spec.duplicate(true)
	_catalog = catalog
	_supported = supported.duplicate()
	_actor = actor_id
	_revision = revision
	return true


func reset(next_revision: int) -> bool:
	if _revision < 0 or not _integer(next_revision, _revision + 1, MAX_INT):
		return false
	_active.clear()
	_revision = next_revision
	_sequence = 0
	return true


func _value(channel: String, now_ms: int) -> float:
	if not _active.has(channel):
		return 0.0
	var lane: Dictionary = _active[channel]
	var spec: Dictionary = lane.spec
	var elapsed := now_ms - int(lane.start)
	if elapsed < spec.attackMs:
		return lerpf(lane.initial, spec.amount, smoothstep(0, spec.attackMs, elapsed))
	elapsed -= int(spec.attackMs) + int(spec.holdMs)
	if elapsed <= 0:
		return spec.amount
	if elapsed < spec.releaseMs:
		return lerpf(spec.amount, 0.0, smoothstep(0, spec.releaseMs, elapsed))
	_active.erase(channel)
	return 0.0


func try_offer(cue: Dictionary, now_ms: int) -> bool:
	if now_ms < 0 or now_ms < _now:
		return false
	_now = now_ms
	if _revision < 0 or cue.get("actorId") != _actor or not _integer(cue.get("revision"), _revision, _revision):
		return false
	if not _integer(cue.get("sequence"), _sequence + 1, MAX_INT) or not _integer(cue.get("issuedMs"), 0, MAX_STAMP):
		return false
	if not Rules.valid_id(cue.get("intentId"), 64) or not _catalog.has(cue.intentId):
		return false
	var spec: Dictionary = _catalog[cue.intentId]
	var channel: String = spec.channel
	var age := now_ms - int(cue.issuedMs)
	if age < 0 or age >= spec.validForMs or channel not in _supported:
		return false
	var initial := _value(channel, now_ms)
	if _active.has(channel) and _active[channel].spec.priority > spec.priority:
		return false
	_active[channel] = {"start": now_ms, "initial": initial, "spec": spec}
	_sequence = int(cue.sequence)
	return true


## Reuse the same output dictionary each frame. Invalid samples are always neutral.
func sample_into(now_ms: int, output: Dictionary) -> bool:
	var valid := now_ms >= 0 and now_ms >= _now and _revision >= 0
	if valid:
		_now = now_ms
	for channel in CHANNELS:
		output[channel] = _value(channel, now_ms) if valid else 0.0
	return valid


func sample(now_ms: int) -> Dictionary:
	var frame := {}
	sample_into(now_ms, frame)
	return frame
