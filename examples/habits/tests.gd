extends SceneTree
## Run with --headless --script res://habits/tests.gd -- --en (or --zh).
## For an optional PNG, run with a rendering display and append --capture.
const Demo := preload("res://habits/habits.tscn")
const Heads := preload("res://addons/gamecue_ai/behavior_heads.gd")
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		push_error(what)
		failures += 1


func _run() -> void:
	var scene := Demo.instantiate()
	root.add_child(scene)
	scene.set_process(false)
	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	var cn := "--zh" in args and "--en" not in args
	_check(scene.loaded and scene.zh == cn, "profile and locale")
	_check(scene.active and scene.invited and scene.scored and scene.model.calls == 1, "initial offer")
	_check(absf(scene.model.value - 2.691) < 0.005, "frozen int8 score")
	scene._process(0.48)
	_check(scene.pose.shift > 0.99, "umbrella pose")
	if "--capture" in args:
		_check(DisplayServer.get_name() != "headless", "capture needs graphics")
		if not failures:
			await RenderingServer.frame_post_draw
			var path := "user://habit-zh.png" if cn else "user://habit-en.png"
			var frame := root.get_texture().get_image()
			_check(frame.get_size() == Vector2i(1000, 600), "capture dimensions")
			_check(frame.save_png(path) == OK, "capture write")
			print("HABIT_FRAME ", ProjectSettings.globalize_path(path))
	scene.buttons.lang.pressed.emit()
	_check(scene.zh != cn and scene.model.calls == 1 and scene.active, "language keeps the live prompt")
	scene.buttons.replay.pressed.emit()
	_check(scene.cause == "cooldown" and scene.model.calls == 1, "replay while active")
	scene.buttons.stop.pressed.emit()
	_check(not scene.active and not scene.model.pending(scene.now()) and scene.pose.shift == 0, "interrupt")
	scene._process(2.0)
	scene.choose("replay")
	_check(not scene.active and scene.model.calls == 1, "interrupt retained cooldown")
	scene._process(2.55)
	scene.choose("replay")
	_check(scene.active and scene.model.calls == 2, "cooldown release")
	scene._process(1.81)
	_check(not scene.active and scene.outcome == "expired" and scene.pose.shift == 0, "expiry")
	scene.choose("sight")
	_check(scene.outcome == "hidden" and not scene.scored and scene.model.calls == 2, "occlusion skips model")
	scene.choose("hands")
	scene.choose("sight")
	_check(scene.outcome == "busy" and scene.invited and not scene.active, "occupied hands veto")
	_check(not scene.model.pending(scene.now()) and scene.pose.shift == 0, "no latent prompt or motion")
	scene.choose("hands")
	for i in 3:
		scene.choose("sample" + str(i))
		var plain := Heads.new()
		_check(plain.load_profile(), "reference profile")
		var batch: Array = scene.WINDOWS[i]
		var actual := plain.suggest([
			{"ms":3000 - int(batch[2]), "subject":"visitor", "visible":true, "cue":batch[0]},
			{"ms":3000, "subject":"visitor", "visible":true, "cue":batch[1]}], 3000)
		_check(scene.scored and scene.invited == actual and actual == (i == 0), "reference decision %d" % i)
		_check(scene.invited == (scene.model.value >= 0.5), "score readout %d" % i)
		print("HABIT_SAMPLE ", i, " score=", scene.model.value, " offer=", actual)
	scene.choose("sample0")
	for i in 3:
		scene.choose("habit" + str(i))
		scene._process(0.6)
		for j in 3:
			_check(scene.pose[scene.LANES[j]] == float(i == j), "only selected pose changes")
	scene.choose("hands")
	scene.choose("reset")
	_check(scene.active and scene.habit == 0 and not scene.hands_full and not scene.hidden_view, "reset")
	print("HABIT_TEST ", "zh" if cn else "en", " failures=", failures)
	quit(1 if failures else 0)
