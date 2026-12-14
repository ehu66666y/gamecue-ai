extends Node

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var scene := "addons/gamecue_ai/examples/first_scene/first_scene"
	if "--shelter" in args:
		scene = "demo/lookout"
	elif "--habits" in args:
		scene = "habits/habits"
	elif "--crowd" in args:
		scene = "demo/crowd"
	elif "--cabin" in args:
		scene = "demo/cabin"
	get_tree().root.content_scale_size = Vector2i(1000,600) if scene.begins_with("demo/") or scene.begins_with("habits/") else Vector2i(1280,720)
	get_tree().change_scene_to_file.call_deferred("res://" + scene + ".tscn")
