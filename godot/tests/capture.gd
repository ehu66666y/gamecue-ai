extends SceneTree

func _initialize() -> void:
	_capture.call_deferred()


func _capture() -> void:
	var scene := load("res://demo/ferry.tscn") as PackedScene
	var ferry := scene.instantiate()
	root.add_child(ferry)
	await process_frame
	await RenderingServer.frame_post_draw
	var picture := root.get_texture().get_image()
	var path := OS.get_cmdline_user_args()[0]
	var error := picture.save_png(path)
	print("GAMECUE_CAPTURE ", picture.get_size(), " ", error)
	quit(error)
