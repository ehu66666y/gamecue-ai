extends SceneTree
## A real L-shaped navigation region, Area3D story triggers and a capsule character.
const Approach := preload("res://addons/gamecue_ai/nav_approach_3d.gd")
const HOME := Vector3(-5, 0, 0)
const GOAL := Vector3(-1, 0, 5)
const GATE := Vector3(-1.5, 0.9, 3.5)
const STORY := 4
const MARGIN := 0.25
var stage := Node3D.new()
var actor := CharacterBody3D.new()
var target := Marker3D.new()
var region := NavigationRegion3D.new()
var capsule := CapsuleShape3D.new()
var gate: Area3D
var checks := 0
var failures := 0
var entered := 0
var driver := Approach.new()
var generation := 0
var clock_ms := 1000


func check(value: bool, label: String) -> void:
	checks += 1
	if not value:
		failures += 1
		printerr("FAIL: ", label)


func _initialize() -> void:
	_run.call_deferred()


func _shape(node: CollisionObject3D, resource: Shape3D, center := Vector3.ZERO) -> void:
	var collider := CollisionShape3D.new()
	collider.position = center
	collider.shape = resource
	node.add_child(collider)


func _trigger(where: Vector3) -> Area3D:
	var area := Area3D.new()
	area.position = where
	area.collision_layer = STORY
	area.collision_mask = 1
	var box := BoxShape3D.new()
	box.size = Vector3(3, 2, 0.04)
	_shape(area, box)
	area.body_entered.connect(func(_body: Node3D): entered += 1)
	stage.add_child(area)
	return area


func _solid(where: Vector3, size: Vector3, layer := 2) -> StaticBody3D:
	var wall := StaticBody3D.new()
	wall.position = where
	wall.collision_layer = layer
	var box := BoxShape3D.new()
	box.size = size
	_shape(wall, box)
	stage.add_child(wall)
	return wall


func _level() -> void:
	root.add_child(stage)
	_solid(Vector3(0, -0.5, 0), Vector3(20, 1, 20))
	var mesh := NavigationMesh.new()
	mesh.vertices = PackedVector3Array([
		Vector3(-6, 0, -1), Vector3(-6, 0, 1), Vector3(-2, 0, 1), Vector3(-2, 0, -1),
		Vector3(0, 0, 1), Vector3(0, 0, -1), Vector3(-2, 0, 6), Vector3(0, 0, 6)])
	mesh.add_polygon(PackedInt32Array([0, 1, 2, 3]))
	mesh.add_polygon(PackedInt32Array([3, 2, 4, 5]))
	mesh.add_polygon(PackedInt32Array([2, 6, 7, 4]))
	region.navigation_mesh = mesh
	stage.add_child(region)
	actor.position = HOME
	actor.collision_layer = 1
	actor.collision_mask = 2
	capsule.radius = 0.35
	capsule.height = 1.8
	_shape(actor, capsule, Vector3.UP * 0.9)
	stage.add_child(actor)
	target.position = GOAL
	stage.add_child(target)
	gate = _trigger(GATE)


func _start() -> bool:
	generation += 1
	clock_ms += 20
	return driver.begin(actor, target, generation, clock_ms, STORY, MARGIN, true, 0)


func _blocked(why: String) -> void:
	var before := actor.position
	var moved := driver.advance(generation, clock_ms, 100)
	check(moved == 0 and actor.position == before and driver.state == "cancelled" and driver.reason == why,
		"expected " + why + ", got " + driver.reason)


func _dynamic() -> void:
	actor.position = HOME
	await physics_frame
	check(_start(), "initial generation")
	check(driver.advance(generation, clock_ms, 0.4) > 0, "started before gate moved")
	gate.position.z -= 1.0
	await physics_frame
	_blocked("boundary_changed")
	check(not driver.begin(actor, target, generation, clock_ms, STORY, MARGIN, true), "cannot replay same generation")
	check(_start(), "fresh plan after gate moved")
	gate.position.x += 0.1 # Same depth and width. The transform still changed.
	await physics_frame
	_blocked("boundary_changed")
	check(_start(), "new world snapshot")
	gate.queue_free()
	gate = _trigger(gate.position)
	await physics_frame
	await physics_frame
	_blocked("boundary_changed")
	gate.position = GATE
	var duplicate := _trigger(GATE)
	await physics_frame
	await physics_frame
	check(_start() and driver.boundary_shapes == 2, "two superimposed story areas")
	duplicate.queue_free()
	await physics_frame
	await physics_frame
	_blocked("boundary_changed")
	gate.position = actor.position + Vector3.UP * 0.9
	await physics_frame
	await physics_frame
	check(not _start() and driver.reason == "no_clearance" and entered > 0, "initial overlap including a physical signal")
	gate.position = GATE
	await physics_frame
	check(_start(), "new plan after clearing overlap")
	gate.position = actor.position + Vector3.UP * 0.9
	await physics_frame
	_blocked("overlap")
	gate.position = GATE
	actor.position = HOME
	await physics_frame
	check(_start(), "preflight before inserting a new boundary")
	var volume := _solid(Vector3(-3.5, 0.9, 0.5), Vector3(0.04, 2, 1.5), STORY)
	await physics_frame
	_blocked("boundary_changed")
	check(_start() and driver.first_contact < 1.3, "earlier static story volume beats the distant area")
	check(driver.advance(generation, clock_ms, 40) < 1.1 and driver.state == "boundary", "static volume stops a hitch")
	volume.queue_free()
	actor.position = HOME
	await physics_frame
	await physics_frame


func _interruptions() -> void:
	check(_start(), "manual override")
	check(driver.advance(generation, clock_ms, 50, false) == 0 and driver.state == "cancelled" and actor.position == HOME,
		"cancel and departure on the same tick")
	check(_start(), "explicit cancel")
	driver.cancel()
	check(driver.advance(generation, clock_ms, 1) == 0 and actor.position == HOME, "no motion after cancellation")
	check(_start(), "generation check")
	check(driver.advance(generation + 1, clock_ms, 1) == 0 and driver.reason == "stale", "generation changed")
	check(_start(), "backward time")
	check(driver.advance(generation, clock_ms - 1, 1) == 0 and driver.state == "cancelled", "clock cannot rewind")
	check(_start(), "target changes")
	target.position.x += 0.25
	_blocked("moved")
	target.position = GOAL
	check(_start(), "target generation")
	target.queue_free()
	target = Marker3D.new()
	target.position = GOAL
	stage.add_child(target)
	await physics_frame
	await physics_frame
	_blocked("missing")
	check(_start(), "replacement marker requires fresh plan")
	actor.position.x += 0.02
	_blocked("moved")
	actor.position = HOME
	await physics_frame
	check(_start(), "actor changes shape")
	var before := driver.first_contact
	capsule.radius = 0.6
	await physics_frame
	_blocked("shape")
	check(_start() and driver.first_contact < before - 0.2, "wider capsule stops earlier")
	capsule.radius = 0.35
	await physics_frame
	check(_start(), "obstacle preflight")
	var obstacle := _solid(Vector3(-3.5, 0.9, 0.5), Vector3(0.08, 2, 1.5))
	await physics_frame
	_blocked("obstacle")
	obstacle.queue_free()
	target.position = Vector3(40, 0, 50)
	await physics_frame
	check(not _start() and driver.reason == "path", "partial path never counts as arrival")
	target.position = GOAL
	generation += 1
	check(not driver.begin(actor, target, generation, clock_ms, STORY, MARGIN, false), "no opt-in")


func _replan(map: RID) -> void:
	check(_start(), "before remeshing")
	var original := NavigationServer3D.map_get_iteration_id(map)
	var replacement := region.navigation_mesh.duplicate() as NavigationMesh
	var vertices := replacement.vertices
	vertices[2].z = 0.5
	replacement.vertices = vertices
	region.navigation_mesh = replacement
	for i in 30:
		await physics_frame
		if NavigationServer3D.map_get_iteration_id(map) != original:
			break
	_blocked("replan")
	check(_start(), "fresh generation after navmesh update")
	var points := driver.path()
	check(points.size() == 3 and is_equal_approx(points[1].z, 0.5), "uses the new corner")
	if points.size() == 3:
		points[1] = Vector3.ZERO
		check(driver.path()[1] != points[1], "returned path cannot alter the current plan")
	var baseline := entered
	var measured := 0.0
	for i in 80:
		await physics_frame
		clock_ms += 17
		measured += driver.advance(generation, clock_ms, 0.11)
		if driver.state != "walking":
			break
	check(driver.state == "boundary" and entered == baseline and measured > 4, "small steps stop without entering")
	check(absf(measured - driver.distance) < 0.001 and absf(driver.distance + MARGIN - driver.first_contact) < 0.001,
		"measured displacement matches the planned arc and margin")
	print("NAV replanned=", driver.path(), " travelled=", measured, " state=", driver.state, " reason=", driver.reason)


func _endpoints(map: RID) -> void:
	actor.position = HOME
	gate.queue_free()
	# The straight chord would hit this volume. The walkable route bends around it.
	_solid(Vector3(-3, 0.9, 2.5), Vector3(0.1, 2, 0.1), STORY)
	await physics_frame
	await physics_frame
	check(_start() and driver.boundary_shapes == 0, "ignore a chord-only trigger")
	driver.advance(generation, clock_ms, 100)
	await physics_frame
	driver.advance(generation, clock_ms + 17, 100)
	check(driver.state == "boundary" and absf(actor.position.distance_to(GOAL) - MARGIN) < 0.001,
		"unguarded endpoint still requires handoff")
	actor.position = HOME
	var link := NavigationLink3D.new()
	link.start_position = HOME
	link.end_position = GOAL
	link.travel_cost = 0.0
	var original := NavigationServer3D.map_get_iteration_id(map)
	stage.add_child(link)
	for i in 30:
		await physics_frame
		if NavigationServer3D.map_get_iteration_id(map) != original:
			break
	check(NavigationServer3D.map_get_path(map, HOME, GOAL, true).size() == 2, "off-mesh shortcut present")
	check(not _start() and driver.reason == "path", "off-mesh link needs its own host action")


func _run() -> void:
	_level()
	await physics_frame
	var map := stage.get_world_3d().navigation_map
	for i in 30:
		if NavigationServer3D.map_get_iteration_id(map) > 0 and NavigationServer3D.map_get_closest_point_owner(map, HOME).is_valid():
			break
		await physics_frame
	await physics_frame
	var plan := Approach.new()
	check(plan.begin(actor, target, 1, 0, STORY, MARGIN, true), "valid route: " + plan.reason)
	var points := plan.path()
	print("NAV route=", points, " contact=", plan.first_contact, " reason=", plan.reason)
	check(points.size() == 3 and points[1].is_equal_approx(Vector3(-2, 0, 1)), "navmesh bend")
	check(plan.boundary_shapes == 1, "trigger identity")
	check(plan.advance(1, 449, 100) == 0 and actor.position == HOME, "wind-up")
	await physics_frame
	check(plan.advance(1, 450, 100) > 0 and actor.position.is_equal_approx(Vector3(-2, 0, 1)), "no corner cut")
	await physics_frame
	check(plan.advance(1, 466, 100) > 0 and plan.state == "boundary", "stop at first boundary")
	await physics_frame
	var gap := GATE.z - 0.02 - actor.position.z - capsule.radius
	print("NAV stop=", actor.position, " gap=", gap, " state=", plan.state, " reason=", plan.reason)
	check(gap >= 0.235 and gap < 0.28 and entered == 0, "capsule plus path margin")
	check(plan.advance(1, 483, 100) == 0 and plan.state == "boundary", "no implicit crossing")
	await _dynamic()
	await _interruptions()
	await _replan(map)
	await _endpoints(map)
	print("GAMECUE_NAV checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)
