extends SceneTree
## Time CPU interpolation only. There are no scene nodes, bone writes or inference in this loop.


func _initialize() -> void:
	var bank := preload("res://addons/gamecue_ai/motion_clips.gd").new()
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/edge/clips.json"))
	if not bank.load_pack(data):
		quit(2)
		return
	var length := bank.duration_ms("greet")
	for actors in [1, 32, 128, 512]:
		var frames := []
		var total := 0.0
		for frame in 260:
			var start := Time.get_ticks_usec()
			for i in actors:
				var time: float = (frame * 1000.0 / 60.0 + i * 31.0)
				time = fmod(time, length)
				total += float(bank.sample("greet", "nod", time))
				total += float(bank.sample("greet", "blink", time))
				total += float(bank.sample("greet", "shift", time))
			var elapsed := Time.get_ticks_usec() - start
			if frame >= 20:
				frames.append(elapsed)
		print("MOTION " + JSON.stringify({"actors": actors, "sum": total, "framesUs": frames}))
	quit(0)
