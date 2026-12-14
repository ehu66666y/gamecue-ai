extends SceneTree
## Cross-check Python training, GDScript and the C# companion on the same
## development lines. An agreement in this test is not a blind accuracy score.
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")
const ROOM := {
	"actor": "r1", "revision": 2, "choosing": true, "offered": true, "effort_frame": "distance",
	"targets": [
		{"id": "fabric.a", "aliases": ["red", "红"], "x": -6, "player_distance": 1, "actor_distance": 5},
		{"id": "fabric.b", "aliases": ["blue", "蓝"], "x": 4, "player_distance": 6, "actor_distance": 2}],
	"actions": [
		{"id": "way", "role": "go", "verbs": ["go"], "aliases": ["door"]},
		{"id": "coals", "role": "warm", "verbs": ["light"], "aliases": ["fire"]}]
}
var count := 0
var failed := 0


func _check(ok: bool, name: String) -> void:
	count += 1
	if not ok:
		failed += 1
		if failed <= 10:
			printerr("FAIL: ", name)


func _initialize() -> void:
	var planner := SceneTurns.new()
	var denied := 0
	var n := 0
	var path := OS.get_environment("GAMECUE_SCENE_VECTORS")
	if not path.is_empty():
		var f := FileAccess.open(path, FileAccess.READ)
		if f == null:
			quit(2)
			return
		while f.get_position() < f.get_length():
			var item := f.get_line().split("\t")
			if item.size() != 4:
				quit(3)
				return
			var line := item[3]
			var report := planner.decide(line, ROOM)
			var hint: Dictionary = report.get("speech", {})
			_check(hint.get("label") == item[0] and roundi(hint.get("margin", -1.0) * 48.0) == int(item[1])
				and hint.get("reference") == item[2], "reference %d %s %s" % [n, item[2], hint])
			if item[2] in ["cancel", "clarify", "none", "unknown", "forecast", "joke", "breakfast", "hello"]:
				_check(not report.requires_confirmation and report.target == "" and report.decision not in
					["review", "propose"], "unsafe preview on line %d" % n)
				denied += 1
			n += 1
		f.close()
	var ctx := ROOM.duplicate(true)
	var spoken := "递给我离它近的那一把"
	var first := planner.decide(spoken, ctx)
	_check(first.target == "fabric.b" and first.requires_confirmation, "live actor distance")
	_check(planner.decide(spoken, ctx).cache_hit, "repeat")
	first.speech.reference = "changed"
	_check(planner.decide(spoken, ctx).speech.reference == "actor_near", "no alias into cache")
	ctx.targets[0].actor_distance = 0.5
	var moved := planner.decide(spoken, ctx)
	_check(moved.target == "fabric.a" and not moved.cache_hit, "live change invalidates cache")
	ctx.targets[1].actor_distance = 0.5
	_check(not planner.decide(spoken, ctx).requires_confirmation, "tie")
	ctx = ROOM.duplicate(true)
	ctx.targets[1].erase("player_distance")
	_check(not planner.decide("离我更近的那把", ctx).requires_confirmation, "missing distance")
	ctx.effort_frame = "blocked"
	_check(not planner.decide("选你走最少的那把", ctx).requires_confirmation, "blocked distance")
	ctx = ROOM.duplicate(true)
	ctx.targets.append({"id":"extra", "aliases":["red"], "actor_distance":0.2})
	_check(not planner.decide("red", ctx).requires_confirmation, "duplicate alias")
	_check(not planner.decide("Anything but the blue one", ctx).requires_confirmation, "two alternatives")
	for invalid in ["", "red\nblue", "a".repeat(257), "<red>", "蓝\u202e伞"]:
		_check(not planner.decide(invalid, ROOM).requires_confirmation, "invalid input")
	print("GAMECUE_SCENE_GUARD rows=%d non_action=%d checks=%d failures=%d" % [n, denied, count, failed])
	quit(0 if failed == 0 else 1)
