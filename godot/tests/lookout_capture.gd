extends SceneTree
## Optional visual QA. Use a real renderer and explicitly name an existing
## output directory with -- --lookout-output=PATH [--en|--zh].
const Shelter := preload("res://demo/lookout.tscn")
var demo
var output := ""
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _wait_steps(steps: int) -> void:
	for i in steps:
		await physics_frame


func _shot(stage: String) -> void:
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var file := "lookout-%s-%s.png" % ["en" if demo.en else "zh", stage]
	var path := output.path_join(file)
	if FileAccess.file_exists(path):
		failed = true
		printerr("Capture already exists. Choose a fresh destination: ", file)
		return
	var code := image.save_png(path)
	if code != OK:
		failed = true
	print("LOOKOUT_IMAGE ", file, " ", image.get_size(), " ", error_string(code))


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--lookout-output="):
			output = arg.trim_prefix("--lookout-output=")
	if DisplayServer.get_name() == "headless" or not output.is_absolute_path() \
			or not DirAccess.dir_exists_absolute(output):
		printerr("Use a graphical renderer and -- --lookout-output=ABSOLUTE_DIRECTORY")
		quit(2)
		return
	demo = Shelter.instantiate()
	root.add_child(demo)
	await _wait_steps(16)
	await _shot("screen")
	demo.room.request("screen")
	await _wait_steps(40)
	await _shot("sight")
	demo.room.request("preview")
	await _wait_steps(10)
	await _shot("preview")
	demo.room.request("turn")
	await _wait_steps(58)
	await _shot("memory")
	demo.room.request("turn")
	demo.room.request("left")
	await _wait_steps(30)
	await _shot("glimpse")
	demo.room.request("right")
	await _wait_steps(30)
	demo.room.request("preview")
	await _wait_steps(2)
	demo.room.request("confirm", demo.room.ticket.get("token", ""))
	await _wait_steps(53)
	await _shot("running")
	await _wait_steps(138)
	await _shot("open")
	failed = failed or demo.room.applied != 1
	print("GAMECUE_LOOKOUT_CAPTURE ", "FAIL" if failed else "PASS")
	quit(1 if failed else 0)
