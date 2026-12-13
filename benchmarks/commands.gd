extends SceneTree

func _initialize() -> void:
	_run.call_deferred()


func _load_json(path: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string("res://" + path + ".json"))


func _run() -> void:
	var client := root.get_node("GameCueAI")
	preload("res://demo/guide.gd").configure_matching(client)
	var started := Time.get_ticks_msec()
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() - started < 90000:
		await process_frame
	if client.bundle_status.tier != "intent":
		quit(2)
		return
	var fresh: Array = _load_json("commands")
	var holdout: Array = _load_json("holdout")
	for language in ["zh-CN", "en"]:
		var suffix := ".en" if language == "en" else ""
		var request: Dictionary = _load_json("data/edge/control" + suffix)
		var suite: Dictionary = _load_json("data/edge/checks" + suffix)
		for group in ["regression", "additional", "holdout"]:
			var cases: Array = {"regression": suite.cases, "additional": fresh, "holdout": holdout}[group]
			for sample in cases:
				if sample.get("language", language) != language:
					continue
				for enabled in [false, true]:
					var query := request.duplicate(true)
					query.input = sample.input
					if not enabled:
						query.erase("haltOn")
					var reply: Dictionary = await client.decide_control(query, "intent")
					if reply.get("reason") not in ["ok", "halted", "lowConfidence"]:
						quit(3)
						return
					var row := {"suite": group, "language": language, "case_id": sample.id,
						"guard": int(enabled), "expected": sample.expected, "actual": reply.choiceId,
						"reason": reply.reason, "elapsed_ms": reply.elapsedMs}
					print("GAMECUE_SAMPLE " + JSON.stringify(row))
	quit(0)
