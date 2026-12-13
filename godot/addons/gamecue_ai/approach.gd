extends RefCounted
## Opt-in travel on a host-verified path, measured along its arc. No actuator or navmesh access.
var state := "idle"
var _revision := -1
var _start_ms := 0
var _last_ms := 0
var _end := 0.0
var _limit := 0.0
var _cue_ms := 0
var _last_offer := -1


## Require a recent, ordered, observed need. No stream, transcript or global object list is kept.
func suggest(events: Array, now_ms: int, cooldown_ms := 10000) -> bool:
	if now_ms < 0 or cooldown_ms < 0 or events.size() < 2 or events.size() > 32:
		return false
	if _last_offer >= 0 and now_ms - _last_offer < cooldown_ms:
		return false
	var observed := ""
	var last := now_ms - 3000
	for event in events:
		if not event is Dictionary or not event.get("ms") is int or event.ms < last or event.ms > now_ms or event.get("visible") != true:
			return false
		last = event.ms
		if event.get("cue") == "need" and event.get("subject") is String:
			observed = event.subject
		elif event.get("cue") == "look_back" and observed != "" and event.get("subject") == observed:
			_last_offer = now_ms
			return true
	return false


func begin(revision: int, now_ms: int, length: float, first_boundary: float, margin: float, opted_in: bool, delay_ms := 450) -> bool:
	state = "cancelled"
	if not opted_in or revision < 0 or now_ms < 0 or delay_ms < 0:
		return false
	if not is_finite(length) or not is_finite(first_boundary) or not is_finite(margin) or margin <= 0 or first_boundary <= margin or length < first_boundary:
		return false
	_revision = revision
	_start_ms = now_ms
	_last_ms = now_ms
	_end = length
	_limit = first_boundary - margin
	_cue_ms = delay_ms
	state = "signal"
	return true


func cancel() -> void:
	state = "cancelled"


func resume(revision: int) -> bool:
	if revision != _revision:
		cancel()
		return false
	if state != "boundary":
		return false
	state = "confirmed"
	return true


## Distance must be measured again after collision handling. A moved boundary or
## target, manual takeover or uncertain path must invalidate the revision.
func step(revision: int, now_ms: int, distance: float, requested: float, clear: bool) -> float:
	if state not in ["signal","walking","boundary","confirmed"]:
		return 0
	var cap := _end if state == "confirmed" else _limit
	if not clear or revision != _revision or now_ms < _last_ms or not is_finite(distance) or not is_finite(requested) or distance < 0 or distance > cap or requested < 0:
		cancel()
		return 0
	_last_ms = now_ms
	if state == "signal":
		if now_ms - _start_ms < _cue_ms:
			return 0
		state = "walking"
	if distance >= cap:
		state = "arrived" if state == "confirmed" else "boundary"
		return 0
	return minf(requested,cap-distance)
