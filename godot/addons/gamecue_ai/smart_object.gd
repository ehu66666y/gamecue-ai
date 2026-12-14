extends Node2D
## Attach to an interaction point. Only author public descriptions and capabilities here.
@export var object_id := ""
@export var description := ""
@export var search_label := ""
@export var names: Array[String] = []
@export var tags: Array[String] = []
@export var verbs: Array[String] = []
@export var enabled := true
@export_flags_2d_physics var occluders := 0
static var _sequence := 0
var generation := 0


func _enter_tree() -> void:
	# Each placement, including a pooled node, gets a fresh game-process identity.
	_sequence += 1
	generation = _sequence


## Use from the physics step. Supply an explicit generation if the host replays a trace.
func sample(eye: Vector2, forward: Vector2, radius: float, allowed := true) -> Dictionary:
	if not allowed or not enabled or not is_inside_tree() or is_queued_for_deletion() or not is_visible_in_tree():
		return {}
	var offset := global_position - eye
	var distance := offset.length()
	if not forward.is_finite() or not is_finite(distance) or not is_finite(radius) or radius < 0 or distance > radius:
		return {}
	if occluders:
		var query := PhysicsRayQueryParameters2D.create(eye, global_position, occluders)
		query.hit_from_inside = true
		query.collide_with_areas = true
		if not get_world_2d().direct_space_state.intersect_ray(query).is_empty():
			return {}
	# Parallel unit vectors can round slightly past either end of the cosine range.
	var alignment := forward.normalized().dot(offset.normalized())
	if not is_finite(alignment):
		return {}
	return {"id": object_id, "generation": generation, "label": description, "search": description if search_label.is_empty() else search_label, "names": names.duplicate(),
		"tags": tags.duplicate(), "verbs": verbs.duplicate(), "distance": distance,
		"alignment": clampf(alignment, -1.0, 1.0)}
