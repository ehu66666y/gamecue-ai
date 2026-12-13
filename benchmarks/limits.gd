extends SceneTree
## The resource cap is applied to the entire process before startup. No answers come into Godot.


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var ai := root.get_node("GameCueAI")
	var started := Time.get_ticks_usec()
	while ai.bundle_status.state == "warming" and Time.get_ticks_usec() - started < 90000000:
		await process_frame
	if not ai.has_specialists():
		quit(2)
		return
	print("READY " + str(Time.get_ticks_usec() - started))
	var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()
	var jobs: Array = JSON.parse_string(FileAccess.get_file_as_string("res://limits.json"))
	var file := FileAccess.open("res://observations.jsonl", FileAccess.WRITE)
	for req: Dictionary in jobs:
		policy.clear()
		await process_frame
		var origin := Time.get_ticks_usec()
		for trial in 2:
			if trial == 1 and req.has("actorId"):
				req.revision += 1
			var start := Time.get_ticks_usec()
			var frame := Engine.get_process_frames()
			var reply: Dictionary = await policy.suggest(ai, req, "fast", 34)
			var wall := Time.get_ticks_usec() - start
			if reply.is_empty() or reply.id != req.id:
				quit(3)
				return
			if req.has("actorId") and (reply.revision != req.revision or
					reply.requiresConfirmation != (reply.action not in ["stop", "idle"])):
				quit(4)
				return
			file.store_line(JSON.stringify({"actual": reply.get("choiceId") if req.has("actorId") else reply.routeId,
				"reason": reply.reason, "workerUs": reply.get("review", {}).get("workerUs", 0),
				"frames": Engine.get_process_frames() - frame, "cached": reply.get("cached", false),
				"wallUs": wall, "trial": trial, "sinceStartUs": Time.get_ticks_usec() - origin}))
	file.close()
	quit(0)
