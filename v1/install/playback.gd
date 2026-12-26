extends SceneTree
## Exercise the actual packaged CPU provider from a blank game, without any bridge.

const Client := preload("res://addons/gamecue_ai/client.gd")
var fault := false


func _initialize() -> void:
	create_timer(38.0).timeout.connect(func() -> void: quit(3))
	call_deferred("_play")


func _expect(condition: bool, label: String) -> void:
	if not condition:
		fault = true
		push_error(label)


func _load_json(name: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string("res://" + name + ".json"))


func _play() -> void:
	var start := Time.get_ticks_usec()
	var client := Client.new()
	client.tier = "intent"
	root.add_child(client)
	while client.bundle_status.state == "warming" and Time.get_ticks_usec() - start < 20000000:
		await process_frame
	var status := client.bundle_status.duplicate(true)
	var load_us := Time.get_ticks_usec() - start
	print("GCLOAD ", JSON.stringify({"status": status, "us": load_us}))
	_expect(client.has_specialists() and status.tier == "intent", "model not ready")
	if not fault:
		var tables := {"zh-CN": _load_json("desk").cues[0], "en": _load_json("desk.en").cues[0]}
		# A one-millisecond budget is smaller than the cold plan's minimum cost.
		var short: Dictionary = await client.specialize(tables.en, "fast", 1)
		_expect(short.get("reason") == "budget" and short.get("text") == tables.en.fallback
				and not short.review.has("workerUs"), "budget must skip native work")
		var changed: Dictionary = tables.en.duplicate(true)
		changed.routes[0].text = "out of date"
		var drift: Dictionary = await client.specialize(changed, "fast", 1000)
		_expect(drift.get("reason") != "ok" and drift.get("text") == changed.fallback
				and not drift.review.has("workerUs"), "changed scene must not use the old profile")
		for row: Dictionary in _load_json("validation"):
			var request: Dictionary = tables[row.language].duplicate(true)
			request.input = row.input
			var reply: Dictionary = await client.specialize(request, "fast", 1000)
			var review: Dictionary = reply.get("review", {})
			var route: String = reply.routeId if reply.get("routeId") is String else "unknown"
			var spoken: String = request.fallback
			for choice: Dictionary in request.routes:
				if choice.id == route:
					spoken = choice.text
			_expect(reply.get("text") == spoken and review.get("workerUs", 0) > 0,
					"missing native vote or mismatched dialogue")
			_expect(reply.get("reason", "") in ["ok", "lowConfidence"] and
					(reply.reason == "ok") == (route != "unknown"), "unexpected route")
			print("GCSTEP ", JSON.stringify({"id": row.id, "route": route, "reason": reply.get("reason"),
					"workerUs": review.get("workerUs"), "elapsedMs": reply.get("elapsedMs")}))
	client.queue_free()
	await process_frame
	await process_frame
	quit(1 if fault else 0)
