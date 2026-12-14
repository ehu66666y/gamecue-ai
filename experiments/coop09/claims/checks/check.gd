extends SceneTree

const Board := preload("res://claims/claim_board.gd")


func _initialize() -> void:
	run.call_deferred()


func invalid_types() -> bool:
	var w := Board.new(1)
	if w.publish(1, 1.0, 1, true, 0) or w.publish(1, 1, 1, 1, 0) or w.advance(true, 0):
		return false
	if w.reset(2147483648) or w.advance(1, 2147483648) or Board.new(1, 257).epoch != 0:
		return false
	if not w.publish(1, 1, 1, true, 0) or w.offer(1, 1, 1, 1, 1, false, 0, 2) != "invalid":
		return false
	if w.offer(1, 1, 2, 1, 1, 0, 0, 2) != "queued" or w.resolve(1, 0) != 1:
		return false
	var key := w.lease_for(1, 1, 2, 0)
	if not key or w.withdraw(1, 1, 2.0) or w.spend(key,1,2,1.0,1,0) or w.spend(RefCounted.new(),1,2,1,1,0):
		return false
	return w.spend(key, 1, 2, 1, 1, 0)


func run() -> void:
	if not invalid_types():
		printerr("invalid call accepted or state corrupted")
		quit(3)
		return
	var args := OS.get_cmdline_user_args()
	var source := FileAccess.open(args[0], FileAccess.READ)
	var out := FileAccess.open(args[1], FileAccess.WRITE)
	if not source or not out:
		quit(2)
		return
	var tokens: Array[RefCounted] = []
	tokens.resize(2048)
	var w := Board.new(1, 8, 12)
	while source.get_position() < source.get_length():
		var row := source.get_line().split(" ")
		var op := row[0]
		var a := PackedInt64Array([0])
		for j in range(1,row.size()):
			a.append(row[j].to_int())
		var answer: Variant
		match op:
			"new":
				w = Board.new(a[1],a[2],a[3])
				answer = "ok"
			"publish": answer = int(w.publish(a[1],a[2],a[3],a[4]==1,a[5]))
			"offer": answer = w.offer(a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])
			"resolve": answer = w.resolve(a[1],a[2])
			"advance": answer = int(w.advance(a[1],a[2]))
			"withdraw": answer = int(w.withdraw(a[1],a[2],a[3]))
			"reset": answer = int(w.reset(a[1]))
			"get":
				tokens[a[1]] = w.lease_for(a[2],a[3],a[4],a[5])
				answer = int(tokens[a[1]] != null)
			"matches": answer = int(w.matches(tokens[a[1]],a[2],a[3],a[4],a[5],a[6]))
			"spend": answer = int(w.spend(tokens[a[1]],a[2],a[3],a[4],a[5],a[6]))
			_:
				quit(4)
				return
		out.store_line("%s %d %d %d" % [str(answer), w.epoch, w.now, w.held])
	source.close()
	out.close()
	quit(0)
