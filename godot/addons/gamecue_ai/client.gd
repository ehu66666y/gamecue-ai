class_name GameCueClient
extends Node
## GameCue AI by LSM. Register local callbacks or opt in to the loopback bridge.
## No engine dependency or network activity is required for authored replies.

signal reply_ready(reply: Dictionary)
signal control_ready(reply: Dictionary)
signal search_ready(reply: Dictionary)
signal media_ready(reply: Dictionary)
signal media_cancelled(id: String)
signal provider_cancelled(kind: String)
signal bundle_ready(status: Dictionary)

const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Requests := preload("res://addons/gamecue_ai/requests.gd")
const Bundle := preload("res://addons/gamecue_ai/bundle.gd")

var _specialist_revision := 0

@export_enum("auto", "offline", "intent", "generate") var tier := "auto":
	set(value):
		if tier != value:
			tier = value
			_specialist_revision += 1
@export_range(20, 120000) var timeout_ms := 2500
@export_range(1, 120000) var media_timeout_ms := 30000
@export_range(1, 16384) var max_input_chars := 640
@export_range(1, 384) var max_output_chars := 96
@export_range(1, 1024) var max_tokens := 48
@export_range(-1, 1, 0.01) var min_similarity := 0.72
@export_range(0, 2, 0.01) var min_margin := 0.05

var _pack := {}
var _generator: Callable
var _embedder: Callable
var _port := 0
var _token := ""
var _active: Pending
var _media: Pending
var _images: Callable
var _videos: Callable
var _busy := false
var _bundle: Bundle
var _external: Bundle
var bundle_status := {"state": "offline", "tier": "offline"}
var _manual := false


func _ready() -> void:
	set_process(false)
	if Engine.is_editor_hint() or _manual or tier == "offline":
		return
	var runtime := Bundle.new()
	if runtime.begin(tier != "intent"):
		_bundle = runtime
		bundle_status = {"state": "warming", "tier": "offline"}
		set_process(true)


func _process(_delta: float) -> void:
	if _bundle == null:
		return
	var loaded := _bundle.poll()
	if loaded.is_empty():
		return
	set_process(false)
	var available := "generate" if loaded.generate else ("intent" if loaded.intent else "offline")
	bundle_status = {"state": "ready" if available != "offline" else "failed",
		"tier": available, "files": loaded.files}
	if not _manual:
		if loaded.generate:
			_generator = _bundle.generate
		if loaded.intent:
			_embedder = _bundle.embed
	bundle_ready.emit(bundle_status.duplicate(true))


class Pending extends RefCounted:
	signal done
	signal drained(operation)
	var ended := false
	var reason := ""
	var value: Variant
	var specialist_actor := ""
	var specialist_revision := 0

	func resolve(response: Variant) -> void:
		if ended:
			return
		ended = true
		value = response
		done.emit()

	func fail(cause: String) -> void:
		if ended:
			return
		reason = cause
		resolve(null)

	func receive(response: Variant) -> void:
		drained.emit(self)
		resolve(response)

	func expire(tree: SceneTree, deadline: int) -> void:
		# SceneTree timers can consume the current frame's entire delta immediately.
		# Recheck monotonic time before reporting an actual timeout.
		if ended:
			return
		var left := deadline - Time.get_ticks_usec()
		if left <= 0:
			fail("timeout")
		else:
			var timer := tree.create_timer(left / 1000000.0, true, false, true)
			timer.timeout.connect(expire.bind(tree, deadline), CONNECT_ONE_SHOT)


# Bind a strong reference to the operation, never to a scene node. It stays safe to
# deliver on a worker after a manual stop, a timeout or scene teardown.
static func _deliver(value: Variant, op: Pending) -> void:
	op.receive.call_deferred(value)


func configure_local(generator := Callable(), embedder := Callable()) -> bool:
	if _busy or _media != null:
		return false
	_manual = true
	_port = 0
	_token = ""
	_generator = generator
	_embedder = embedder
	return true


func configure_bridge(port := 19771, token := "") -> bool:
	if _busy or _media != null or port < 1 or port > 65535 or "\r" in token or "\n" in token:
		return false
	_manual = true
	_generator = Callable()
	_embedder = Callable()
	_port = port
	_token = token
	return true


func load_pack(path: String) -> Error:
	if not FileAccess.file_exists(path):
		return ERR_FILE_NOT_FOUND
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary or not data.get("cues") is Array or data.cues.is_empty():
		return ERR_INVALID_DATA
	var builder := {}
	for cue in data.cues:
		if not Rules.valid_cue(cue) or builder.has(cue.id):
			return ERR_INVALID_DATA
		builder[cue.id] = cue
	_pack = builder
	return OK


func get_cue(id: String) -> Dictionary:
	return _pack.get(id, {}).duplicate(true)


func run_cue(cue: Dictionary, cap := "auto") -> Dictionary:
	return await _run(cue, cap, {})


func decide_control(request: Dictionary, cap := "auto") -> Dictionary:
	return await _decide_control(request, cap, true)


## For player input. No control_ready signal is published, even with a bridge or a legacy model.
func preview_control(request: Dictionary, cap := "auto") -> Dictionary:
	var reply := await _decide_control(request, cap, false)
	if not reply.is_empty():
		reply.requiresConfirmation = reply.action not in ["stop", "idle"]
	return reply


## Register a thread-safe local encoder. No model code is loaded from the profile.
func configure_specialists(profile: Dictionary, digests: Array, encode: Callable) -> bool:
	if _busy or _external != null or not encode.is_valid():
		return false
	var trained := preload("res://addons/gamecue_ai/specialists.gd").new()
	if not trained.load_profile(profile.duplicate(true), digests):
		return false
	for task: Dictionary in trained.tasks.values():
		for plan: Dictionary in task.plans.values():
			var choices: Variant = plan.binding.get("options" if task.kind == "control" else "routes")
			if not choices is Array:
				return false
			var missing: Array = task.labels.duplicate()
			if task.kind == "answer":
				missing.pop_front()
			for item in choices:
				if not item is Dictionary or not missing.has(item.get("id")):
					return false
				missing.erase(item.id)
			if not missing.is_empty():
				return false
	trained.encoder = encode
	_external = Bundle.new()
	_external.specialists = trained
	_specialist_revision += 1
	return true


## A profile change or a temporary tier switch invalidates scene-local suggestions.
func specialist_revision() -> int:
	return _specialist_revision


func has_specialists() -> bool:
	if tier == "offline":
		return false
	return _external != null or (not _manual and _bundle != null and bundle_status.state == "ready" and _bundle.specialists != null)


## Bounded decision support. This method never emits control_ready or moves an actor.
## The caller owns the preview, confirmation, current revision and frame deadline.
func specialize(request: Dictionary, mode := "fast", budget_ms := 16) -> Dictionary:
	var started := Time.get_ticks_usec()
	if mode not in ["fast", "auto", "parallel", "review"] or budget_ms < 1 or budget_ms > 2000:
		return {}
	var control := request.has("actorId")
	var snapshot := request.duplicate(true)
	var cue := Requests.control_cue(snapshot) if control else snapshot
	if not Rules.valid_cue(cue) or (not control and cue.kind != "dialogue"):
		return {}
	var info := {}
	var active_bundle := _external if _external != null else _bundle
	var version := _specialist_revision
	var halt := control and Requests.should_halt(snapshot)
	if control:
		cancel_specialist(snapshot.actorId, -1 if halt else int(snapshot.get("revision", 0)))
	if halt:
		info.reason = "halted"
	elif not has_specialists():
		info.reason = "offline"
	elif not active_bundle.specialists.accepts(snapshot, "control" if control else "answer"):
		info.reason = "profileMismatch"
	elif not Rules.plain(snapshot.get("input"), mini(256, max_input_chars)):
		info.reason = "invalidInput"
	elif control and active_bundle.specialists.blocked(snapshot):
		cancel_specialist(snapshot.actorId)
		info.reason = "halted"
	elif not is_inside_tree() or Time.get_ticks_usec() + active_bundle.specialists.minimum_us(snapshot, mode) >= started + budget_ms * 1000:
		# Skip even the worker dispatch when there is no room for one measured pass.
		info.reason = "budget"
	elif _busy:
		info.reason = "busy"
	else:
		_busy = true
		var job := {"id": snapshot.id, "language": snapshot.language, "input": snapshot.input,
			"mode": mode, "expiresUs": started + budget_ms * 1000,
			"actorId": snapshot.get("actorId", ""), "revision": int(snapshot.get("revision", 0)) if control else 0}
		var op := await _invoke(active_bundle.predict, job, budget_ms, "specialize")
		_active = null
		_busy = false
		if op.reason == "cancelled" or not is_inside_tree():
			return {}
		if not has_specialists() or version != _specialist_revision:
			info.reason = "offline" if not has_specialists() else "providerChanged"
		elif Time.get_ticks_usec() >= job.expiresUs or op.reason == "timeout":
			info.reason = "timeout"
			# Count measured work only if this operation actually delivered it.
			# Late choices and votes are never exposed to the caller.
			if op.value is Dictionary and op.value.has("workerUs"):
				info.workerUs = op.value.workerUs
		elif op.reason == "busy":
			info.reason = "busy"
		elif not op.value is Dictionary:
			info.reason = "backendError"
		else:
			info = op.value
	# A second head on the same vector is not an independent vote for starting movement.
	if control and mode == "auto" and info.reason == "ok" and info.get("votes", []) == [cue.fallback]:
		info.reason = "lowConfidence"
		info.choice = cue.fallback
		info.recoveryBlocked = true
	if info.reason == "ok" and not Rules.has_id(cue.options if control else cue.get("routes", []), info.get("choice")):
		info.reason = "invalidOutput"
	var reply := Rules.result(cue, cue.fallback, info.reason)
	if info.reason == "ok":
		if control and Rules.has_id(cue.options, info.choice):
			reply = Rules.result(cue, info.choice, "ok", "intent")
		elif not control:
			for route in cue.routes:
				if route.id == info.choice:
					reply = Rules.result(cue, route.text, "ok", "intent")
					reply.routeId = route.id
	if control:
		reply = Requests.control_reply(snapshot, reply)
		reply.requiresConfirmation = reply.action not in ["stop", "idle"]
	reply.elapsedMs = (Time.get_ticks_usec() - started) / 1000.0
	reply.review = info
	return reply


func check_control(request: Dictionary, plan: Dictionary, cap: String) -> Dictionary:
	return await preload("res://addons/gamecue_ai/control_checks.gd").run(self, request, plan, cap)


func _decide_control(request: Dictionary, cap: String, publish: bool) -> Dictionary:
	var cue := Requests.control_cue(request)
	if cue.is_empty() or Rules.tier_limit(tier, cap) < 0:
		return {}
	var snapshot := request.duplicate(true)
	snapshot.revision = int(snapshot.get("revision", 0))
	var decision: Dictionary
	var halt := Requests.should_halt(snapshot)
	cancel_specialist(snapshot.actorId, -1 if halt else snapshot.revision)
	if halt:
		decision = Rules.result(cue, cue.fallback, "halted")
	else:
		decision = await _run(cue, cap, snapshot)
	if decision.is_empty():
		return {}
	var reply := Requests.control_reply(snapshot, decision)
	if publish:
		control_ready.emit(reply.duplicate(true))
	return reply


func _run(cue: Dictionary, cap: String, control: Dictionary) -> Dictionary:
	var limit := Rules.tier_limit(tier, cap)
	if not Rules.valid_cue(cue) or limit < 0:
		return {}
	var snapshot := cue.duplicate(true)
	if _busy:
		return Rules.result(snapshot, snapshot.fallback, "busy")
	if not is_inside_tree():
		return Rules.result(snapshot, snapshot.fallback, "unavailable")
	_busy = true
	var started := Time.get_ticks_msec()
	var reply: Dictionary
	if limit == 0:
		reply = Rules.result(snapshot, snapshot.fallback, "offline")
	elif _port > 0:
		reply = await _bridge(snapshot, limit, control)
	else:
		reply = await _local(snapshot, limit, started, not control.is_empty())
	_active = null
	_busy = false
	if not reply.is_empty():
		reply.elapsedMs = Time.get_ticks_msec() - started
		if control.is_empty():
			reply_ready.emit(reply.duplicate(true))
	return reply


func cancel_current() -> void:
	if _active != null:
		_active.fail("cancelled")


## Stop affects this actor's outstanding preview only. A newer revision also
## supersedes a pending preview, without granting a second worker slot.
func cancel_specialist(actor_id: String, before_revision := -1) -> void:
	if not actor_id.is_empty() and _active != null and _active.specialist_actor == actor_id:
		if before_revision < 0 or _active.specialist_revision < before_revision:
			_active.fail("cancelled")


## Query only visible journal entries, recipes, map markers or items.
func search(request: Dictionary, cap := "auto") -> Dictionary:
	var limit := Rules.tier_limit(tier, cap)
	if limit < 0 or not Requests.valid_search(request):
		return {}
	var snapshot := request.duplicate(true)
	snapshot.limit = int(snapshot.get("limit", 3))
	var started := Time.get_ticks_msec()
	var reply: Dictionary
	if limit == 0 or (_port == 0 and not _embedder.is_valid()):
		reply = Requests.search_reply(snapshot, "offline")
	elif _busy:
		reply = Requests.search_reply(snapshot, "busy")
	elif not is_inside_tree():
		reply = Requests.search_reply(snapshot, "unavailable")
	else:
		_busy = true
		if _port > 0:
			var op := Pending.new()
			_active = op
			await _post(op, "search", snapshot, limit, timeout_ms)
			reply = _search_response(snapshot, op)
		else:
			var texts := PackedStringArray([snapshot.input])
			var length := Rules.units(snapshot.input)
			for entry in snapshot.entries:
				texts.append(entry.label)
				length += Rules.units(entry.label)
			if length > max_input_chars:
				reply = Requests.search_reply(snapshot, "promptTooLong")
			else:
				var op := await _invoke(_embedder, texts, timeout_ms, "intent")
				if op.reason.is_empty():
					reply = Requests.ranked(snapshot, op.value, min_similarity)
				elif op.reason != "cancelled":
					reply = Requests.search_reply(snapshot, op.reason)
		_active = null
		_busy = false
	if not reply.is_empty():
		reply.elapsedMs = Time.get_ticks_msec() - started
		search_ready.emit(reply.duplicate(true))
	return reply


func _search_response(request: Dictionary, op: Pending) -> Dictionary:
	if not op.reason.is_empty():
		return {} if op.reason == "cancelled" else Requests.search_reply(request, op.reason)
	var body: Variant = op.value
	if body is Dictionary and body.get("id") == request.id:
		if body.get("tier") == "offline" and body.get("reason") in ["offline", "busy", "lowConfidence", "promptTooLong", "timeout", "backendError"]:
			return Requests.search_reply(request, body.reason)
		var ids: Variant = body.get("matches")
		if body.get("source") == "model" and body.get("tier") == "intent" and body.get("reason") == "ok" and ids is Array and not ids.is_empty() and ids.size() <= request.limit:
			var seen := {}
			for id in ids:
				if not id is String or seen.has(id) or not Rules.has_id(request.entries, id):
					return Requests.search_reply(request, "invalidOutput")
				seen[id] = true
			return Requests.search_reply(request, "ok", ids)
	return Requests.search_reply(request, "invalidOutput")


## These local adapters are independent from the installed chat/embedding bundle.
func configure_media(images := Callable(), videos := Callable()) -> bool:
	if _media != null:
		return false
	_images = images
	_videos = videos
	return true


func cancel_media() -> void:
	if _media != null:
		_media.fail("cancelled")


## Providers call deliver(asset_id) once, or deliver(null) when cancellation has drained.
func generate_media(request: Dictionary, cap := "auto") -> Dictionary:
	var limit := Rules.tier_limit(tier, cap)
	if limit < 0 or not Requests.valid_media(request) or media_timeout_ms < 1 or media_timeout_ms > 120000:
		return {}
	var snapshot := request.duplicate(true)
	for key in ["seed", "fps", "frames", "width", "height"]:
		snapshot[key] = int(snapshot.get(key, 0))
	var provider := _images if snapshot.kind == "image" else _videos
	var started := Time.get_ticks_msec()
	var reply: Dictionary
	if limit < 2 or (not provider.is_valid() and _port == 0):
		reply = Requests.media_reply(snapshot, "offline")
	elif _media != null:
		reply = Requests.media_reply(snapshot, "busy")
	elif not is_inside_tree():
		reply = Requests.media_reply(snapshot, "unavailable")
	else:
		var op := Pending.new()
		_media = op
		if provider.is_valid():
			var query := snapshot.duplicate(true)
			query.erase("fallbackAssetId")
			var window := media_timeout_ms
			var timer := get_tree().create_timer(window / 1000.0, true, false, true)
			timer.timeout.connect(op.fail.bind("timeout"), CONNECT_ONE_SHOT)
			op.drained.connect(_finish_media, CONNECT_ONE_SHOT)
			provider.call(query, _deliver.bind(op))
			if not op.ended:
				await op.done
			if op.reason.is_empty() and Time.get_ticks_msec() - started >= window:
				op.reason = "timeout"
			if op.reason in ["timeout", "cancelled"]:
				media_cancelled.emit(snapshot.id)
			if op.reason.is_empty():
				op.reason = "ok" if Requests.asset_id(op.value) else "invalidOutput"
			reply = Requests.media_reply(snapshot, op.reason, op.value)
		else:
			await _post(op, "media", snapshot, limit, media_timeout_ms)
			_media = null
			reply = _media_response(snapshot, op)
		if op.reason == "cancelled":
			return {}
	reply.elapsedMs = Time.get_ticks_msec() - started
	media_ready.emit(reply.duplicate(true))
	return reply


func _finish_media(op: Pending) -> void:
	if _media == op:
		_media = null


func _media_response(request: Dictionary, op: Pending) -> Dictionary:
	if not op.reason.is_empty():
		return Requests.media_reply(request, op.reason)
	var body: Variant = op.value
	if body is Dictionary and body.get("id") == request.id and body.get("kind") == request.kind:
		if body.get("tier") == "offline" and body.get("reason") in ["offline", "busy", "timeout", "backendError", "invalidOutput"]:
			return Requests.media_reply(request, body.reason)
		if body.get("tier") == "generate" and body.get("source") == "model" and body.get("reason") == "ok" and Requests.asset_id(body.get("assetId")):
			return Requests.media_reply(request, "ok", body.assetId)
	return Requests.media_reply(request, "invalidOutput")


func _exit_tree() -> void:
	cancel_current()
	cancel_media()
	if _external != null:
		_external.close()
		_external = null
	if _bundle != null:
		_bundle.close()
		_bundle = null


func _local(cue: Dictionary, limit: int, started: int, control: bool) -> Dictionary:
	var intent: bool = cue.kind == "intent"
	var choice: bool = cue.kind == "choice"
	var routes: Variant = cue.get("options" if intent or control else "routes")
	var can_match: bool = _embedder.is_valid() and routes is Array and not routes.is_empty() and cue.get("input") != null and not cue.input.strip_edges().is_empty()
	var failure := ""
	if limit == 2 and not intent and _generator.is_valid():
		var query := cue.duplicate(true)
		query.erase("fallback")
		query.erase("routes")
		query.max_tokens = mini(max_tokens, 16 if choice else (24 if cue.kind == "bark" else max_tokens))
		query.temperature = 0.0 if choice else 0.35
		query.max_chars = max_output_chars
		var window := maxi(1, int(timeout_ms * 0.75)) if can_match else timeout_ms
		if Rules.units(JSON.stringify(query)) > max_input_chars:
			failure = "promptTooLong"
		else:
			var call := await _invoke(_generator, query, window, "generate")
			if call.reason == "cancelled":
				return {}
			failure = call.reason
			if failure.is_empty():
				var answer: String = call.value.strip_edges() if call.value is String else ""
				var valid := Rules.has_id(cue.options, answer) if choice else Rules.plain(answer, max_output_chars)
				if valid:
					return Rules.result(cue, answer, "ok", "generate")
				failure = "invalidOutput"
	if not can_match:
		return Rules.result(cue, cue.fallback, "offline" if failure.is_empty() else failure)

	var texts := PackedStringArray([cue.input])
	var length := Rules.units(cue.input)
	for item in routes:
		length += Rules.units(item.label)
		texts.append(item.label)
	var remaining := timeout_ms - (Time.get_ticks_msec() - started)
	var matched: Dictionary
	if remaining <= 0:
		matched = {"reason": "timeout"}
	elif length > max_input_chars:
		matched = {"reason": "promptTooLong"}
	else:
		var embeddings := await _invoke(_embedder, texts, remaining, "intent")
		if embeddings.reason == "cancelled":
			return {}
		if not embeddings.reason.is_empty():
			matched = {"reason": embeddings.reason}
		else:
			matched = Rules.match_vectors(embeddings.value, routes, min_similarity, min_margin)
	var reply: Dictionary
	if matched.reason != "ok":
		reply = Rules.result(cue, cue.fallback, matched.reason)
	elif intent or control:
		reply = Rules.result(cue, matched.item.id, "ok", "intent")
	else:
		reply = Rules.result(cue, matched.item.text, "ok", "intent")
		reply.routeId = matched.item.id
	reply.generationFailure = null if failure.is_empty() else failure
	return reply


func _invoke(provider: Callable, input: Variant, window: int, kind: String) -> Pending:
	var op := Pending.new()
	var runtime := provider.get_object() as Bundle
	if runtime != null and runtime.is_busy():
		op.fail("busy")
		return op
	_active = op
	var deadline := Time.get_ticks_usec() + window * 1000
	if kind == "specialize":
		deadline = input.expiresUs
		op.specialist_actor = input.actorId
		op.specialist_revision = input.revision
	op.expire(get_tree(), deadline)
	if not op.ended:
		provider.call(input, _deliver.bind(op))
	if not op.ended:
		await op.done
	if op.reason.is_empty() and Time.get_ticks_usec() >= deadline:
		op.reason = "timeout"
	if op.reason in ["timeout", "cancelled"]:
		if runtime != null:
			runtime.cancel(kind)
		provider_cancelled.emit(kind)
	return op


func _post(op: Pending, path: String, payload: Dictionary, limit: int, window: int) -> void:
	var http := HTTPRequest.new()
	http.max_redirects = 0
	http.body_size_limit = 8192
	http.timeout = window / 1000.0 + 0.5
	add_child(http)
	http.request_completed.connect(func(status: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
		if status == HTTPRequest.RESULT_SUCCESS and code == 200:
			op.resolve(JSON.parse_string(body.get_string_from_utf8()))
		else:
			op.fail("timeout" if status == HTTPRequest.RESULT_TIMEOUT else "unavailable")
	, CONNECT_ONE_SHOT)
	var headers := PackedStringArray(["Content-Type: application/json", "X-GameCue-Tier: " + Rules.TIERS[limit]])
	if not _token.is_empty():
		headers.append("Authorization: Bearer " + _token)
	var url := "http://127.0.0.1:%d/v1/%s" % [_port, path]
	if http.request(url, headers, HTTPClient.METHOD_POST, JSON.stringify(payload)) != OK:
		op.fail("unavailable")
	if not op.ended:
		# Loopback handshakes should be quick. Do not shorten a connected model's deadline.
		var dial := get_tree().create_timer(0.35, true, false, true)
		var connection := weakref(http) as WeakRef
		dial.timeout.connect(func() -> void:
			var active := connection.get_ref() as HTTPRequest
			if op.ended or active == null:
				return
			if active.get_http_client_status() in [HTTPClient.STATUS_CONNECTING, HTTPClient.STATUS_RESOLVING, HTTPClient.STATUS_CANT_CONNECT]:
				op.fail("unavailable")
		, CONNECT_ONE_SHOT)
		await op.done
	if op.reason in ["cancelled", "unavailable"]:
		http.cancel_request()
	http.queue_free()


func _bridge(cue: Dictionary, limit: int, control: Dictionary) -> Dictionary:
	var op := Pending.new()
	_active = op
	if control.is_empty():
		await _post(op, "run", cue, limit, timeout_ms)
	else:
		await _post(op, "control", control, limit, timeout_ms)
	if op.reason == "cancelled":
		return {}
	if not op.reason.is_empty():
		return Rules.result(cue, cue.fallback, op.reason)
	var reply: Variant = op.value
	if not reply is Dictionary or reply.get("id") != cue.id or reply.get("tier") not in Rules.TIERS:
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if Rules.TIERS.find(reply.tier) > limit:
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if not control.is_empty() and (reply.get("actorId") != control.actorId or reply.get("revision") != control.get("revision", 0)):
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if reply.tier == "offline":
		var fallback := Rules.result(cue, cue.fallback, str(reply.get("reason", "offline")))
		fallback.generationFailure = reply.get("generationFailure")
		return fallback
	if reply.get("source") != "model" or reply.get("reason") != "ok":
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if cue.kind in ["choice", "intent"]:
		if Rules.has_id(cue.options, reply.get("choiceId")) and reply.get("text") == null:
			if not control.is_empty():
				var safe := Rules.result(cue, reply.choiceId, "ok", reply.tier)
				safe.generationFailure = reply.get("generationFailure")
				return safe
			return reply
	elif reply.tier == "intent":
		if cue.get("routes") is Array:
			for route in cue.routes:
				if route.id == reply.get("routeId") and route.text == reply.get("text"):
					return reply
	elif Rules.plain(reply.get("text"), max_output_chars) and reply.get("choiceId") == null:
		return reply
	return Rules.result(cue, cue.fallback, "invalidOutput")
