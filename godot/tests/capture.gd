extends SceneTree

func _initialize() -> void:
	_capture.call_deferred()


func _capture() -> void:
	var scene := load("res://demo/ferry.tscn") as PackedScene
	var ferry := scene.instantiate()
	root.add_child(ferry)
	await process_frame
	var args := OS.get_cmdline_user_args()
	if "--guide" in args or "--bag" in args:
		var guide := "--guide" in args
		ferry.call("_select", 1 if guide else 2)
		ferry.call("_preset", 0)
		for frame in 23:
			await physics_frame
	await RenderingServer.frame_post_draw
	var picture := root.get_texture().get_image()
	var path := args[0]
	var error := picture.save_png(path)
	print("GAMECUE_CAPTURE ", picture.get_size(), " ", error)
	quit(error)
