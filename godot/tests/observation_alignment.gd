extends SceneTree
## Godot 4.8 --headless --script res://tests/observation_alignment.gd
const SmartObject := preload("res://addons/gamecue_ai/smart_object.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", reason)


func _run() -> void:
	var point := SmartObject.new()
	point.object_id = "door"
	point.description = "Door"
	point.verbs.append("visit")
	point.position = Vector2(1, 4)
	root.add_child(point)
	await physics_frame
	var book := Ledger.new()
	book.reset(1)
	# In a single-precision build, the raw parallel dot can be 1.000000119.
	for direction in [1, -1, 0]:
		var row := point.sample(Vector2.ZERO, point.position * direction, 10)
		_check(is_equal_approx(row.get("alignment", NAN), float(direction)), "direction preserved")
		var frame := book.observe("mei", 1, [row])
		_check(not frame.is_empty(), "valid aligned observation reached the ledger")
		if not frame.is_empty():
			book.cancel("mei", frame.token, 1)
	for invalid in [NAN, INF, -INF]:
		var broken := Vector2(invalid, 1)
		_check(point.sample(broken, Vector2.RIGHT, 10).is_empty(), "invalid eye")
		_check(point.sample(Vector2.ZERO, broken, 10).is_empty(), "invalid direction")
		_check(point.sample(Vector2.ZERO, Vector2.RIGHT, invalid).is_empty(), "invalid radius")
	var malformed := point.sample(Vector2.ZERO, Vector2.RIGHT, 10)
	malformed.alignment = 1.0001
	_check(book.observe("mei", 1, [malformed]).is_empty(), "ledger still rejects out-of-range values")
	point.queue_free()
	print("GAMECUE_OBSERVATION_ALIGNMENT checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
