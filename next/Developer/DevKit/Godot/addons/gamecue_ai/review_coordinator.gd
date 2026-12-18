extends RefCounted
## One game-thread stream per actor. Ask is local. A separate explicit request
## may advise a NEW preview. No callback from a provider applies game effects.

const Live := preload("res://addons/gamecue_ai/live_commands.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Perception := preload("res://addons/gamecue_ai/perception.gd")
const Client := preload("res://addons/gamecue_ai/review_client.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Wire := preload("res://addons/gamecue_ai/review_wire.gd")

var _world: Ledger
var _senses: Perception
var _stream := Live.new()
var _scope := {}
var _enabled := false
var _view := {}
var _turn := 0
var _epoch := 0
var _sequence := 0
var _expires := 0
var _ttl := 300
var _revision := 0
var _request := {}
var _ids: Array[String] = []
var _action := ""
var _deadline := 0
var _sent := false
var _consensus := {}
var _client: Client
var _changing := false
var _interrupted := false


func configure(world: Ledger, perception: Perception, verbs: Dictionary, enable_review := false,
		addresses: Array = [], ttl := 300) -> bool:
	if _changing:
		invalidate()
		return false
	invalidate()
	_world = null
	_senses = null
	_enabled = false
	if world == null or perception == null or not _stream.configure(verbs, addresses, ttl, world, true):
		return false
	_world = world
	_senses = perception
	_enabled = enable_review
	_ttl = ttl
	return true


func current() -> Dictionary:
	var result := _stream.current()
	if not result.is_empty():
		result.turn = _turn
		result.stream = get_instance_id()
	return result


func candidate_ids() -> Array:
	var ids := _scope.keys()
	ids.sort()
	return ids


func awaiting_review() -> bool:
	return not _request.is_empty()


func _live(frame: Dictionary) -> bool:
	return _world != null and is_same(frame, _senses._current) and frame.get("valid") == true and frame.is_read_only() and \
		frame.has_all(["epoch", "tick", "actor", "revision", "sequence"]) and frame.epoch == _world._epoch and \
		frame.tick >= _world._now and _senses.is_current(frame, frame.actor, frame.epoch, frame.revision, frame.tick, frame.sequence)


func _retire() -> void:
	var client := _client
	var request := _request
	_client = null
	_request = {}
	_scope.clear()
	_ids = []
	_action = ""
	_sent = false
	_consensus = {}
	if is_instance_valid(client) and not request.is_empty():
		client.cancel_request(request.id)


## Manual takeover, room exit, new save or permission change.
func invalidate() -> void:
	_stream.invalidate()
	if _changing:
		_interrupted = true
		return
	_changing = true
	_view = {}
	_retire()
	_changing = false


func _pause(route: String, reason: String) -> Dictionary:
	_stream.invalidate()
	_stream._reply(route, reason)
	_turn += 1
	return current()


static func _room(frame: Dictionary) -> Dictionary:
	return {"actor": frame.actor, "revision": frame.revision, "items": frame.items}


static func _reviewable(state: Dictionary, verify_preview: bool) -> bool:
	return (state.get("route") == "clarify" and state.reason in ["ambiguous", "no_target"]) or \
		(verify_preview and state.get("route") == "preview" and state.can_confirm)


func ask(text: String, frame: Dictionary, offered_verb: String = "") -> Dictionary:
	if _changing:
		invalidate()
		return {}
	invalidate()
	if not _live(frame) or frame.tick > 0x7fffffffffffffff - _ttl:
		return _pause("stale", "invalid_frame")
	_epoch = frame.epoch
	_sequence = frame.sequence
	_expires = frame.tick + _ttl
	_turn += 1
	var room := _room(frame)
	var result := _stream._read(text, room, frame.tick, offered_verb, _scope if _enabled else null)
	if not _reviewable(result, true) or _scope.size() > 8:
		_scope.clear()
	if not _scope.is_empty() or result.route == "preview":
		_view = Live._view(room)
	return current()


func _fits(frame: Dictionary, fresh: bool) -> bool:
	if _view.is_empty() or not _live(frame) or frame.epoch != _epoch or frame.revision != _view.revision or \
			frame.actor != _view.actor or frame.tick >= _expires:
		return false
	return frame.sequence > _sequence if fresh else frame.sequence == _sequence


## Ranked rows are exact {target, label} pairs. Only the developer-approved
## public text and labels go on the wire. Keep the returned request by identity.
func begin_review(ticket: Dictionary, frame: Dictionary, public_text: String, lang: String,
		ranked: Array, deadline_ms := 1000, verify_preview := false) -> Dictionary:
	if _changing or not _enabled or awaiting_review() or not is_same(ticket.get("stream"), get_instance_id()) or \
			not is_same(ticket.get("turn"), _turn) or \
			not _reviewable(_stream.current(), verify_preview):
		return {}
	if not _fits(frame, false):
		_pause("stale", "context_changed")
		return {}
	_pause("clarify", "invalid_review")
	if _scope.is_empty() or ranked.size() != _scope.size():
		return {}
	var choices := []
	var bindings: Array[String] = []
	var labels := {}
	for row in ranked:
		if not row is Dictionary or row.size() != 2 or not row.get("target") is String or \
				not row.get("label") is String or row.label.length() > 120 or not _scope.has(row.target) or \
				bindings.has(row.target):
			return {}
		var label: String = row.label.strip_edges().to_lower()
		if label.is_empty() or labels.has(label):
			return {}
		labels[label] = true
		if choices.is_empty():
			_action = _scope[row.target]
		elif _scope[row.target] != _action:
			return {}
		bindings.append(row.target)
		var option := {"id": "c%d" % bindings.size(), "label": row.label,
				"kind": _action if _action in Wire.KINDS else "custom", "rank": bindings.size()}
		option.make_read_only()
		choices.append(option)
	choices.make_read_only()
	_revision = 1 if _revision == 2147483647 else _revision + 1
	var request := {"id": Crypto.new().generate_random_bytes(16).hex_encode(), "revision": _revision,
			"text": public_text, "lang": lang, "deadlineMs": deadline_ms, "choices": choices}
	if not Wire.valid_request(request):
		return {}
	request.make_read_only()
	_deadline = Time.get_ticks_usec() + deadline_ms * 1000
	_request = request
	_ids = bindings
	_pause("review", "pending")
	return _request


## Optional nonblocking transport. The caller must re-sample and call finish
## on the game thread. Cancellation can resume this coroutine synchronously.
func query(request: Dictionary, client: Client) -> Dictionary:
	return await _send(request, client, {})


## Two agreeing families can give an immediate preview. A weak or split
## vote will ask the explicitly provided client. No client means abstain.
func decide(request: Dictionary, votes: Array, client: Client = null, quorum := 2) -> Dictionary:
	if not is_same(request, _request) or not awaiting_review() or _sent:
		return {}
	var plan := Plan.combine(request, votes, quorum)
	if plan.is_empty():
		return {"id": request.id, "revision": request.revision, "decision": "abstain",
				"source": "local", "reason": "invalid"}
	return await _send(request, client, plan)


func _send(request: Dictionary, client: Client, plan: Dictionary) -> Dictionary:
	if _changing or not awaiting_review() or not is_same(request, _request) or _sent:
		return {}
	_sent = true
	if Time.get_ticks_usec() >= _deadline:
		return {"id": request.id, "revision": request.revision, "decision": "abstain",
				"source": "local", "reason": "timeout"}
	if plan.get("next") == "preview":
		_consensus = {"id": request.id, "revision": request.revision, "decision": "preview",
				"choiceId": plan.choice_id, "source": "ensemble", "reason": "ok"}
		_consensus.make_read_only()
		return _consensus
	if not is_instance_valid(client):
		return {"id": request.id, "revision": request.revision, "decision": "abstain",
				"source": "local", "reason": "unavailable"}
	_client = client
	var reply := await client.review(plan.get("request", request))
	if not is_same(request, _request):
		return {}
	_client = null
	return reply


static func _fallback(request: Dictionary, reply: Dictionary) -> String:
	if not reply.has_all(["id", "revision", "decision", "source", "reason"]) or \
			not reply.id is String or not reply.revision is int or not reply.source is String or \
			not reply.decision is String or not reply.reason is String or reply.id != request.id or \
			reply.revision != request.revision or reply.size() != (6 if reply.has("choiceId") else 5):
		return "invalid_review"
	if reply.source == "local":
		if reply.decision == "abstain" and not reply.has("choiceId") and \
				(reply.reason in Wire.LOCAL_REASONS or reply.reason == "cancelled"):
			return reply.reason
		return "invalid_review"
	if reply.source not in ["gguf", "lan", "remote"] or reply.reason != "ok":
		return "invalid_review"
	if reply.decision == "preview" and Wire._choice_id(reply.get("choiceId"), request.choices.size()):
		return ""
	if not reply.has("choiceId") and reply.decision in ["abstain", "clarify"]:
		return reply.decision
	return "invalid_review"


## An empty return belongs to a superseded job. Leave the latest UI alone.
func finish(request: Dictionary, reply: Dictionary, frame: Dictionary) -> Dictionary:
	if _changing or not awaiting_review() or not is_same(request, _request):
		return {}
	var ids := _ids
	var action := _action
	var agreed := not _consensus.is_empty() and is_same(reply, _consensus)
	_changing = true
	_interrupted = false
	_retire()
	_changing = false
	if _interrupted or not _fits(frame, true):
		return _pause("stale", "context_changed")
	var view := Live._view(_room(frame))
	if view != _view:
		return _pause("stale", "context_changed")
	_sequence = frame.sequence
	var reason := "" if agreed else _fallback(request, reply)
	if Time.get_ticks_usec() >= _deadline:
		return _pause("clarify", "timeout")
	if reason != "":
		return _pause("clarify", reason)
	var choice := {"verb": action, "target": ids[int(reply.choiceId[1]) - 1], "reason": "consensus" if agreed else "reviewed"}
	_turn += 1
	_stream._issue(choice, view, frame.tick)
	return current()


func expire(tick: int) -> bool:
	if _changing or not awaiting_review() or (tick >= _world._now and tick < _expires and \
			_world._epoch == _epoch and Time.get_ticks_usec() < _deadline):
		return false
	invalidate()
	_pause("clarify", "timeout")
	return true


func confirm(token: String, frame: Dictionary, guard: Callable) -> bool:
	return _step(token, frame, guard, Callable(), false)


func settle(token: String, frame: Dictionary, guard: Callable, effect: Callable) -> bool:
	return _step(token, frame, guard, effect, true)


func _check(command: Dictionary, frame: Dictionary, guard: Callable) -> Variant:
	if not guard.is_valid():
		return null
	var result: Variant = guard.call(command)
	return result if _live(frame) else "context_changed"


func _step(token: String, frame: Dictionary, guard: Callable, effect: Callable, settling: bool) -> bool:
	var state := _stream.current()
	if _changing or token.is_empty() or token != state.get("token") or \
			state.route != ("running" if settling else "preview"):
		return false
	_scope.clear()
	if not _fits(frame, true):
		_pause("stale", "context_changed")
		return false
	_sequence = frame.sequence
	_changing = true
	var checked := _check.bind(frame, guard)
	var ok := _stream.settle(token, _room(frame), frame.tick, checked, effect) if settling else \
			_stream.confirm(token, _room(frame), frame.tick, checked)
	_changing = false
	return ok
