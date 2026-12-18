extends SceneTree
## A real worker, real SceneTree events and a private, disposable user:// directory.

const Scene := preload("res://samples/lantern_shop.tscn")
const Shop := preload("res://samples/lantern_shop.gd")
const Page := preload("res://samples/lantern_page.gd")
var app: Shop
var checks := 0
var screens: Array = []
var trials: Array = []
var gui := false
var failed := false


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		push_error(label)
		quit(1)
	checks += 1


func _click(id: String) -> void:
	var p: Vector2 = app.sheet.position + Page.BUTTONS[id].get_center() * app.sheet.scale
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = p
		event.global_position = p
		event.pressed = pressed
		root.push_input(event, true)
	var move := InputEventMouseMotion.new()
	move.position = Vector2(1, 1)
	root.push_input(move, true)


func _key(id: Key) -> void:
	for pressed in [true, false]:
		var event := InputEventKey.new()
		event.keycode = id
		event.pressed = pressed
		root.push_input(event, true)


func _capture(name: String) -> void:
	if not gui:
		return
	await RenderingServer.frame_post_draw
	var pixels := root.get_texture().get_image()
	_check(pixels != null and pixels.get_width() >= 900 and pixels.get_height() >= 530, "viewport")
	_check(pixels.save_png("res://" + name + ".png") == OK, "write image")
	screens.append({"file":name + ".png", "width":pixels.get_width(), "height":pixels.get_height()})


func _open(directory: String, missing: bool) -> void:
	app = Scene.instantiate()
	app.worker_directory = directory
	root.add_child(app)
	await process_frame
	var until := Time.get_ticks_msec() + 17000
	while not app.worker.ready and app.unavailable.is_empty() and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.unavailable == "missing" if missing else app.worker.ready, "worker startup " + app.unavailable)
	await process_frame


func _fresh() -> void:
	_click("clear")
	_check(app.recent.is_empty() and app.weight == 0.0, "clear")
	var until := Time.get_ticks_msec() + 1500
	while not app.worker.ready and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.worker.ready, "worker ready after cancellation")


func _decision(i: int, expected: String, name: String) -> void:
	var previous := app.memory_count
	var weeks := app.week_count
	var start := Time.get_ticks_usec()
	_click(str(i))
	var submit := Time.get_ticks_usec() - start
	_check(app.talking and app.current == i and app._job > 0, "speech starts independently")
	var waiting := 0
	var limit := Time.get_ticks_msec() + 3400
	while Time.get_ticks_msec() < limit:
		await process_frame
		if app.phase == "waiting":
			waiting += 1
		if app.age_ms >= 1100 and (app.phase == "still" or app.weight >= 0.59):
			break
	var lift := "raised" if gui else "lifting"
	_check(app.phase in [lift, "still"] and app.latency_ms >= 0, "no model result " + app.phase)
	if not expected.is_empty():
		_check(app.phase == (lift if expected == "raised" else expected), "unexpected choice in " + name)
	var still := app.phase == "still"
	var remembered := gui or still
	_check(app.memory_count == previous + int(remembered), "wrong decision count")
	_check(app.week_count == weeks + int(gui), "wrong presentation count")
	if remembered:
		_check(not app.recent.is_empty() and app.recent[0].beat == app.LINES[i].beat, "wrong history owner")
	if failed:
		return
	if still:
		_check(app.weight == 0.0 and app.recent[0].kind == "none", "unwanted gesture")
	else:
		_check(app.weight > 0.35 and app.actor.weight == app.weight, "no lift sample")
		if gui:
			_check(app.recent[0].kind == "played", "no visible lift")
	trials.append({"line":app.LINES[i].beat, "decision":app.phase, "inference_ms":app.latency_ms,
		"waiting_frames":waiting, "input_us":submit, "sample":app.weight})
	if not name.is_empty():
		await _capture(name)


func _run() -> void:
	var base := ProjectSettings.globalize_path("res://").replace("\\", "/")
	if not ProjectSettings.globalize_path("user://").replace("\\", "/").begins_with(base):
		push_error("refusing to write outside the temporary test project")
		quit(1)
		return
	gui = DisplayServer.get_name() != "headless"
	await _open(OS.get_environment("LANTERN_WORKER"), false)
	_check(app.chinese_ui and app.memory_count == 0 and app.gesture.is_ready(), "initial state")
	await _capture("counter-cn")
	_click("load")
	_check(app.notice == "empty", "unexpected existing save")
	await _decision(0, "raised", "index-cn")
	_click("stop")
	_check(app.weight == 0.0 and app.actor.weight == 0.0 and app.phase == "stopped", "interrupt mid-pose")
	await process_frame
	_check(app.weight == 0.0 and not app.gesture.is_active(), "pose returned after stop")
	if not gui:
		await _fresh()
		await _decision(2, "still", "")
		_click("stop")
	var saved_kind := "played" if gui else "none"
	_key(KEY_S)
	_check(app.notice == "saved" and FileAccess.file_exists(app.SLOT), "save")
	_click("save")
	_check(app.notice == "saved", "replace existing save")
	var good := FileAccess.get_file_as_bytes(app.SLOT)
	_check(good.get_string_from_ascii().begins_with("L2 ") and app.week_count == int(gui), "weekly save")
	var counts := app.advisor.export_trends().split("\n").slice(2)
	_key(KEY_R)
	_check(app.memory_count == 0 and app.week_count == 0 and FileAccess.file_exists(app.SLOT), "reset live memory only")
	# Recreate the entire scene, including the worker, before reading the file.
	app.queue_free()
	await process_frame
	await process_frame
	await _open(OS.get_environment("LANTERN_WORKER"), false)
	_check(app.memory_count == 0, "no implicit load")
	_click("load")
	_check(app.notice == "loaded" and app.memory_count == 1 and app.recent[0].kind == saved_kind, "restore")
	_check(app.week_count == int(gui) and app.advisor.export_trends().split("\n").slice(2) == counts, "weekly restore")
	_key(KEY_4)
	_check(app.phase == "guard" and app._job == 0 and app.weight == 0, "fast repetition")
	await _capture("guard-cn")
	if OS.get_environment("LANTERN_SOAK") == "1":
		await create_timer(18.5).timeout
		await _decision(3, "", "memory-cn")
		_check(app.memory_count == 1 + int(gui or app.phase == "still"), "previous behavior after repeat interval")
	await _fresh()
	_click("language")
	_check(not app.chinese_ui, "language button")
	await _decision(1, "still", "welcome-en")
	_click("stop")
	# A truncated file, a valid header without all rows and an oversized file lose no live memory.
	var huge := PackedByteArray()
	huge.resize(13000)
	var legacy := good.get_string_from_ascii().substr(68).split(app.DIVIDER)[0]
	var malformed := legacy + app.DIVIDER + "GCR1|alien"
	var invalid := ("L2 " + malformed.sha256_text() + "\n" + malformed).to_ascii_buffer()
	for bytes in [good.slice(0, -4), good.slice(0, 67), huge, invalid]:
		var broken := FileAccess.open(app.SLOT, FileAccess.WRITE)
		broken.store_buffer(bytes)
		broken.close()
		_key(KEY_L)
		_check(app.notice == "bad" and app.memory_count == 1 and app.recent[0].kind == "none", "bad save")
		_check(app.week_count == int(gui), "preserve weekly receipts")
	var v1 := FileAccess.open(app.SLOT, FileAccess.WRITE)
	v1.store_string("L1 " + legacy.sha256_text() + "\n" + legacy)
	v1.close()
	_key(KEY_L)
	_check(app.notice == "loaded" and app.memory_count == 1 and app.week_count == 0, "legacy migration")
	await _fresh()
	_key(KEY_M)
	_check(app.chinese_ui, "language shortcut")
	if gui:
		await _decision(2, "still", "")
		await _fresh()
	await _decision(3, "raised", "clue-cn")
	await _fresh()
	# Stop between accepting a real positive decision and drawing the first visible lift.
	_click("0")
	var until := Time.get_ticks_msec() + 3100
	while app.phase != "lifting" and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.phase == "lifting" and app.memory_count == 0, "no receipt before drawing")
	_click("stop")
	await process_frame
	_check(app.memory_count == 0 and app.weight == 0, "cancel before first visible frame")
	await _fresh()
	_key(KEY_1)
	_check(app._job > 0, "pending job")
	_key(KEY_ESCAPE)
	_check(app.weight == 0.0 and app.phase == "stopped", "interrupt in flight")
	await create_timer(1.15).timeout
	_check(app.memory_count == 0 and app.weight == 0 and not app.talking, "old callback after stop")
	await _fresh()
	_click("0")
	_click("2")
	_check(app.phase == "guard" and app.current == 2, "replace pending line")
	await create_timer(1.17).timeout
	_check(app.weight == 0 and app.memory_count == 0, "old callback after replacement")
	await _fresh()
	_click("0")
	_check(app._job > 0, "late job")
	# Simulate a skipped host update without stalling the model worker or altering its output.
	app.set_process(false)
	await create_timer(2.56).timeout
	app.set_process(true)
	await process_frame
	await process_frame
	_check(app.phase == "late" and app.weight == 0 and app.memory_count == 0, "late reply acted")
	await _capture("late-cn")
	app.queue_free()
	await process_frame
	await process_frame
	if gui:
		root.size = Vector2i(960, 540)
		await process_frame
		await process_frame
	await _open(base.path_join("missing"), true)
	_click("1")
	_check(app.phase == "missing" and app.weight == 0, "no model fallback")
	await _capture("missing-small")
	_click("manual")
	await create_timer(1.13).timeout
	_check(app.phase == "preview" and app.weight > 0 and app.memory_count == 0 and app.week_count == 0, "manual rehearsal")
	await _capture("manual-small")
	_key(KEY_ESCAPE)
	_check(app.weight == 0 and app.memory_count == 0, "manual interruption")
	app.queue_free()
	await process_frame
	await process_frame
	if not failed:
		print("LANTERN_OK ", JSON.stringify({"checks":checks, "trials":trials, "screens":screens}))
		quit(0)
