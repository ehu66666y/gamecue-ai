class_name GameAI
extends Node

## Desktop / native Godot 4 client. Put this node in the scene before calling run_cue().
@export_range(1, 65535) var port: int = 19771
@export var timeout_seconds: float = 3.0
var bearer_token: String = ""
var _busy := false


func run_cue(cue: Dictionary) -> Dictionary:
	var snapshot := cue.duplicate(true)
	if _busy:
		return _fallback(snapshot, "busy")
	_busy = true
	var http := HTTPRequest.new()
	http.timeout = timeout_seconds
	http.body_size_limit = 8192
	http.max_redirects = 0
	add_child(http)
	var headers := PackedStringArray(["Content-Type: application/json"])
	if not bearer_token.is_empty():
		headers.append("Authorization: Bearer " + bearer_token)
	var url := "http://127.0.0.1:%d/v1/run" % port
	var error := http.request(url, headers, HTTPClient.METHOD_POST, JSON.stringify(snapshot))
	if error != OK:
		http.queue_free()
		_busy = false
		return _fallback(snapshot, "unavailable")
	var response: Array = await http.request_completed
	http.queue_free()
	_busy = false
	if response[0] != HTTPRequest.RESULT_SUCCESS or response[1] != 200:
		return _fallback(snapshot, "unavailable")
	var reply: Variant = JSON.parse_string(response[3].get_string_from_utf8())
	if reply is Dictionary and reply.get("id") == snapshot.id:
		if snapshot.kind in ["choice", "intent"]:
			for option in snapshot.options:
				if option.id == reply.get("choiceId"):
					return reply
		elif reply.get("text") is String and not reply.text.is_empty() and reply.text.length() <= 384:
			return reply
	return _fallback(snapshot, "invalidOutput")


func _fallback(cue: Dictionary, reason: String) -> Dictionary:
	var choice: bool = cue.kind in ["choice", "intent"]
	return {
		"id": cue.id,
		"text": null if choice else cue.fallback,
		"choiceId": cue.fallback if choice else null,
		"source": "fallback",
		"tier": "offline",
		"reason": reason,
		"elapsedMs": 0
	}
