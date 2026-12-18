extends SceneTree
## This test is copied only to a disposable project. Never run it against a player's saves.

const Scene := preload("res://samples/chime.tscn")
const Chime := preload("res://samples/chime.gd")
const Ledger := preload("res://samples/chime_ledger.gd")
const SLOT := Chime.Slot.SLOT
var app: Chime
var checks := 0
var failed := false
var gui := false
var lines := []
var screens := []


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, description: String) -> void:
	checks += 1
	if not ok and not failed:
		failed = true
		push_error(description + " at check %d" % checks)
		quit(1)


func _key(key: Key) -> void:
	for pressed in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = pressed
		root.push_input(event, true)


func _click(point: Vector2) -> void:
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = app.sheet.position + point * app.sheet.scale
		event.global_position = event.position
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		root.push_input(event, true)
	var move := InputEventMouseMotion.new()
	move.position = Vector2.ONE
	root.push_input(move, true)


func _capture(name: String) -> void:
	if not gui:
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	_check(img != null and img.save_png("res://" + name + ".png") == OK, "render " + name)
	# Check Ling's actual raised hand against the blue window, independently of her signals.
	var skin := 0
	var scale := img.get_width() / 1440.0
	for x in range(215, 385, 3):
		for y in range(270, 450, 3):
			var c := img.get_pixel(roundi(x * scale), roundi(y * scale))
			if c.r > 0.95 and c.g > 0.69 and c.g < 0.85 and c.b > 0.46 and c.b < 0.68:
				skin += 1
	_check(skin >= 30 if app.accepted == "index_raise" else skin < 10, "hand pixels " + name)
	screens.append({"file":name + ".png", "hand_samples":skin})


func _ready_worker() -> void:
	var until := Time.get_ticks_msec() + 17000
	while not app.worker.ready and app.provider_error.is_empty() and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.worker.ready and app.provider_error.is_empty(), "worker " + app.provider_error)


func _open() -> void:
	app = Scene.instantiate()
	root.add_child(app)
	await process_frame
	await _ready_worker()
	_check(app.cues.is_ready() and app.cues.played.is_empty() and app.current == -1, "fresh scene")
	await process_frame


func _advance() -> void:
	# Simulate two idle seconds. No pulse is running and no worker deadline is stretched.
	_key(KEY_ESCAPE)
	app._clock += 2.0
	await process_frame
	await process_frame
	await _ready_worker()


func _interruptions() -> void:
	_key(KEY_1)
	var old_revision := app.revision
	_check(app.talking and app._ticket != null and app.phase == "waiting", "request")
	_key(KEY_2)
	_check(app.revision > old_revision and app.current == 1 and app.phase == "no_candidate", "replace line")
	app._pose_submitted(old_revision, 0.7)
	_check(app._shown == -1 and app.cues.played.is_empty(), "stale draw callback")
	await _advance()
	_key(KEY_1)
	_key(KEY_ESCAPE)
	_check(not app.talking and app.actor.weight == 0 and app.cues.played.is_empty(), "immediate stop")
	await _advance()
	_key(KEY_1)
	app.actor.hide()
	_check(not app.talking and app.phase == "stopped" and app.cues.played.is_empty(), "hidden actor")
	app.actor.show()
	await _advance()
	_key(KEY_1)
	app.actor.self_modulate.a = 0
	await process_frame
	await process_frame
	_check(not app.talking and app.cues.played.is_empty(), "transparent actor")
	app.actor.self_modulate.a = 1
	await _advance()
	_key(KEY_1)
	app._clock += 2.55
	await process_frame
	await process_frame
	_check(app.phase == "late" and app.actor.weight == 0 and app.cues.played.is_empty(), "expired advice")
	await _advance()
	if not app.live_story:
		_key(KEY_1)
		var until := Time.get_ticks_msec() + 2500
		while app.phase in ["waiting", "prepared"] and Time.get_ticks_msec() < until:
			await process_frame
		_check(app.phase == "playing" and app.actor.weight == 0, "accepted before first contribution")
		_key(KEY_ESCAPE)
		await _advance()
		_check(app.cues.played.is_empty(), "stop before first draw")
	_key(KEY_R)


func _line(i: int, expected: String, name: String) -> void:
	var old := app.cues.played
	var calls := app.requests
	if i == 0:
		_click(Ledger.row(i).get_center())
	else:
		_key(KEY_SPACE)
	_check(app.current == i and app.talking, "dialogue must start on input")
	var frames := 0
	if expected == "skip":
		_check(app.phase == "no_candidate" and app._ticket == null and app.requests == calls, "skip locally")
	else:
		_check(app.phase == "waiting" and app.requests == calls + 1, "one story request")
		var until := Time.get_ticks_msec() + 3500
		var first_motion := -1
		while app.talking and Time.get_ticks_msec() < until:
			await process_frame
			frames += 1
			if app.phase == "playing" and first_motion < 0:
				first_motion = app.age_ms
			if app.phase == "visible" and app.age_ms - first_motion >= 195:
				break
			if app.phase not in ["waiting", "prepared", "playing", "visible"]:
				break
		_check(frames > 1, "frames advance while waiting")
		if gui:
			_check(app.phase in ["visible", "still"] and app.cues.played.size() == old.size() + 1,
				"require a rendered contribution or witnessed zero, got " + app.phase)
			var id := "none" if app.phase == "still" else app.accepted
			_check(app.cues.played.back() == id and (app.live_story or id == expected), "wrong receipt " + id)
			if id == "index_raise":
				_check(app.actor.weight > 0.024 and app.actor.nod_weight == 0, "hand only")
			elif id == "small_nod":
				_check(app.actor.nod_weight > 0.024 and app.actor.weight == 0, "nod only")
			else:
				_check(app.peak == 0.0, "veto cannot move a limb")
		else:
			_check(app.phase in ["still", "unseen"] and app.cues.played == old, "no headless receipts")
			if not app.live_story:
				_check((app.peak == 0) == (expected == "none"), "unexpected simulated motion")
	if expected == "skip":
		_check(app.cues.played == old and app.peak == 0.0, "skip is not a receipt")
	lines.append({"line":i + 1, "phase":app.phase, "visible":app.accepted, "sample_peak":app.peak,
		"waiting_and_motion_frames":frames, "receipts":app.cues.played})
	await _capture(name)


func _restore() -> void:
	var previous := app.cues.played
	_click(Ledger.BUTTONS.stop.get_center())
	_check(not app.talking and app.actor.weight == 0 and app.actor.nod_weight == 0, "stop during pose")
	await process_frame
	_check(app.cues.played == previous and app.actor.weight == 0, "no second receipt")
	_key(KEY_S)
	_check(app.notice == "saved" and app.checkpoint == 1, "first save")
	_click(Ledger.BUTTONS.save.get_center())
	_check(app.notice == "saved" and app.checkpoint == 2, "replace valid save")
	var raw := FileAccess.get_file_as_string(SLOT)
	_check("CHIME1|2|0\nGCHS1|2|" in raw and "GCM1|lantern_lane|third_chime|ling" in raw, "owner and revision")
	_key(KEY_R)
	_check(app.current == -1 and app.cues.played.is_empty() and FileAccess.file_exists(SLOT), "clear keeps save")
	app.queue_free()
	await process_frame
	await process_frame
	await _open()
	_key(KEY_L)
	_check(app.notice == "loaded" and app.current == 0 and app.cues.played == previous, "reload on fresh instance")
	_check(app.actor.weight == 0 and not app.talking and app._ticket == null, "never resume work")
	if gui:
		_key(KEY_1)
		_check(app.phase == "guarded" and app.requests == 0, "saved decision gap")
	await _advance()


func _damage() -> void:
	var previous := app.cues.played
	var raw := FileAccess.get_file_as_string(SLOT)
	var mismatched := raw.substr(65).replace("CHIME1|2|0", "CHIME1|3|0")
	for bad in [raw.left(-1), mismatched.sha256_text() + "\n" + mismatched]:
		var file := FileAccess.open(SLOT, FileAccess.WRITE)
		file.store_string(bad)
		file.close()
		_key(KEY_L)
		_check(app.notice == "bad" and app.current == 4 and app.cues.played == previous, "load preserves live state")
		_key(KEY_S)
		_check(app.notice == "failed" and FileAccess.get_file_as_string(SLOT) == bad, "refuse invalid slot")


func _repeated() -> void:
	_key(KEY_R)
	for i in 2:
		_key(KEY_1)
		var limit := Time.get_ticks_msec() + 3000
		while app.cues.played.size() == i and Time.get_ticks_msec() < limit:
			await process_frame
		_check(app.cues.played.size() == i + 1, "repeat before cap")
		await _advance()
	var calls := app.requests
	_key(KEY_1)
	_check(app.cues.played == ["index_raise", "index_raise"] and app.phase == "no_candidate" and
		app.requests == calls, "two confirmed lifts suppress the next one")


func _run() -> void:
	var base := ProjectSettings.globalize_path("res://").replace("\\", "/").trim_suffix("/") + "/"
	if not ProjectSettings.globalize_path("user://").replace("\\", "/").begins_with(base):
		push_error("Refusing to modify a save outside the disposable test project")
		quit(1)
		return
	gui = DisplayServer.get_name() != "headless"
	await _open()
	_key(KEY_L)
	_check(app.notice == "empty", "no existing slot")
	await _capture("opening-cn")
	await _interruptions()
	await _line(0, "index_raise", "count-cn")
	await _restore()
	await _line(1, "skip", "listen-cn")
	await _advance()
	await _line(2, "none", "signal-cn")
	await _advance()
	_key(KEY_M)
	_check(not app.chinese_ui, "switch language")
	await _line(3, "small_nod", "reply-en")
	await _advance()
	if gui:
		root.size = Vector2i(960, 540)
		await process_frame
		await process_frame
	await _line(4, "index_raise", "latch-en-small")
	await _advance()
	if gui and not app.live_story:
		_check(app.cues.played == ["index_raise", "none", "small_nod", "index_raise"], "ordered receipts")
		_check(lines[0].sample_peak > lines[4].sample_peak, "same arm, different height")
	_damage()
	if gui and not app.live_story:
		await _repeated()
	if failed:
		return
	var result := {"checks":checks, "lines":lines, "screens":screens, "gui":gui, "live_story":app.live_story}
	app.queue_free()
	await process_frame
	await process_frame
	print("CHIME_OK ", JSON.stringify(result))
	quit()
