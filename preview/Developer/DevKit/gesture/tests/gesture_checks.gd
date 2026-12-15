extends SceneTree

const Gesture := preload("res://addons/gamecue_reader/gesture_player.gd")


func _initialize() -> void:
	if not _binding():
		quit(1)
		return
	var g := Gesture.new(1)
	if Gesture.new(1, "bad").is_ready() or Gesture.new(1.5).is_ready() or \
			Gesture.new(2147483648).is_ready() or Gesture.new(1, null, 1.5).is_ready() or \
			g.try_start(1, 2147483648, 0, 1, 1, 1, 1, 1) or \
			g.try_start(1, 1.5, 0, 1, 1, 1, 1, 1) or g.try_start(1, 1, 0, true, 1, 1, 1, 1) or \
			g.try_start(1, 1, 0, "1", 1, 1, 1, 1) or g.try_start(1, 1, 0.0, 1, 1, 1, 1, 1) or \
			g.reset(2147483648) or g.reset(2.0):
		quit(1)
		return
	var cases := FileAccess.open("res://cases.csv", FileAccess.READ)
	var sink := FileAccess.open("res://trace.bin", FileAccess.WRITE)
	var count := 0
	while cases.get_position() < cases.get_length():
		var col := cases.get_line().split(",")
		var result := 0.0
		match col[0]:
			"new":
				var model: Variant = null
				if col[3] != "default":
					model = FileAccess.get_file_as_bytes("res://" + col[3] + ".bytes")
				g = Gesture.new(int(col[1]), model, int(col[2]))
				if model != null:
					model.fill(0)
				result = float(g.is_ready())
			"start":
				result = float(g.try_start(int(col[1]), int(col[2]), int(col[3]), _number(col[4]),
					_number(col[5]), _number(col[6]), _number(col[7]), _number(col[8]), int(col[9])))
			"sample":
				result = g.sample(int(col[1]), int(col[2]))
			"release":
				result = float(g.release(int(col[1]), int(col[2]), int(col[3])))
			"reset":
				result = float(g.reset(int(col[1])))
			"stop":
				g.stop()
			_:
				quit(1)
				return
		if not (result >= 0 and result <= 1):
			quit(1)
			return
		sink.store_float(result)
		sink.store_8(int(g.is_active()))
		sink.store_8(int(g.is_ready()))
		count += 1
	cases.close()
	sink.close()
	print("GESTURE_OK ", count)
	quit(0)


## Exercise the Add2 parameter from the integration example without a scene or imported rig.
func _binding() -> bool:
	var finger := Gesture.new(7, null, 17)
	var tree := AnimationTree.new()
	var graph := AnimationNodeBlendTree.new()
	graph.add_node("IndexRaise", AnimationNodeAdd2.new())
	graph.connect_node("output", 0, "IndexRaise")
	tree.tree_root = graph
	var channel := "parameters/IndexRaise/add_amount"
	var ok := finger.try_start(7, 1, 0, 0.8, 0.6, 0.1, 0.7, 0.8)
	tree.set(channel, finger.sample(7, 100))
	ok = ok and tree.get(channel) == finger.sample(7, 100) and finger.sample(7, 100) > 0
	finger.stop()
	tree.set(channel, finger.sample(7, 100))
	ok = ok and tree.get(channel) == 0.0
	tree.free()
	return ok


func _number(s: String) -> float:
	if s == "nan":
		return NAN
	if s == "inf":
		return INF
	return float(s)
