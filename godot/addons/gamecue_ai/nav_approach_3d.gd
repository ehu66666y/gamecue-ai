extends RefCounted
## Physics-thread adapter for an upright, foot-origin CharacterBody3D.
## Ends at a preview. The host owns any action beyond that point.
const Policy := preload("res://addons/gamecue_ai/approach.gd")
const MAX_POINTS := 64
const MAX_CONTACTS := 16
const EPS := 0.001

var state: String:
	get: return _policy.state
var reason: String:
	get: return _reason
var distance: float:
	get: return _distance
var first_contact: float:
	get: return _first.get("at", 0.0)
var boundary_shapes: int:
	get: return _first.get("hits", {}).size()

var _policy := Policy.new()
var _reason := ""
var _revision := -1
var _body: CharacterBody3D
var _target: Node3D
var _goal := Vector3.ZERO
var _position := Vector3.ZERO
var _map := RID()
var _iteration := 0
var _points := PackedVector3Array()
var _arc := PackedFloat64Array()
var _next := 1
var _distance := 0.0
var _limit := 0.0
var _first := {}
var _probe := PhysicsShapeQueryParameters3D.new()
var _test := PhysicsTestMotionParameters3D.new()
var _result := PhysicsTestMotionResult3D.new()
var _capsule: CapsuleShape3D
var _height := 0.0
var _radius := 0.0
var _solid_mask := 0


func path() -> PackedVector3Array:
	return _points.duplicate()


func cancel() -> void:
	_abort("interrupted")


func _abort(why: String) -> bool:
	_policy.cancel()
	_reason = why
	return false


func _live(node: Variant) -> bool:
	return is_instance_valid(node) and node.is_inside_tree() and not node.is_queued_for_deletion()


func _body_shape() -> CapsuleShape3D:
	var owners := _body.get_shape_owners()
	if owners.size() != 1 or not _body.global_transform.is_finite():
		return null
	var owner: int = owners[0]
	if _body.is_shape_owner_disabled(owner) or _body.shape_owner_get_shape_count(owner) != 1:
		return null
	var shape := _body.shape_owner_get_shape(owner, 0) as CapsuleShape3D
	if shape == null or not is_finite(shape.radius) or shape.radius <= 0 or not is_finite(shape.height):
		return null
	var pose := _body.global_transform * _body.shape_owner_get_transform(owner)
	if not pose.is_finite() or absf(pose.basis.determinant() - 1.0) > EPS:
		return null
	if not pose.basis.is_equal_approx(pose.basis.orthonormalized()) or not pose.basis.y.is_equal_approx(Vector3.UP):
		return null
	if not (pose.origin - _body.global_position).is_equal_approx(Vector3.UP * shape.height * 0.5):
		return null
	return shape


func _plan(layers: int) -> bool:
	var params := NavigationPathQueryParameters3D.new()
	params.map = _map
	params.start_position = _position
	params.target_position = _goal
	params.navigation_layers = layers
	params.metadata_flags = NavigationPathQueryParameters3D.PATH_METADATA_INCLUDE_TYPES
	var result := NavigationPathQueryResult3D.new()
	NavigationServer3D.query_path(params, result)
	var route := result.path
	var types := result.path_types
	if route.size() < 2 or route.size() > MAX_POINTS or types.size() != route.size():
		return false
	# Partial paths and off-mesh links need host semantics. Never bridge a gap.
	if route[0].distance_to(_position) > EPS or route[-1].distance_to(_goal) > EPS:
		return false
	_points.append(_position)
	_arc.append(0.0)
	for i in route.size():
		if not route[i].is_finite() or types[i] != NavigationPathQueryResult3D.PATH_SEGMENT_TYPE_REGION:
			return false
		var length := _points[-1].distance_to(route[i])
		if length > 0.000001 and i > 0:
			_points.append(route[i])
			_arc.append(_arc[-1] + length)
	return _points.size() > 1 and is_finite(_arc[-1])


func _overlaps(space: PhysicsDirectSpaceState3D, feet: Vector3) -> Array:
	_probe.transform = Transform3D(Basis.IDENTITY, feet + Vector3.UP * (_height * 0.5))
	_probe.motion = Vector3.ZERO
	return space.intersect_shape(_probe, MAX_CONTACTS + 1)


func _contact(hits: Array, at: float) -> Dictionary:
	if hits.is_empty() or hits.size() > MAX_CONTACTS:
		return {}
	var snapshot := {}
	for hit in hits:
		var node := hit.collider as CollisionObject3D
		if not _live(node):
			return {}
		var owner := node.shape_find_owner(hit.shape)
		snapshot[[hit.rid, hit.shape]] = [hit.collider_id, node.global_transform, node.shape_owner_get_transform(owner)]
	return {"at": at, "hits": snapshot}


func _scan(space: PhysicsDirectSpaceState3D) -> Dictionary:
	# Identical segment origins keep cast fractions reproducible across frames.
	for i in range(1, _points.size()):
		var a := _points[i - 1]
		var b := _points[i]
		# cast_motion ignores shapes the probe is already inside.
		var hits := _overlaps(space, a)
		if not hits.is_empty():
			return _contact(hits, _arc[i - 1])
		_probe.motion = b - a
		var sweep := space.cast_motion(_probe)
		if sweep.size() != 2 or not (0.0 <= sweep[0] and sweep[0] <= sweep[1] and sweep[1] <= 1.0):
			return {}
		if sweep[0] < 1.0:
			# The unsafe fraction identifies the trigger. Only the safe fraction sets travel.
			hits = _overlaps(space, a.lerp(b, sweep[1]))
			if hits.is_empty():
				_probe.margin = EPS
				hits = _overlaps(space, a.lerp(b, sweep[1]))
				_probe.margin = 0.0
			return _contact(hits, lerpf(_arc[i - 1], _arc[i], sweep[0]))
	var end_hits := _overlaps(space, _points[-1])
	if not end_hits.is_empty():
		return _contact(end_hits, _arc[-1])
	return {"at": _arc[-1], "hits": {}}


## Call from physics after synchronizing the navigation map and trigger transforms.
## A revision identifies a single plan, including the goal generation and permissions.
func begin(body: CharacterBody3D, target: Node3D, revision: int, now_ms: int,
		story_mask: int, margin: float, opted_in: bool, delay_ms := 450, navigation_layers := 1) -> bool:
	if revision <= _revision:
		return _abort("stale")
	_revision = revision
	_points.clear()
	_arc.clear()
	_first = {}
	_distance = 0.0
	_next = 1
	_reason = ""
	if not opted_in or not Engine.is_in_physics_frame() or now_ms < 0 or delay_ms < 0:
		return _abort("not_ready")
	if not _live(body) or not _live(target) or body.get_world_3d() != target.get_world_3d():
		return _abort("missing")
	if story_mask <= 0 or story_mask > 0xffffffff or navigation_layers <= 0 or navigation_layers > 0xffffffff:
		return _abort("layers")
	if not is_finite(margin) or margin <= EPS:
		return _abort("no_clearance")
	_body = body
	_target = target
	_position = body.global_position
	_goal = target.global_position
	_capsule = _body_shape()
	if _capsule == null or not _goal.is_finite():
		return _abort("shape")
	_radius = _capsule.radius
	_height = _capsule.height
	_solid_mask = body.collision_mask
	_map = body.get_world_3d().navigation_map
	if not _map.is_valid():
		return _abort("map")
	_iteration = NavigationServer3D.map_get_iteration_id(_map)
	if _iteration == 0 or not _plan(navigation_layers):
		return _abort("path")
	_probe.shape = _capsule
	_probe.collision_mask = story_mask
	_probe.collide_with_bodies = true
	_probe.collide_with_areas = true
	_probe.exclude = [body.get_rid()]
	var space := body.get_world_3d().direct_space_state
	if space == null:
		return _abort("space")
	_first = _scan(space)
	if _first.is_empty():
		return _abort("uncertain")
	if not _policy.begin(revision, now_ms, _arc[-1], first_contact, margin, opted_in, delay_ms):
		return _abort("no_clearance")
	_limit = first_contact - margin
	return true


func _check(revision: int, uninterrupted: bool) -> bool:
	if not uninterrupted or not Engine.is_in_physics_frame():
		return _abort("interrupted")
	if revision != _revision:
		return _abort("stale")
	if not _live(_body) or not _live(_target) or _target.get_world_3d() != _body.get_world_3d():
		return _abort("missing")
	if _target.global_position != _goal or _body.global_position != _position:
		return _abort("moved")
	if _body_shape() != _capsule or _capsule.radius != _radius or _capsule.height != _height or _body.collision_mask != _solid_mask:
		return _abort("shape")
	var world := _body.get_world_3d()
	if world.navigation_map != _map or NavigationServer3D.map_get_iteration_id(_map) != _iteration:
		return _abort("replan")
	var space := world.direct_space_state
	if space == null or not _overlaps(space, _position).is_empty():
		return _abort("overlap")
	if _scan(space) != _first:
		return _abort("boundary_changed")
	return true


## Call once per physics tick, after processing cancellation. Returns actual displacement.
## A hitch cannot skip a corner. Unused distance is discarded, never carried into a later frame.
func advance(revision: int, now_ms: int, requested: float, uninterrupted := true) -> float:
	if state not in ["signal", "walking", "boundary"] or not _check(revision, uninterrupted):
		return 0.0
	var allowed := _policy.step(revision, now_ms, _distance, requested, true)
	if allowed <= 0.0:
		if state == "cancelled":
			_reason = "invalid_step"
		return 0.0
	var end := minf(_limit, _arc[_next])
	var next_distance := end if allowed >= end - _distance else _distance + allowed
	var a := _points[_next - 1]
	var b := _points[_next]
	var fraction := (next_distance - _arc[_next - 1]) / (_arc[_next] - _arc[_next - 1])
	var expected := a.lerp(b, fraction)
	var motion := expected - _position
	# A floor can cause sub-millimeter recovery even for flat horizontal motion.
	# Check the predicted displacement as well as collisions before touching the body.
	_test.from = _body.global_transform
	_test.motion = motion
	_test.margin = EPS
	if PhysicsServer3D.body_test_motion(_body.get_rid(), _test, _result) or _result.get_travel().distance_to(motion) > EPS:
		_abort("obstacle")
		return 0.0
	var hit := _body.move_and_collide(motion, false, _test.margin)
	var actual := _position.distance_to(_body.global_position)
	_position = _body.global_position
	if hit != null or _position.distance_to(expected) > EPS:
		_abort("deviation")
		return actual
	_distance = next_distance
	if _distance >= _arc[_next]:
		_next += 1
	_policy.step(revision, now_ms, _distance, 0.0, true)
	return actual
