extends Node
## Explicit release self-check. Exercise the real input handler and renderer.
## No direct calls into pose, receipt, save, model or scene transition code.

var scene
var stage := ""
var report := {"checks": [], "failures": [], "frames": []}
var started := 0


func _ready() -> void:
	scene = get_parent()
	stage = OS.get_environment("GAMECUE_CHIME_STAGE")
	var expected := OS.get_environment("GAMECUE_CHIME_USER")
	var actual := OS.get_user_data_dir().replace("\\", "/").simplify_path()
	if (stage not in ["play", "resume", "path"] or expected.is_empty()
			or actual.to_lower() != expected.replace("\\", "/").simplify_path().to_lower()
			or not FileAccess.file_exists("user://isolated-check.txt")
			or FileAccess.get_file_as_string("user://isolated-check.txt") != "third-chime-test\n"):
		get_tree().quit(2)
		return
	started = Time.get_ticks_msec()
	_run.call_deferred()


func _check(value: bool, label: String) -> void:
	if value:
		report.checks.append(label)
	else:
		report.failures.append(label)
		print("CHIME CHECK FAILED ", label)


func _key(key: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = pressed
		Input.parse_input_event(event)
		await get_tree().process_frame


func _click(page_position: Vector2) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = scene.sheet.position + page_position * scene.sheet.scale
		event.global_position = event.position
		event.pressed = pressed
		Input.parse_input_event(event)
		await get_tree().process_frame


func _frame(name: String) -> void:
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		_check(false, "frame " + name)
		return
	var paper := image.get_pixel(image.get_width() * 5 / 6, image.get_height() / 3)
	var wall := image.get_pixel(image.get_width() / 12, image.get_height() / 3)
	_check(image.get_width() >= 960 and image.get_height() >= 540
			and paper.v > 0.3 and absf(wall.v - paper.v) > 0.1, "render " + name)
	_check(image.save_png("user://" + name + ".png") == OK, "capture " + name)
	report.frames.append({"name": name, "width": image.get_width(), "height": image.get_height(),
		"line": scene.current, "phase": scene.phase, "finger": scene.actor.weight,
		"nod": scene.actor.nod_weight, "history": scene.cues.played,
		"clock_ms": scene._now, "revision": scene.revision})


func _wait_vote() -> void:
	var until := Time.get_ticks_msec() + 4100
	while scene.phase in ["waiting", "prepared", "playing"] and Time.get_ticks_msec() < until:
		await get_tree().process_frame


func _review(snapshot: String = "review") -> void:
	var until := Time.get_ticks_msec() + 20000
	while not scene.worker.ready and scene.provider_error == "" and Time.get_ticks_msec() < until:
		await get_tree().process_frame
	_check(scene.worker.ready and scene.live_story and scene.provider_error == "", "CPU warmed")
	report.provider_error = scene.provider_error
	if not scene.worker.ready:
		return
	report.cpu_ready_ms = Time.get_ticks_msec() - started
	await _key(KEY_1)
	_check(scene.talking and scene.requests == 1 and scene.cues.played.is_empty(), "speech before decision")
	await _key(KEY_ESCAPE)
	_check(not scene.talking and not scene.worker.busy and scene.cues.played.is_empty(), "cancel CPU offer")
	await get_tree().create_timer(0.75).timeout
	until = Time.get_ticks_msec() + 3000
	while not scene.worker.ready and Time.get_ticks_msec() < until:
		await get_tree().process_frame
	_check(scene.worker.ready, "CPU drained after cancel")
	await _key(KEY_4)
	await _wait_vote()
	report.vote = scene.cues.review_choice
	report.vote_state = scene.phase
	report.requests = scene.requests
	_check(scene.requests == 2 and ((scene.cues.review_choice == 0 and scene.phase == "still"
			and scene.cues.played == ["none"]) or (scene.cues.review_choice == 1 and scene.phase == "visible"
			and scene.cues.played == ["small_nod"])), "canonical CPU vote and rendered outcome")
	await _frame(snapshot)
	var last: Array = scene.cues.played
	await _key(KEY_F2)
	_check(not scene.live_story and scene.cues.played == last and not scene.talking, "change mode with history")
	await _key(KEY_R)


func _play() -> void:
	_check(scene.current == -1 and scene.cues.played.is_empty() and not FileAccess.file_exists("user://ling.gchs"),
		"fresh isolated save")
	await _frame("opening")
	await _key(KEY_M)
	_check(not scene.chinese_ui, "English")
	await _frame("english")
	await _key(KEY_M)
	_check(scene.chinese_ui, "Chinese")
	if scene.has_reviewer:
		await _review()
		if not report.failures.is_empty():
			return
	else:
		_check(not scene.worker.ready and not scene.worker.busy and not scene.live_story, "no CPU worker")
		await _key(KEY_F2)
		_check(not scene.live_story, "local edition stays local")
	await _key(KEY_SPACE)
	_check(scene.talking and scene.current == 0 and scene.phase == "prepared", "space starts first line")
	await _key(KEY_ESCAPE)
	_check(scene.phase == "stopped" and not scene.talking and scene.cues.played.is_empty()
		and scene.actor.weight == 0, "cancel before accent")
	await _key(KEY_H)
	await _key(KEY_1)
	_check(scene.hand_busy and scene.talking and scene.phase == "blocked"
		and scene.cues.played.is_empty(), "occupied hand blocks lift")
	await _key(KEY_ESCAPE)
	await get_tree().create_timer(0.65).timeout
	await _key(KEY_4)
	await _wait_vote()
	_check(scene.phase == "visible" and scene.cues.played == ["small_nod"] and scene.actor.nod_weight > 0
		and scene.actor.weight == 0 and scene._shown == scene._drawn, "rendered nod with occupied hand")
	await get_tree().create_timer(0.10).timeout
	await _frame("nod")
	await _key(KEY_ESCAPE)
	await _click(Vector2(1208, 756))
	_check(not scene.hand_busy, "click to free hand")
	await get_tree().create_timer(1.90).timeout
	await _key(KEY_1)
	await _wait_vote()
	_check(scene.phase == "visible" and scene.accepted == "index_raise" and scene.actor.weight > 0
		and scene.actor.nod_weight == 0 and scene._shown == scene._drawn
		and scene.cues.played == ["small_nod", "index_raise"], "rendered lift")
	await get_tree().create_timer(0.13).timeout
	await _frame("lift")
	await _key(KEY_H)
	_check(scene.phase == "blocked" and scene.talking and scene.actor.weight == 0
		and scene.actor.nod_weight == 0 and scene.cues.played.size() == 2, "revoke while visible")
	_check(not scene.worker.busy and scene.requests == 0, "local play makes no requests")
	if scene.has_reviewer:
		await _key(KEY_F2)
		_check(scene.live_story and scene.cues.played == ["small_nod", "index_raise"],
			"return to CPU with visible history")
	await _key(KEY_S)
	_check(scene.notice == "saved" and scene.checkpoint == 1 and FileAccess.file_exists("user://ling.gchs")
		and not FileAccess.file_exists("user://ling.gchs.part"), "atomic save")
	await _key(KEY_R)
	_check(scene.current == -1 and scene.cues.played.is_empty() and FileAccess.file_exists("user://ling.gchs"),
		"clear preserves save")


func _resume() -> void:
	_check(scene.current == -1 and scene.cues.played.is_empty(), "second process starts at rest")
	await _key(KEY_L)
	_check(scene.current == 0 and scene.notice == "loaded" and scene.checkpoint == 1
		and scene.cues.played == ["small_nod", "index_raise"], "read previous process save")
	_check(scene.actor.weight == 0 and scene.actor.nod_weight == 0 and not scene.talking
		and scene.requests == 0, "no replay after load")
	await _frame("resume")


func _path_check() -> void:
	# Exercise the actual decision and interrupted request after relocating the entire game.
	var until := Time.get_ticks_msec() + 20000
	while not scene.worker.ready and scene.provider_error == "" and Time.get_ticks_msec() < until:
		await get_tree().process_frame
	report.provider_error = scene.provider_error
	_check(scene.has_reviewer and scene.live_story and (scene.worker.ready or scene.provider_error == "path"),
		"non-ASCII installation is ready or reports path")
	if not scene.worker.ready:
		await _key(KEY_1)
		_check(scene.talking and scene.requests == 0 and scene.phase == "unavailable",
			"speech continues without automatic approval")
		await _frame("path-cn")
		await _key(KEY_M)
		await _frame("path-en")
		await _key(KEY_M)
		await _key(KEY_F2)
	else:
		await _review("path-review")
		if not report.failures.is_empty():
			return
	_check(not scene.live_story and not scene.talking, "explicit switch to local mode")
	await _key(KEY_1)
	await _wait_vote()
	_check(scene.phase == "visible" and scene.cues.played == ["index_raise"] and scene.requests == 0,
		"local motion in non-ASCII installation")
	await get_tree().create_timer(0.13).timeout
	await _frame("path-local")


func _run() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	report.engine = Engine.get_version_info().string
	report.version = ProjectSettings.get_setting("application/config/version", "")
	report.stage = stage
	report.display = DisplayServer.get_name()
	report.edition = "Story" if scene.has_reviewer else "Local"
	_check(not OS.has_feature("editor") and not OS.is_debug_build() and report.display == "Windows",
		"release player with native display")
	_check(scene.cues.is_ready() and scene.is_visible_in_tree(), "profile and scene")
	if report.failures.is_empty():
		if stage == "play":
			await _play()
		elif stage == "path":
			await _path_check()
		else:
			await _resume()
	report.duration_ms = Time.get_ticks_msec() - started
	var file := FileAccess.open("user://" + stage + ".json", FileAccess.WRITE)
	if file == null:
		get_tree().quit(2)
		return
	file.store_string(JSON.stringify(report, "\t"))
	file.close()
	get_tree().quit(0 if report.failures.is_empty() else 1)
