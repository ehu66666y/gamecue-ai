extends SceneTree

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var client := root.get_node("GameCueAI")
	var deadline := Time.get_ticks_msec() + 60000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < deadline:
		await process_frame
	if not client.has_specialists():
		quit(2)
		return
	var req: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://case.json"))
	req.input = "Walk toward the ferry"
	var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()
	for i in range(40):
		policy.clear()
		for j in 6:
			await process_frame
			var budget: int = [1, 8, 16, 34][(i + j) % 4]
			req.revision += 1
			var started := Time.get_ticks_usec()
			var tick := Engine.get_process_frames()
			var answer: Dictionary
			var test := str(budget)
			if j < 4:
				answer = await client.specialize(req, "fast", budget)
			else:
				test = "adaptive" if j == 4 else "repeat"
				answer = await policy.suggest(client, req)
				budget = int(answer.budgetMs)
			var elapsed := Time.get_ticks_usec() - started
			var frames := Engine.get_process_frames() - tick
			if answer.get("revision") != req.revision:
				quit(3)
				return
			print("FRAME " + JSON.stringify({"trial": i + 1, "budgetMs": budget, "wallUs": elapsed,
				"actual": answer.choiceId, "reason": answer.reason, "frames": frames,
				"test": test, "cached": answer.get("cached", false)}))
	quit(0)
