class_name GameCueReviewClient
extends Node
## One optional review at a time on a trusted native host. The node never starts a broker.
## Configure at runtime. Do not put credentials in exports, project settings or game saves.

const Wire := preload("res://addons/gamecue_ai/review_wire.gd")

var _port := 0
var _token := ""
var _active: Pending


class Pending extends RefCounted:
	signal done
	var http: HTTPRequest
	var id: String
	var revision: int
	var count: int
	var deadline: int
	var reply := {}

	func abstain(reason: String) -> Dictionary:
		return {"id": id, "revision": revision, "decision": "abstain", "source": "local", "reason": reason}


func configure(port: int, token: String) -> bool:
	var valid := not Engine.is_editor_hint() and not OS.has_feature("web") \
			and port > 0 and port <= 65535 and Wire.valid_token(token)
	_port = port if valid else 0
	_token = token if valid else ""
	cancel()
	return valid


func _exit_tree() -> void:
	_port = 0
	_token = ""
	cancel()


func cancel() -> void:
	if _active != null:
		_finish(_active, _active.abstain("cancelled"))


## Share a client without one actor cancelling the next actor's job.
func cancel_request(id: String) -> void:
	if _active != null and _active.id == id:
		cancel()


func review(payload: Dictionary) -> Dictionary:
	var started := Time.get_ticks_usec()
	var op := Pending.new()
	if not Wire.valid_request(payload):
		return op.abstain("invalid")
	# Snapshot the echo fields and serialize before yielding. Never retain a mutable caller dictionary.
	op.id = payload.id
	op.revision = payload.revision
	op.count = payload.choices.size()
	op.deadline = started + payload.deadlineMs * 1000
	if not is_inside_tree() or _port == 0 or is_queued_for_deletion():
		return op.abstain("unavailable")
	if _active != null:
		return op.abstain("limit")
	var body := JSON.stringify(payload).to_utf8_buffer()
	if body.size() > Wire.MAX_REQUEST:
		return op.abstain("invalid")
	var host := "127.0.0.1:%d" % _port
	var headers := PackedStringArray(["Host: " + host, "Content-Type: application/json; charset=utf-8",
			"Authorization: Bearer " + _token, "Connection: close"])
	var http := HTTPRequest.new()
	http.process_mode = Node.PROCESS_MODE_ALWAYS
	http.max_redirects = 0
	http.accept_gzip = false
	http.body_size_limit = Wire.MAX_REPLY
	http.download_chunk_size = Wire.MAX_REPLY
	http.request_completed.connect(_completed.bind(op), CONNECT_ONE_SHOT)
	op.http = http
	_active = op
	add_child(http)
	if _active == op:
		_watch_deadline(op)
	if _active == op and http.request_raw("http://" + host + "/v1/review", headers, HTTPClient.METHOD_POST, body) != OK:
		_finish(op, op.abstain("unavailable"))
	if _active == op:
		await op.done
	return op.reply


func _watch_deadline(op: Pending) -> void:
	if _active != op:
		return
	var left := op.deadline - Time.get_ticks_usec()
	if left <= 0:
		_finish(op, op.abstain("timeout"))
	else:
		# SceneTree can debit the current frame immediately. Check the monotonic deadline again.
		var timer := get_tree().create_timer(left / 1000000.0, true, false, true)
		timer.timeout.connect(_watch_deadline.bind(op), CONNECT_ONE_SHOT)


func _completed(result: int, code: int, headers: PackedStringArray, body: PackedByteArray, op: Pending) -> void:
	if _active != op:
		return
	var answer := {}
	if result == HTTPRequest.RESULT_BODY_SIZE_LIMIT_EXCEEDED:
		answer = op.abstain("invalid")
	elif result != HTTPRequest.RESULT_SUCCESS or code != 200:
		answer = op.abstain("unavailable")
	elif Wire.json_headers(headers):
		answer = Wire.decode(body, op.id, op.revision, op.count)
	if Time.get_ticks_usec() >= op.deadline:
		answer = op.abstain("timeout")
	_finish(op, op.abstain("invalid") if answer.is_empty() else answer)


func _finish(op: Pending, answer: Dictionary) -> void:
	if _active != op:
		return
	_active = null
	op.http.cancel_request()
	op.http.queue_free()
	op.reply = answer
	op.done.emit()
