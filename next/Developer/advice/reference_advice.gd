extends RefCounted
## Optional display hint for one real ReferencePort question. Game thread only.
## Keep the exact question, request and completion. Never auto-select a hint.

const Port := preload("reference_port.gd")
const Reader := Port.Reader
const Client := preload("res://addons/gamecue_ai/review_client.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Wire := Plan.Wire
const EDGES := " \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u200b\u202f\u205f\u2060\u3000\ufeff"


class Review extends RefCounted:
	var question: Dictionary
	var request: Dictionary
	var deadline: int
	var sent := false
	var client: Client
	var completion := {}
	var index := -1


var _port: Port
var _enabled: bool
var _review: Review
var _used := {}
var _revision := 0
var _review_tick := -1
var _busy := false
var _interrupted := false


func _init(reader: Reader, observe: Callable, check: Callable, apply_and_verify: Callable,
		enable_advice := false) -> void:
	_port = Port.new(reader, observe, check, apply_and_verify)
	_enabled = enable_advice


func pending() -> Dictionary:
	return _port.pending()


func is_running() -> bool:
	return _port.is_running()


func awaiting_review() -> bool:
	return _review != null


func _retire() -> void:
	var job := _review
	_review = null
	# Cancellation may synchronously resume query() and its caller.
	if job != null and is_instance_valid(job.client):
		var was_busy := _busy
		_busy = true
		job.client.cancel_request(job.request.id)
		_busy = was_busy


func stop() -> void:
	_interrupted = true
	_port.stop()
	_used = {}
	_retire()


func _enter() -> bool:
	if _busy:
		stop()
		return false
	_busy = true
	_interrupted = false
	return true


func ask(text: String, tick: int, offered_verb := "") -> Dictionary:
	if not _enter():
		return Port._view("stale", "reentrant")
	_retire()
	_used = {}
	var view := Port._view("stale", "reentrant") if _interrupted else \
			_port.ask(text, tick if tick >= _review_tick else -1, offered_verb)
	_busy = false
	return view


func select(question: Dictionary, id: String, tick: int) -> Dictionary:
	if not is_same(question, pending()) or question.get("route") != "clarify":
		return Port._view("stale", "old_question")
	if not _enter():
		return Port._view("stale", "reentrant")
	_retire()
	_used = {}
	var view := Port._view("stale", "reentrant") if _interrupted else \
			_port.select(question, id, tick if tick >= _review_tick else -1)
	_busy = false
	return view


func confirm(displayed: Dictionary, tick: int) -> bool:
	if not _enter():
		return false
	var ok := _port.confirm(displayed, tick)
	_busy = false
	return ok


func settle(displayed: Dictionary, tick: int) -> bool:
	if not _enter():
		return false
	var ok := _port.settle(displayed, tick)
	_busy = false
	return ok


# Reuse the port's original defensive capture. Never replace it with a new
# snapshot at request time. An identical-looking question is a different turn.
func _current(question: Dictionary, tick: int) -> bool:
	var world := _port._world
	return is_same(question, pending()) and world != null and world == _port._reader._live._ledger \
			and world._epoch == _port._epoch and tick >= world._now and tick >= _port._now \
			and tick >= _review_tick and tick < _port._bound.expires


func _fresh(question: Dictionary, tick: int) -> bool:
	if _current(question, tick) and _port._observe.is_valid():
		_busy = true
		var sample := Port.Frame.capture(_port._observe.call(), tick)
		_busy = false
		if _current(question, tick) and Port.Frame.matches(_port._bound, sample):
			_review_tick = tick
			return true
	if is_same(question, pending()):
		stop()
	return false


static func _key(text: String) -> String:
	return text.strip_edges().lstrip(EDGES).rstrip(EDGES).to_lower()


func _choices(question: Dictionary, labels: Dictionary, public_text: String) -> Array:
	if labels.size() != question.options.size():
		return []
	for key in labels:
		if not key is String or key not in question.options:
			return []
	var reserved := {}
	reserved[_key(_port._bound.frame.actor)] = true
	for id: String in _port._bound.items:
		reserved[_key(id)] = true
	var message := _key(public_text)
	if message.is_empty() or reserved.has(message):
		return []
	var choices := []
	for id: String in question.options:
		var label: Variant = labels.get(id)
		if not label is String or label.length() > 120:
			return []
		var key := _key(label)
		if key.is_empty() or reserved.has(key):
			return []
		reserved[key] = true
		var rank := choices.size() + 1
		var row := {"id": "c%d" % rank, "label": label, "kind": "custom", "rank": rank}
		row.make_read_only()
		choices.append(row)
	choices.make_read_only()
	return choices


static func _eligible_question(question: Dictionary) -> bool:
	return question.get("route") == "clarify" and question.reason in ["which_reference", "which_object"] \
			and question.options.size() >= 2 and question.options.size() <= 8


## Supply explicitly redacted text and a public label for EACH exact option ID.
## Only the approved strings, synthetic choices and protocol fields leave here.
func begin_review(question: Dictionary, tick: int, public_text: String, lang: String,
		labels: Dictionary, deadline_ms := 1000) -> Dictionary:
	if not _enabled or _busy or awaiting_review() or public_text.length() > 1024 or not is_same(question, pending()) or \
			is_same(question, _used) or not _eligible_question(question):
		return {}
	var choices := _choices(question, labels, public_text)
	if choices.is_empty():
		return {}
	var serial := 1 if _revision == 2147483647 else _revision + 1
	var request := {"id": Crypto.new().generate_random_bytes(16).hex_encode(), "revision": serial,
			"text": public_text, "lang": lang, "deadlineMs": deadline_ms, "choices": choices}
	if not Wire.valid_request(request) or not _fresh(question, tick):
		return {}
	request.make_read_only()
	_revision = serial
	_used = question
	_review = Review.new()
	_review.question = question
	_review.request = request
	_review.deadline = Time.get_ticks_usec() + deadline_ms * 1000
	return request


## Poll while the question is visible, even after finish. True retires a review
## or an invalid question. Clear the menu only if pending() has changed.
func expire(tick: int) -> bool:
	if _busy or not _enabled:
		return false
	var question := pending() if _review == null else _review.question
	if not _eligible_question(question):
		return false
	if not _fresh(question, tick):
		return true
	if _review == null or Time.get_ticks_usec() < _review.deadline:
		return false
	_retire()
	return true


## Opt into a loopback client for this request only. Await the completion,
## then finish with the current simulation tick, even if the game was paused.
func query(request: Dictionary, client: Client, tick: int) -> Dictionary:
	return await _send(request, tick, client, null, 2)


## Local consensus by default. Only a valid split/uncertain plan may fall back
## to a supplied client. An invalid ballot never initiates transport.
func decide(request: Dictionary, votes: Array, tick: int, client: Client = null, quorum := 2) -> Dictionary:
	return await _send(request, tick, client, votes, quorum)


func _send(request: Dictionary, tick: int, client: Client, votes: Variant, quorum: int) -> Dictionary:
	var job := _review
	if _busy or job == null or job.sent or not is_same(request, job.request):
		return {}
	job.sent = true
	if expire(tick) or _review != job:
		return {}
	var ranked := request
	if votes != null:
		var plan := Plan.combine(request, votes, quorum)
		if plan.is_empty():
			_retire()
			return {}
		if plan.next == "preview":
			return _complete(job, plan.choice_id)
		ranked = plan.request
	var remaining := job.deadline - Time.get_ticks_usec()
	if remaining < 1000 or not is_instance_valid(client):
		_retire()
		return {}
	# The broker only gets the remaining wall-clock budget.
	var payload := ranked.duplicate()
	payload.deadlineMs = floori(remaining / 1000.0)
	payload.make_read_only()
	job.client = client
	var reply := await client.review(payload)
	if _review != job:
		return {}
	job.client = null
	if reply.size() != 6 or not is_same(reply.get("id"), request.id) or \
			not is_same(reply.get("revision"), request.revision) or \
			not is_same(reply.get("decision"), "preview") or not is_same(reply.get("reason"), "ok") or \
			not reply.get("source") is String or reply.source not in ["gguf", "lan", "remote"]:
		_retire()
		return {}
	return _complete(job, reply.get("choiceId"))


func _complete(job: Review, choice: Variant) -> Dictionary:
	if Time.get_ticks_usec() >= job.deadline or not Wire._choice_id(choice, job.request.choices.size()):
		_retire()
		return {}
	# Never give out or retain the client's mutable reply. Keep its index private
	# until finish validates the original observation again on the game thread.
	job.index = int(choice[1]) - 1
	job.completion = {"ready": true}
	job.completion.make_read_only()
	return job.completion


## Returns ONLY a zero-based index into the original question, or -1.
## No selection, new preview, reservation or game write takes place here.
func finish(request: Dictionary, completion: Dictionary, tick: int) -> int:
	var job := _review
	if _busy or job == null or job.index < 0 or not is_same(request, job.request) or \
			not is_same(completion, job.completion):
		return -1
	if expire(tick) or _review != job:
		return -1
	_retire()
	return job.index if Time.get_ticks_usec() < job.deadline else -1
