extends SceneTree
## This runner is copied into an isolated project. Paths are supplied by the build process.
func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var job: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://job.json"))
	var file := FileAccess.open("res://result.jsonl", FileAccess.WRITE)
	if job.has("model"):
		if ClassDB.class_call_static("GameCueNative", "dispatch", "open_intent", job.model, str(job.threads)) != "ready":
			quit(4)
			return
		var pooling: String = ClassDB.class_call_static("GameCueNative", "dispatch", "pooling")
		# Older adapters return an empty string for unknown commands. Writing
		# that as a number would silently produce invalid JSON for every vector.
		if pooling not in ["1", "2", "3"]:
			printerr("GameCueNative has missing or unsupported pooling. Use the matching native adapter.")
			file.close()
			ClassDB.class_call_static("GameCueNative", "dispatch", "close")
			quit(7)
			return
		for text in job.inputs:
			var started := Time.get_ticks_usec()
			var data: String = ClassDB.class_call_static("GameCueNative", "dispatch", "embed", text)
			var elapsed := Time.get_ticks_usec() - started
			if data.is_empty():
				file.close()
				ClassDB.class_call_static("GameCueNative", "dispatch", "close")
				quit(5)
				return
			file.store_line("[%d,%s,%s]" % [elapsed, data, pooling])
		file.close()
		ClassDB.class_call_static("GameCueNative", "dispatch", "close")
		quit(0)
		return
	var client := root.get_node("GameCueAI")
	var until := Time.get_ticks_msec() + 60000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < until:
		await process_frame
	if not client.has_specialists():
		quit(6)
		return
	client.min_similarity = 0.55
	client.min_margin = 0.05
	for item in job.inputs:
		var started := Time.get_ticks_usec()
		var reply: Dictionary
		if item.mode in ["baseline", "guarded"]:
			if item.kind == "control":
				if item.mode == "guarded" and client._bundle.specialists.blocked(item.request):
					reply = {"reason": "halted", "choiceId": item.request.fallback}
				else:
					reply = await client.decide_control(item.request, "intent")
			else:
				client.min_similarity = 0.60
				client.min_margin = 0.10
				reply = await client.run_cue(item.request, "intent")
				client.min_similarity = 0.55
				client.min_margin = 0.05
		else:
			reply = await client.specialize(item.request, item.mode, int(job.budgetMs))
		reply.wallUs = Time.get_ticks_usec() - started
		file.store_line(JSON.stringify(reply))
		# A rejected call can finish synchronously. Record it once, then yield
		# before the next case so the batch doesn't spin through an entire
		# corpus while one timed-out worker drains. Never retry or alter wallUs.
		if reply.get("reason") == "busy" and job.get("yieldAfterBusy", false):
			await process_frame
	file.close()
	quit(0)
