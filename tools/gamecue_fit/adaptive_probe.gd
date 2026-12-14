extends SceneTree
## Isolated, headless validation. No answer keys or test prompts enter the engine.
var intervals: Array[int] = []
var last_frame := 0


func _initialize() -> void:
	_replay.call_deferred()


func _tick() -> void:
	var now := Time.get_ticks_usec()
	intervals.append(now - last_frame)
	last_frame = now


func _replay() -> void:
	var job: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://job.json"))
	var client := root.get_node("GameCueAI")
	var until := Time.get_ticks_msec() + 60000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < until:
		await process_frame
	if not client.has_specialists():
		quit(6)
		return
	var startup := Time.get_ticks_usec()
	var results := []
	last_frame = startup
	process_frame.connect(_tick)
	for item in job.inputs:
		await process_frame
		var started := Time.get_ticks_usec()
		var answer: Dictionary = await client.specialize(item.request, item.mode, job.budgetMs)
		var wall := Time.get_ticks_usec() - started
		var review: Dictionary = answer.get("review", {})
		var chosen: Variant = answer.get("choiceId") if item.control else answer.get("routeId")
		results.append([chosen, answer.reason, wall, review.get("workerUs", 0), review.get("votes", []).size()])
	await process_frame
	process_frame.disconnect(_tick)
	var output := FileAccess.open("res://results.json", FileAccess.WRITE)
	output.store_string(JSON.stringify({
		"results": results, "startupUs": startup, "framesUs": intervals,
		"engine": Engine.get_version_info().string, "godotPeakStaticBytes": OS.get_static_memory_peak_usage()
	}))
	output.close()
	quit(0)
