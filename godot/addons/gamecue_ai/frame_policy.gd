extends RefCounted
## One instance per scene. Reuse only successful, confirmed-catalog IDs, never an action or a revision.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Requests := preload("res://addons/gamecue_ai/requests.gd")
const MAX_ENTRIES := 32
const TTL_US := 2000000
var _entries := {}
var _epoch := 0
var _running := {}
var _answers := {}


class RequestGroup extends RefCounted:
	signal finished
	var decision := {}
	var ended := false

	func finish(value: Dictionary) -> void:
		if not ended:
			decision = value
			ended = true
			finished.emit()


func clear() -> void:
	_entries.clear()
	_epoch += 1
	var active := _running.values()
	_running.clear()
	for pending: RequestGroup in active:
		pending.finish({})


## An exact, authored prompt can return its own route immediately. Never bind movement here.
func bind_answers(cue: Dictionary, phrases: Dictionary) -> bool:
	if not Rules.valid_cue(cue) or cue.kind != "dialogue" or not cue.get("routes") is Array:
		return false
	if not cue.has("language") or phrases.size() > 64:
		return false
	var registry := {}
	for phrase in phrases:
		if not Rules.plain(phrase, 256) or not Rules.has_id(cue.routes, phrases[phrase]):
			return false
		registry[phrase] = phrases[phrase]
	var template := cue.duplicate(true)
	template.erase("input")
	_answers = {"template": template, "phrases": registry}
	return true


func _scripted(cue: Dictionary) -> String:
	if _answers.is_empty() or not _answers.phrases.has(cue.get("input")):
		return ""
	var template := cue.duplicate()
	template.erase("input")
	return _answers.phrases[cue.input] if template == _answers.template else ""


static func _frame_ms() -> float:
	var rate := Engine.get_frames_per_second()
	if Engine.get_process_frames() < 3 or rate <= 1:
		rate = float(Engine.max_fps) if Engine.max_fps > 0 else 60.0
	if Engine.max_fps > 0:
		rate = minf(rate, Engine.max_fps) if rate > 0 else float(Engine.max_fps)
	return 1000.0 / clampf(rate if rate > 0 else 60.0, 1.0, 360.0)


static func _project(snapshot: Dictionary, cue: Dictionary, selected: String, reason: String) -> Dictionary:
	var action := snapshot.has("actorId")
	var ok := reason == "ok"
	var reply := Rules.result(cue, cue.fallback, reason)
	if action:
		if ok and Rules.has_id(cue.options, selected):
			reply = Rules.result(cue, selected, "ok", "intent")
		reply = Requests.control_reply(snapshot, reply)
		reply.requiresConfirmation = reply.action not in ["stop", "idle"]
	elif ok:
		for route in cue.routes:
			if route.id == selected:
				reply = Rules.result(cue, route.text, "ok", "intent")
				reply.routeId = selected
	return reply


func suggest(client: Node, request: Dictionary, mode := "fast", budget_ms := 0) -> Dictionary:
	var start := Time.get_ticks_usec()
	if mode not in ["fast", "auto", "parallel", "review"] or budget_ms < 0 or budget_ms > 2000:
		return {}
	var snapshot := request.duplicate(true)
	var action := snapshot.has("actorId")
	var cue := Requests.control_cue(snapshot) if action else snapshot
	if not Rules.valid_cue(cue) or (not action and cue.kind != "dialogue"):
		return {}
	if action and Requests.should_halt(snapshot):
		if is_instance_valid(client) and client.has_method("cancel_specialist"):
			client.cancel_specialist(snapshot.actorId)
		clear()
		return _project(snapshot, cue, "", "halted")
	if not action and mode in ["fast", "auto"]:
		var id := _scripted(cue)
		if not id.is_empty():
			var scripted := _project(snapshot, cue, id, "ok")
			scripted.source = "authored"
			scripted.tier = "offline"
			scripted.reason = "authored"
			scripted.elapsedMs = (Time.get_ticks_usec() - start) / 1000.0
			return scripted
	if not client.has_specialists():
		clear()
		return _project(snapshot, cue, "", "offline")
	if not Rules.plain(snapshot.get("input"), mini(256, client.max_input_chars)):
		return _project(snapshot, cue, "", "invalidInput")
	var frame_ms := _frame_ms()
	var window := budget_ms if budget_ms > 0 else clampi(ceili(frame_ms * 2), 12, 67)
	var identity := snapshot.duplicate()
	if action:
		identity.erase("revision")
	var version: int = client.specialist_revision()
	var key := JSON.stringify([client.get_instance_id(), version, mode, identity], "", true, true).sha256_text()
	var saved: Dictionary = _entries.get(key, {})
	var flight := key + "/" + str(window)
	var epoch := _epoch
	var reply: Dictionary
	# A coalesced caller shares its leader. A different revision can instead
	# retire an old preview even when this request is cached or over budget.
	if action and not _running.has(flight) and client.has_method("cancel_specialist"):
		client.cancel_specialist(snapshot.actorId, int(snapshot.get("revision", 0)))
		if epoch != _epoch or not is_instance_valid(client) or not client.has_specialists() or version != client.specialist_revision():
			return {}
	if not saved.is_empty() and start < saved.expires:
		reply = _project(snapshot, cue, saved.id, "ok")
		reply.cached = true
	elif _running.has(flight):
		var open: RequestGroup = _running[flight]
		await open.finished
		if epoch != _epoch or open.decision.is_empty() or not is_instance_valid(client) or not client.has_specialists():
			return {}
		if version != client.specialist_revision():
			return {}
		reply = _project(snapshot, cue, open.decision.id, open.decision.reason)
		reply.shared = true
	elif (Engine.max_fps > 0 and window * Engine.max_fps < 1000) or Time.get_ticks_usec() - start >= window * 1000:
		# A slow load depresses the rolling FPS estimate. Only a configured cap
		# can rule out an entire frame before we have tried the current request.
		reply = _project(snapshot, cue, "", "budget")
	else:
		var group := RequestGroup.new()
		_running[flight] = group
		reply = await client.specialize(snapshot, mode, window)
		if _running.get(flight) == group:
			_running.erase(flight)
		if epoch != _epoch or reply.is_empty() or not is_instance_valid(client) or not client.has_specialists() or version != client.specialist_revision():
			group.finish({})
			return {}
		if Time.get_ticks_usec() - start < window * 1000 and reply.reason == "ok":
			if _entries.size() >= MAX_ENTRIES:
				_entries.erase(_entries.keys()[0])
			_entries[key] = {"id": reply.choiceId if action else reply.routeId, "expires": start + TTL_US}
		reply.cached = false
		var selected: String = (reply.choiceId if action else reply.routeId) if reply.reason == "ok" else ""
		var status: String = "timeout" if Time.get_ticks_usec() - start >= window * 1000 else reply.reason
		group.finish({"id": selected, "reason": status})
		if epoch != _epoch or not is_instance_valid(client) or not client.has_specialists() or version != client.specialist_revision():
			return {}
	if not reply.has("cached"):
		reply.cached = false
	reply.elapsedMs = (Time.get_ticks_usec() - start) / 1000.0
	if reply.elapsedMs >= window and reply.reason == "ok":
		reply = _project(snapshot, cue, "", "timeout")
		reply.elapsedMs = (Time.get_ticks_usec() - start) / 1000.0
	reply.budgetMs = window
	return reply
