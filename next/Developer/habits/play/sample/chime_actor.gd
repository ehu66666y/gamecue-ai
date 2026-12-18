extends "lantern_actor.gd"
## Keep Ling's articulated hand. A nod gets its own channel, never the finger rig.

var nod_weight := 0.0


func pose(id: String, value: float) -> void:
	weight = value if id == "index_raise" else 0.0
	nod_weight = value if id == "small_nod" else 0.0
	queue_redraw()


func _head() -> void:
	if nod_weight > 0.0:
		var breath := sin(seconds * 1.93)
		var speech := sin(seconds * 8.1) if speaking else 0.0
		# Pivot toward the collar. The shoulders and both hands stay at rest.
		var center := Vector2(502 + 2 * breath - 3 * nod_weight,
			243 + 2.3 * breath + 1.8 * speech + 21 * nod_weight)
		draw_set_transform(center, 0.032 + 0.012 * breath + 0.085 * nod_weight,
			Vector2(1.0, 1.0 - 0.046 * nod_weight))
	super._head()


func _draw() -> void:
	super._draw()
	if nod_weight > 0.024:
		shown.emit(revision, nod_weight)
