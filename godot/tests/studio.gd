extends SceneTree
## Run in Godot 4.8 with --script res://tests/studio.gd. No weights or server required.
const Studio := preload("res://addons/gamecue_ai/studio.gd")
var panel := Studio.new()
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, why: String) -> void:
	checks += 1
	if not ok:
		printerr("FAIL: ", why)
		failures += 1


func _click(key: String) -> void:
	await process_frame
	var button := panel.find_child(key, true, false) as Button
	_check(button.is_visible_in_tree() and not button.disabled, key + " available")
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = button.get_global_rect().get_center()
		event.global_position = event.position
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)
		await process_frame


func _files() -> void:
	var trace_path := panel._save_trace()
	_check(trace_path.begins_with(Studio.OUTPUT + "/") and trace_path.ends_with(".local.json"), "private trace")
	if trace_path.is_empty():
		return
	panel._read_file(trace_path)
	_check(panel.imported and panel.original.target == "blue", "read saved file")
	await _click("Candidate")
	_check(panel.draft.visible and panel.draft.get_ok_button().disabled, "explicit expected outcome")
	panel.expected.select(Studio.ROUTES.find("propose"))
	panel.expected.item_selected.emit(panel.expected.selected)
	_check(panel.draft.get_ok_button().disabled and not panel.target.disabled, "proposal needs an explicit target")
	panel.target.select(1)
	panel.target.item_selected.emit(1)
	_check(not panel.draft.get_ok_button().disabled, "complete expectation")
	var case_path := panel._save_case()
	panel.draft.hide()
	_check(case_path.ends_with(".draft.json"), "candidate path")
	if not case_path.is_empty():
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(case_path))
		_check(data.approved == false and data.expected.target == "red" and data.trace.target == "blue",
				"human expectation is separate from observation")
		panel._read_file(case_path)
		_check(panel.imported and panel.original.target == "blue", "candidate replay reads the observed input")
		DirAccess.remove_absolute(case_path)
	DirAccess.remove_absolute(trace_path)


func _rejects() -> void:
	var snapshot := JSON.stringify(panel.original)
	for malformed in ["[1,2]", "{}", "{", "x".repeat(Studio.LIMIT + 1)]:
		_check(not panel.load_trace_json(malformed), "invalid data rejected")
	for key in ["version", "context", "votes", "operations", "decision", "elapsed_us", "stages", "options", "input"]:
		var trace := panel.original.duplicate(true)
		trace[key] = null
		_check(not panel.load_trace_json(JSON.stringify(trace)), "missing " + key)
	var bad := panel.original.duplicate(true)
	bad.reused_votes = true
	_check(not panel.load_trace_json(JSON.stringify(bad)), "missing replay threshold")
	bad = panel.original.duplicate(true)
	bad.context.targets[0].aliases = [42]
	_check(not panel.load_trace_json(JSON.stringify(bad)), "malformed context")
	bad = panel.original.duplicate(true)
	bad.stages[0].us = -1
	_check(not panel.load_trace_json(JSON.stringify(bad)), "negative timing")
	bad = panel.original.duplicate(true)
	bad.votes = [{"expert": "broken", "target": "red", "score": 1.2}]
	_check(not panel.load_trace_json(JSON.stringify(bad)), "bad vote")
	bad = panel.original.duplicate(true)
	bad.stages[0].result = "[url]plain text[/url]"
	_check(JSON.stringify(panel.original) == snapshot, "failure preserves previous trace")
	_check(panel.load_trace_json(JSON.stringify(bad)) and "[url]" in panel.details.get_parsed_text(), "plain text only")


func _context() -> void:
	var world := Studio.LAB.duplicate(true)
	world.revision = 8
	world.targets[0].id = "saffron"
	world.targets[0].aliases = ["yellow"]
	var trace := panel.runtime.decide("Blue", world)
	_check(panel.load_trace_json(JSON.stringify(trace)) and panel.keep_scene.button_pressed, "adopt scene data")
	panel.prompt.text = "Yellow"
	panel.prompt.text_changed.emit(panel.prompt.text)
	_check(panel.find_child("Save", true, false).disabled, "no stale export after edit")
	panel.inspect()
	_check(panel.original.target == "saffron" and panel.original.context.revision == 8, "new phrase in imported scene")
	panel.keep_scene.button_pressed = false
	panel.replay()
	_check(panel.comparison.target == "saffron", "replay always uses the original scene")
	panel.inspect()
	_check(panel.original.decision != "propose" and panel.original.context.actor == "mei", "back to lab")


func _review() -> void:
	panel.budget.value = 500000
	panel.prompt.text = "Pick the easiest to reach"
	panel.inspect()
	_check(panel.original.decision == "review" and not panel.original.requires_confirmation, "review only")
	var trace := panel.original.duplicate(true)
	var evidence := [{"expert": "one", "score": 0.91, "target": "red", "us": 842},
			{"expert": "two", "score": 0.8, "target": "red", "us": 214}]
	var completed := panel.runtime.finish(trace.ticket, trace.context, evidence, {"one": 0.7, "two": 0.7})
	_check(panel.load_trace_json(JSON.stringify(completed)), "import runtime decision")
	panel.replay()
	_check(panel.comparison.decision == "review" and panel.comparison.votes.is_empty(), "no imported votes by default")
	panel.reuse_votes.button_pressed = true
	panel.replay()
	_check(panel.comparison.reason == "consensus" and panel.comparison.requires_confirmation, "replayed gate")
	_check(panel.comparison.reused_votes and panel.comparison.stages[-2].us == 0, "no model duration credited")
	panel.experimental.button_pressed = true
	_check(panel.comparison.policy == "responsive" and panel.comparison.decision == "review", "compare the same input")
	_check(panel.reuse_votes.disabled and panel.comparison.votes.is_empty(), "no cross-policy votes")
	panel.experimental.button_pressed = false
	_check(not panel.reuse_votes.disabled and not panel.reuse_votes.button_pressed, "switching back needs explicit replay")
	panel.reuse_votes.button_pressed = true
	panel.floor_score.value = 0.9
	panel.replay()
	_check(panel.comparison.decision == "clarify" and panel.comparison.reason == "disagreement", "veto at higher threshold")
	_check(panel.original.decision == "propose" and panel.original.stages[-2].us == 214, "reference immutable")
	panel.experts.button_pressed = false
	panel.replay()
	_check(panel.comparison.reason == "disabled", "experts opt out")
	panel.experts.button_pressed = true
	panel.budget.value = 0
	panel.replay()
	_check(panel.comparison.reason == "budget", "review budget enforced")


func _run() -> void:
	# A headless blank project otherwise starts with a 64 × 64 mouse surface.
	root.content_scale_size = Vector2i(1024, 520)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	panel.zh = false
	root.add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	await process_frame
	await _click("Locale")
	_check(panel.prompt.text == Studio.EXAMPLES[1], "Chinese example")
	await _click("Inspect")
	_check(panel.original.get("target") == "blue" and panel.original.get("requires_confirmation"), "correction preview")
	if failures:
		quit(1)
		return
	await _click("Next")
	_check(panel.stages.get_selected().get_metadata(0) == 1, "advance stage")
	await _click("Back")
	_check(panel.stages.get_selected().get_metadata(0) == 0, "previous stage")
	await _click("Replay")
	_check(panel.comparison.cache_hit and not panel.original.cache_hit, "cold vs warm")
	var names := []
	for stage in panel.stages.get_root().get_children():
		names.append(stage.get_text(0).trim_prefix("Δ  "))
	var expected := ["context", "parse", "cache", "context_check"]
	if FileAccess.file_exists("res://data/turn_model.json"):
		expected.append("speech")
	names.sort()
	expected.sort()
	_check(names == expected, "cache, parse and context stages "+str(names))
	await _click("ResetCache")
	await _click("Replay")
	_check(not panel.comparison.cache_hit, "reset")
	panel.cache.button_pressed = false
	panel.replay()
	_check(not panel.comparison.cache_hit and not panel.comparison.options.cache, "no cache")
	panel.prompt.text = "stop"
	var before := panel.comparison.duplicate(true)
	panel.replay()
	_check(panel.comparison == before, "edited input cannot replace replay")
	await _click("Locale")
	panel.prompt.text = Studio.EXAMPLES[0]
	await _click("Inspect")
	_check(panel.original.target == "blue" and panel.comparison.is_empty(), "English correction")
	_check(not panel.imported, "in-memory record")
	await _files()
	_rejects()
	_context()
	_review()
	panel.queue_free()
	await process_frame
	print("GAMECUE_STUDIO checks=%d failures=%d" % [checks, failures])
	quit(1 if failures else 0)
