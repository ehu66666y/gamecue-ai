extends SceneTree
## Run via tests/review_transport.py with its temporary isolated project.

const Client := preload("res://addons/gamecue_ai/review_client.gd")
var _checks := 0
var _failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		printerr("FAIL: " + label)


func _request(revision: int, deadline := 3000) -> Dictionary:
	return {
		"id": Crypto.new().generate_random_bytes(16).hex_encode(),
		"revision": revision, "text": "找一把 \"雨伞\" \\ 🔎", "lang": "zh-Hans", "deadlineMs": deadline,
		"choices": [{"id": "c2", "label": "窗边 🔎", "kind": "inspect", "rank": 1},
			{"id": "c1", "label": "Bring \"umbrella\" \\", "kind": "bring", "rank": 2}]
	}


func _clear_request(payload: Dictionary) -> void:
	payload.clear()


func _while_busy(client: Client) -> void:
	var reply := await client.review(_request(0))
	_check(reply.reason == "limit", "concurrent review")


func _run() -> void:
	var port := int(OS.get_environment("GAMECUE_TRANSPORT_PORT"))
	var token := OS.get_environment("GAMECUE_TRANSPORT_TOKEN")
	var real := int(OS.get_environment("GAMECUE_TRANSPORT_BROKER_PORT"))
	var client := Client.new()
	root.add_child(client)
	var reply := await client.review(_request(0))
	_check(reply.reason == "unavailable", "offline by default")
	_check(not client.configure(0, token), "port 0")
	_check(not client.configure(65536, token), "port 65536")
	_check(not client.configure(port, token + "\r\nX: 1"), "malformed capability")
	_check(not client.configure(port, "A" + token.substr(1)), "uppercase capability")
	_check(not client.configure(port, "a".repeat(64)), "weak capability")
	_check(client.configure(real, OS.get_environment("GAMECUE_TRANSPORT_BROKER_TOKEN")), "disabled broker config")
	var request := _request(2147483647)
	request.text = "🔎".repeat(512)
	request.choices = []
	var kinds := ["bring", "visit", "light", "dialogue", "inspect", "follow", "gesture", "custom"]
	for i in kinds.size():
		request.choices.append({"id": "c" + str(i + 1), "label": "🔎".repeat(60), "kind": kinds[i], "rank": 8 - i})
	reply = await client.review(request)
	_check(reply.source == "local" and reply.decision == "abstain" and reply.reason == "disabled" \
			and reply.id == request.id and reply.revision == 2147483647 and not reply.has("choiceId"), "disabled broker")
	_check(client.configure(real, token), "wrong capability format")
	reply = await client.review(_request(0))
	_check(reply.reason == "unavailable", "401")
	_check(client.configure(port, token), "fixture config")
	_check(not client.configure(port, ""), "reject reconfiguration")
	reply = await client.review(_request(0))
	_check(reply.reason == "unavailable", "clear old capability")
	_check(client.configure(port, token), "fixture reconfiguration")

	for bad in [{"revision": -1}, {"revision": 1.0}, {"revision": 2147483648}, {"deadlineMs": 0},
			{"deadlineMs": 10001}, {"text": "a\nb"}, {"text": "\u3000"}, {"text": "\u2067a"},
			{"text": "a".repeat(1023) + "🔎"}, {"lang": "zh--Hans"}, {"lang": "abcd12345"},
			{"id": "A".repeat(32)}, {"actorHash": "x"}, {"unexpected": true},
			{"choices": []}, {"choices": [null]}, {"choices": {}}]:
		request = _request(0)
		request.merge(bad, true)
		reply = await client.review(request)
		_check(reply.source == "local" and reply.decision == "abstain" and reply.reason == "invalid", "bad request")
	for bad in [{"id": "c1"}, {"id": "c3"}, {"label": "a".repeat(121)}, {"kind": "run"},
			{"rank": 1.0}, {"rank": 2}, {"rank": -1}, {"target": "private"}]:
		request = _request(0)
		request.choices[0].merge(bad, true)
		reply = await client.review(request)
		_check(reply.reason == "invalid", "bad choice")

	var revision := 0
	for row in OS.get_environment("GAMECUE_TRANSPORT_CASES").split(","):
		var expected := row.split("|")
		revision += 1
		request = _request(revision)
		var id: String = request.id
		_clear_request.call_deferred(request)
		reply = await client.review(request)
		_check(reply.id == id and reply.revision == revision and reply.decision == expected[1] \
				and reply.get("choiceId", "") == expected[2] and reply.source == expected[3] \
				and reply.reason == expected[4], expected[0])

	paused = true
	Engine.time_scale = 0.0
	for i in [9000, 9001]:
		var start := Time.get_ticks_msec()
		reply = await client.review(_request(i, 250))
		_check(reply.reason == "timeout" and Time.get_ticks_msec() - start < 1500, "monotonic timeout")
	var start := Time.get_ticks_msec()
	_while_busy.call_deferred(client)
	create_timer(0.25, true, false, true).timeout.connect(client.cancel)
	reply = await client.review(_request(9002))
	_check(reply.reason == "cancelled" and Time.get_ticks_msec() - start < 1500, "cancel")
	paused = false
	Engine.time_scale = 1.0
	reply = await client.review(_request(9003))
	_check(reply.decision == "preview", "reuse after cancellation")
	create_timer(0.25).timeout.connect(root.remove_child.bind(client))
	reply = await client.review(_request(9004))
	_check(reply.reason == "cancelled", "tree exit")
	await process_frame
	root.add_child(client)
	reply = await client.review(_request(0))
	_check(reply.reason == "unavailable", "clear capability on exit")
	client.queue_free()
	await process_frame
	print("GAMECUE_REVIEW_TRANSPORT checks=%d failures=%d" % [_checks, _failures])
	quit(0 if _failures == 0 else 1)
