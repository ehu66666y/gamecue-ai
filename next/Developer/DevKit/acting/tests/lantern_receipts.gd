extends SceneTree
## Run with --script in a copy of the sample project. No model, server or save slot.

const Shop := preload("res://samples/lantern_shop.gd")
const Scene := preload("res://samples/lantern_shop.tscn")
var app: Shop
var gui := false
var checks := 0
var failed := false
var draw_checks := 0
var pose_checks := 0
var interrupt := ""
var pixels := []


class Fixture:
	extends "res://addons/gamecue_reader/story_worker.gd"

	func start(_directory := "", _expected_sha256 := "") -> bool:
		return start_provider(_reply_for)

	static func _reply_for(_instructions: String, prompt: String, count: int, _budget: int,
			stop: Callable) -> String:
		var data: Variant = JSON.parse_string(prompt)
		if stop.call() or count != 1 or not data is Dictionary or data.get("choices") != ["index_raise"]:
			return ""
		return '{"choice":0}' if data.beat == "welcome" else '{"choice":1}'


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, description: String) -> void:
	checks += 1
	if not ok:
		failed = true
		push_error(description + " at check %d" % checks)


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _queue(line: String) -> void:
	app.action("clear")
	var until := Time.get_ticks_msec() + 1500
	while not app.worker.ready and Time.get_ticks_msec() < until:
		await process_frame
	app.action(line)
	_check(app._job > 0 and app.talking, "real worker submission")
	while app.phase == "waiting" and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.phase == "queued" and app._answer != null and app.latency_ms >= 0, "fixture reply")
	_check(app.memory_count == 0 and app.week_count == 0, "no history before accent")


func _accent() -> void:
	# Only move the sample's speech origin. The worker deadline and advisor
	# clock still use real monotonic time, including at frame_post_draw.
	app._started = Time.get_ticks_msec() - Shop.ACCENT_MS
	await _frames(3)


func _counts(decisions: int, receipts: int, description: String) -> void:
	app._history()
	_check(app.memory_count == decisions and app.week_count == receipts, description)
	var rows := app.advisor.export_trends().split("\n").slice(2)
	if receipts == 0:
		_check(rows.is_empty(), description + " GCR1")
	else:
		var row := "1|1|0" if app.current == 1 else "0|0|1"
		_check(rows == PackedStringArray([row]), description + " GCR1 owner")


# Connected after the shop. Observe the interval between draw submission and
# presentation and exercise cancellation inside that interval.
func _during_draw() -> void:
	if not app._checking_zero or app._drawn_ticket == null:
		return
	draw_checks += 1
	_counts(0, 0, "zero at draw submission")
	if interrupt == "stop_zero":
		app.action("stop")
	elif interrupt == "hide_zero":
		app.actor.hide()
	elif interrupt == "stale_zero":
		app.actor.revision -= 1
	elif interrupt == "expire_zero":
		app._started = Time.get_ticks_msec() - Shop.EXPIRY_MS


func _during_lift(line_revision: int, _weight: float) -> void:
	if not app._awaiting or line_revision != app.revision:
		return
	pose_checks += 1
	_counts(0, 0, "positive at draw submission")
	if interrupt == "stop_lift":
		app.action("stop")
	elif interrupt == "replace":
		app.action("1")
		app._on_shown(line_revision, 0.75)
		_check(not app._pose_submitted and app.revision != line_revision, "obsolete pose callback")
	elif interrupt == "expire_lift":
		app._started = Time.get_ticks_msec() - Shop.SPEECH_MS


func _hand_pixels(lifted: bool) -> void:
	if not gui:
		return
	var image := root.get_texture().get_image()
	_check(image != null and not image.is_empty(), "main viewport image")
	if image == null or image.is_empty():
		return
	var scale := Vector2(image.get_size()) / root.get_visible_rect().size
	var transform := app.actor.get_global_transform_with_canvas()
	var skin := 0
	for x in range(215, 385, 3):
		for y in range(270, 450, 3):
			var point := (transform * Vector2(x, y)) * scale
			var c := image.get_pixel(roundi(point.x), roundi(point.y))
			if c.r > 0.95 and c.g > 0.69 and c.g < 0.85 and c.b > 0.46 and c.b < 0.68:
				skin += 1
	pixels.append(skin)
	_check(skin >= 30 if lifted else skin < 10, "finger silhouette in main viewport")


func _still(visible: bool, label: String, real_time := false) -> void:
	await _queue("1")
	if real_time:
		var until := Time.get_ticks_msec() + Shop.EXPIRY_MS
		while app.age_ms < Shop.ACCENT_MS and Time.get_ticks_msec() < until:
			await process_frame
		_check(app.age_ms >= Shop.ACCENT_MS, "real speech accent")
	else:
		await _accent()
	_counts(1, int(gui and visible), label)
	_check(app.phase == "still" and app.weight == 0 and not app.recent.is_empty()
			and app.recent[0].kind == "none" and app.recent[0].beat == "welcome", "GCM1 " + label)
	await _frames(3)
	_counts(1, int(gui and visible), "no duplicate " + label)


func _positive() -> void:
	await _queue("0")
	await _accent()
	var until := Time.get_ticks_msec() + 1400
	while app.weight < 0.68 and Time.get_ticks_msec() < until:
		await process_frame
	_check(app.phase == ("raised" if gui else "lifting") and app.weight >= 0.68, "lift sample")
	_counts(int(gui), int(gui), "lift")
	if gui:
		_check(not app.recent.is_empty() and app.recent[0].kind == "played"
				and app.recent[0].beat == "explain", "presented lift")
	_hand_pixels(true)
	await _frames(4)
	_counts(int(gui), int(gui), "no duplicate lift")


func _interrupted() -> void:
	for line in ["0", "1"]:
		await _queue(line)
		app._started = Time.get_ticks_msec() - Shop.EXPIRY_MS
		await _frames(3)
		_check(app.phase == "late" and app.weight == 0, "expired proposal")
		_counts(0, 0, "expired proposal")
		await _queue(line)
		app.action("stop")
		await _frames(3)
		_counts(0, 0, "stopped before accent")
	if not gui:
		return
	for mode in ["stop_zero", "hide_zero", "stale_zero", "expire_zero", "stop_lift", "replace", "expire_lift"]:
		var before := draw_checks + pose_checks
		interrupt = mode
		await _queue("1" if mode.ends_with("zero") else "0")
		await _accent()
		var until := Time.get_ticks_msec() + 1000
		while draw_checks + pose_checks == before and Time.get_ticks_msec() < until:
			await process_frame
		await _frames(3)
		_check(draw_checks + pose_checks > before, "intercepted " + mode)
		_counts(int(mode in ["hide_zero", "stale_zero"]), 0, mode)
		app.actor.show()
		interrupt = ""


func _other_targets() -> void:
	var index := app.actor.get_index()
	var clipper := Control.new()
	clipper.size = Vector2(230, 810)
	clipper.clip_contents = true
	app.sheet.add_child(clipper)
	app.actor.reparent(clipper, false)
	await _still(false, "cropped by Control")
	var other := SubViewport.new()
	other.size = Vector2i(1440, 810)
	other.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	app.add_child(other)
	app.actor.reparent(other, false)
	await _still(false, "secondary render target")
	app.actor.reparent(app.sheet, false)
	app.sheet.move_child(app.actor, index)
	other.queue_free()
	clipper.queue_free()
	await _frames(2)


func _run() -> void:
	gui = DisplayServer.get_name() != "headless"
	app = Scene.instantiate()
	app.worker = Fixture.new()
	root.add_child(app)
	app.actor.draw.connect(_during_draw)
	app.actor.shown.connect(_during_lift)
	await _frames(3)
	await _still(true, "visible zero")
	_hand_pixels(false)
	await _positive()
	app.actor.hide()
	_check(app.is_visible_in_tree() and not app.actor.is_visible_in_tree(), "only the actor is hidden")
	await _still(false, "hidden actor", true)
	await _queue("0")
	await _accent()
	await create_timer(0.24).timeout
	_counts(0, 0, "hidden lift")
	app.actor.show()
	app.sheet.modulate.a = 0.0
	await _still(false, "transparent parent")
	app.sheet.modulate.a = 1.0
	app.actor.self_modulate.a = 0.0
	await _still(false, "transparent actor")
	app.actor.self_modulate.a = 1.0
	app.actor.position.x = -240
	await _still(false, "partially clipped actor")
	app.actor.position = Vector2.ZERO
	app.actor.visibility_layer = 2
	var mask := root.canvas_cull_mask
	root.canvas_cull_mask = 1
	await _still(false, "culled layer")
	root.canvas_cull_mask = mask
	app.actor.visibility_layer = 1
	await _other_targets()
	await _interrupted()
	if gui:
		_check(draw_checks >= 5 and pose_checks >= 4, "post-draw checks")
	app.queue_free()
	await _frames(2)
	if not failed:
		print("LANTERN_RECEIPTS_OK ", JSON.stringify({"gui":gui, "checks":checks,
			"zero_draws":draw_checks, "pose_draws":pose_checks, "hand_samples":pixels}))
	quit(int(failed))
