extends Node2D
## Attach at the actor's eye. Global +X is forward. Scan in a physics step.
## The mask should contain blockers only, excluding the actor and target points.
const P := preload("res://addons/gamecue_ai/perception.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")

@export var sight_range := 320.0
@export_range(1, 360) var field_of_view := 120.0
@export var hearing_range := 480.0
@export var proximity_range := 32.0
@export_flags_2d_physics var occluders := 1


func _active() -> bool:
	return is_inside_tree() and not is_queued_for_deletion() and global_position.is_finite() \
		and is_finite(global_rotation) and is_finite(sight_range) and sight_range >= 0.0 \
		and is_finite(hearing_range) and hearing_range >= 0.0 and is_finite(proximity_range) \
		and proximity_range >= 0.0 and field_of_view > 0.0 and field_of_view <= 360.0


func _blocked(source: Vector2) -> bool:
	if occluders == 0:
		return false
	var query := PhysicsRayQueryParameters2D.create(global_position, source, occluders)
	query.hit_from_inside = true
	query.collide_with_areas = true
	return not get_world_2d().direct_space_state.intersect_ray(query).is_empty()


func _sector(offset: Vector2) -> String:
	var axis := Vector2.RIGHT.rotated(global_rotation)
	var right := axis.cross(offset)
	if absf(right) > 0.35 * offset.length():
		return "left" if right < 0.0 else "right"
	return "front" if axis.dot(offset) > 0.0 else "unknown"


## Returns {} if unseen. A far silhouette supplies evidence but its item is {}.
func see(item: Dictionary, source: Vector2, allowed: bool) -> Dictionary:
	if not allowed or not _active() or sight_range == 0.0 or not source.is_finite():
		return {}
	var offset := source - global_position
	var distance := offset.length()
	if distance > sight_range:
		return {}
	var axis := Vector2.RIGHT.rotated(global_rotation)
	var alignment := clampf(axis.dot(offset) / distance, -1.0, 1.0) if distance > 0.0 else 1.0
	var minimum := 0.0 if field_of_view == 180.0 else cos(deg_to_rad(field_of_view / 2.0))
	if alignment < minimum or _blocked(source):
		return {}
	var strength := 100 - int(distance / sight_range * 40.0)
	var direction := _sector(offset)
	if strength < P.CLEAR:
		return {"item": {}, "evidence": P.glimpse(direction, strength)}
	var view := {"id": item.get("id"), "generation": item.get("generation"), "label": item.get("label"),
		"search": item.get("search", item.get("label")), "verbs": item.get("verbs"), "tags": item.get("tags"),
		"names": item.get("names"), "distance": distance, "alignment": alignment}
	var pulse := P.sight(view, strength, direction)
	return {} if pulse.is_empty() else {"item": pulse.item, "evidence": pulse}


func _sense(source: Vector2, strength: int, radius: float, audio: bool) -> Dictionary:
	if not _active() or not source.is_finite() or strength < 1 or strength > 100:
		return {}
	var offset := source - global_position
	var distance := offset.length()
	if distance >= radius:
		return {}
	var level := int(strength * (1.0 - distance / radius))
	var direction := _sector(offset)
	if _blocked(source):
		level = level >> 1
		direction = "unknown"
	if level < 1:
		return {}
	return P.sound(direction, level) if audio else P.proximity(direction, level)


## Supply actual sound or proximity pulses only. No position or identity enters the resulting cue.
func hear(source: Vector2, strength := 100) -> Dictionary:
	return _sense(source, strength, hearing_range, true)


func nearby(source: Vector2, strength := 100) -> Dictionary:
	return _sense(source, strength, proximity_range, false)


## Use with smart_object.gd. The host removes blocked or forbidden points before this call.
func scan(belief: P, actor: String, epoch: int, revision: int, tick: int, sequence: int,
		permitted_points: Array, sound_positions: Array = [], proximity_positions: Array = []) -> Dictionary:
	if not _active() or permitted_points.size() > P.MAX_ITEMS or sound_positions.size() + proximity_positions.size() > P.MAX_CUES:
		return belief.sample(actor, epoch, revision, tick, sequence, [null], [])
	var evidence := []
	var live := []
	for point in permitted_points:
		if typeof(point) != TYPE_OBJECT or not is_instance_valid(point) or not point is Point \
				or not point.is_inside_tree() or point.get_world_2d() != get_world_2d() or not point.global_position.is_finite():
			continue
		var item: Dictionary = point.sample(global_position, Vector2.RIGHT.rotated(global_rotation), sight_range)
		if item.is_empty():
			continue
		var pulse := see(item, point.global_position, true)
		if pulse.is_empty():
			continue
		evidence.append(pulse.evidence)
		if not pulse.item.is_empty():
			live.append(pulse.item)
	for channel in 2:
		var position_list := sound_positions if channel == 0 else proximity_positions
		for source in position_list:
			if not source is Vector2:
				return belief.sample(actor, epoch, revision, tick, sequence, [null], [])
			var pulse := hear(source) if channel == 0 else nearby(source)
			if not pulse.is_empty():
				evidence.append(pulse)
	return belief.sample(actor, epoch, revision, tick, sequence, evidence, live)
