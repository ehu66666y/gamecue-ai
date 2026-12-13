class_name GameCueClient
extends Node
## GameCue AI by LSM. Register local callbacks or opt in to the loopback bridge.
## No engine dependency or network activity is required for authored replies.

signal reply_ready(reply: Dictionary)
signal provider_cancelled(kind: String)
signal bundle_ready(status: Dictionary)

const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Bundle := preload("res://addons/gamecue_ai/bundle.gd")

@export_enum("auto", "offline", "intent", "generate") var tier := "auto"
@export_range(20, 120000) var timeout_ms := 2500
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
var _busy := false
var _bundle: Bundle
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
		provider_cancelled.connect(_bundle.cancel)
	bundle_ready.emit(bundle_status.duplicate(true))


class Pending extends RefCounted:
	signal done
	var ended := false
	var reason := ""
	var value: Variant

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

	func deliver(response: Variant) -> void:
		# Native worker threads must never resume scene code directly.
		resolve.call_deferred(response)


func configure_local(generator := Callable(), embedder := Callable()) -> bool:
	if _busy:
		return false
	_manual = true
	_port = 0
	_token = ""
	_generator = generator
	_embedder = embedder
	return true


func configure_bridge(port := 19771, token := "") -> bool:
	if _busy or port < 1 or port > 65535 or "\r" in token or "\n" in token:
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
		reply = await _bridge(snapshot, limit)
	else:
		reply = await _local(snapshot, limit, started)
	_active = null
	_busy = false
	if not reply.is_empty():
		reply.elapsedMs = Time.get_ticks_msec() - started
		reply_ready.emit(reply.duplicate(true))
	return reply


func cancel_current() -> void:
	if _active != null:
		_active.fail("cancelled")


func _exit_tree() -> void:
	cancel_current()
	if _bundle != null:
		_bundle.close()
		_bundle = null


func _local(cue: Dictionary, limit: int, started: int) -> Dictionary:
	var intent: bool = cue.kind == "intent"
	var choice: bool = cue.kind == "choice"
	var routes: Variant = cue.get("options" if intent else "routes")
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
	elif intent:
		reply = Rules.result(cue, matched.item.id, "ok", "intent")
	else:
		reply = Rules.result(cue, matched.item.text, "ok", "intent")
		reply.routeId = matched.item.id
	reply.generationFailure = null if failure.is_empty() else failure
	return reply


func _invoke(provider: Callable, input: Variant, window: int, kind: String) -> Pending:
	var op := Pending.new()
	_active = op
	var started := Time.get_ticks_msec()
	var timer := get_tree().create_timer(window / 1000.0, true, false, true)
	timer.timeout.connect(op.fail.bind("timeout"), CONNECT_ONE_SHOT)
	provider.call(input, op.deliver)
	if not op.ended:
		await op.done
	if op.reason.is_empty() and Time.get_ticks_msec() - started >= window:
		op.reason = "timeout"
	if op.reason in ["timeout", "cancelled"]:
		provider_cancelled.emit(kind)
	return op


func _bridge(cue: Dictionary, limit: int) -> Dictionary:
	var op := Pending.new()
	_active = op
	var http := HTTPRequest.new()
	http.max_redirects = 0
	http.body_size_limit = 8192
	http.timeout = timeout_ms / 1000.0 + 0.5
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
	var url := "http://127.0.0.1:%d/v1/run" % _port
	if http.request(url, headers, HTTPClient.METHOD_POST, JSON.stringify(cue)) != OK:
		op.fail("unavailable")
	if not op.ended:
		# Loopback handshakes should be quick. Do not shorten a connected model's deadline.
		var dial := get_tree().create_timer(0.35, true, false, true)
		dial.timeout.connect(func() -> void:
			if op.ended or not is_instance_valid(http):
				return
			if http.get_http_client_status() in [HTTPClient.STATUS_CONNECTING, HTTPClient.STATUS_RESOLVING, HTTPClient.STATUS_CANT_CONNECT]:
				op.fail("unavailable")
		, CONNECT_ONE_SHOT)
		await op.done
	if op.reason in ["cancelled", "unavailable"]:
		http.cancel_request()
	http.queue_free()
	if op.reason == "cancelled":
		return {}
	if not op.reason.is_empty():
		return Rules.result(cue, cue.fallback, op.reason)
	var reply: Variant = op.value
	if not reply is Dictionary or reply.get("id") != cue.id or reply.get("tier") not in Rules.TIERS:
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if Rules.TIERS.find(reply.tier) > limit:
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if reply.tier == "offline":
		var fallback := Rules.result(cue, cue.fallback, str(reply.get("reason", "offline")))
		fallback.generationFailure = reply.get("generationFailure")
		return fallback
	if reply.get("source") != "model" or reply.get("reason") != "ok":
		return Rules.result(cue, cue.fallback, "invalidOutput")
	if cue.kind in ["choice", "intent"]:
		if Rules.has_id(cue.options, reply.get("choiceId")) and reply.get("text") == null:
			return reply
	elif reply.tier == "intent":
		if cue.get("routes") is Array:
			for route in cue.routes:
				if route.id == reply.get("routeId") and route.text == reply.get("text"):
					return reply
	elif Rules.plain(reply.get("text"), max_output_chars) and reply.get("choiceId") == null:
		return reply
	return Rules.result(cue, cue.fallback, "invalidOutput")
