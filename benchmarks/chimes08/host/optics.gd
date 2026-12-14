extends "res://main.gd"
## Exercise the same host against Godot's 2D physics space and GameCue sensor.
const Sensor := preload("res://addons/gamecue_ai/perception_sensor_2d.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")
const BLOCKERS := 8
var eyes_by_actor := {}
var points := []
var curtain: StaticBody2D
var stage: Node2D


func spawn_point(bell: Dictionary) -> Point:
	var point := Point.new()
	point.position = Vector2(bell.x * 30, 160)
	point.object_id = bell.info.id
	point.description = bell.info.label
	point.names.assign(bell.info.names)
	point.tags.assign(bell.info.tags)
	point.verbs.assign(bell.info.verbs)
	stage.add_child(point)
	# The node obtains an automatic generation on tree entry. Replays own this number.
	point.generation = bell.info.generation
	return point


func build() -> void:
	stage = Node2D.new()
	root.add_child(stage)
	for actor in SEATS:
		var eye := Sensor.new()
		eye.position = Vector2(SEATS[actor].x * 30, 0)
		eye.rotation = PI / 2
		eye.occluders = BLOCKERS
		eye.sight_range = 320
		eye.hearing_range = 320
		eye.field_of_view = 100
		stage.add_child(eye)
		eyes_by_actor[actor] = eye
	for bell in chimes:
		points.append(spawn_point(bell))
	curtain = StaticBody2D.new()
	curtain.collision_layer = BLOCKERS
	curtain.collision_mask = 0
	curtain.position = Vector2(-260, 80)
	var collision := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = Vector2(30, 8)
	collision.shape = shape
	curtain.add_child(collision)
	stage.add_child(curtain)


func observe(actor: String, pulse := false) -> Dictionary:
	clock += 1
	var person: Dictionary = listeners[actor]
	person.seq += 1
	var targets := points.filter(func(p): return denied.get(actor, "") != p.object_id)
	var noise := [points[0].global_position] if pulse else []
	return eyes_by_actor[actor].scan(person.eyes, actor, 1, revision, clock, person.seq, targets, noise, [])


func step() -> void:
	await physics_frame
	await physics_frame


func move_curtain(closed: bool) -> void:
	screen_down = closed
	curtain.position = Vector2(-60 if screen_down else -260, 80)
	revision += 1
	await step()


func measure() -> void:
	await step()
	var frame := observe("io", true)
	var cue := P.for_signal(frame)
	var line := local("Annotate willow", "记谱柳叶")
	var ticket := await propose("io", line)
	check("open", frame.items.size() == 2 and preview(ticket, W), {"cue": cue, "turn": summary(ticket)})
	await move_curtain(true)
	var hidden := observe("io", true)
	var blocked := P.for_signal(hidden)
	var other := observe("sol", true)
	check("actual_occlusion", hidden.items.size() == 1 and hidden.items[0].id == E \
			and other.items.size() == 2 and not confirm("io", ticket) and journal.is_empty(),
			{"blocked": blocked, "io": hidden.items.size(), "sol": other.items.size()})
	check("anonymous_when_blocked", blocked.direction == "unknown" and blocked.confidence * 2 == cue.confidence \
			and blocked.next == "listen" and blocked.items.is_empty())
	# A fresh independent sighting, from another seat behind the same screen.
	var fresh := await propose("sol", line)
	var accepted := confirm("sol", fresh)
	var completed := settle("sol", fresh)
	check("unobstructed_neighbour", preview(fresh, W) and accepted and completed \
			and journal == [["sol", W, 1]], {"offer": summary(fresh), "accepted": accepted, "committed": completed,
			"generation": points[0].generation, "observed": other.items[0].generation,
			"expected": chimes[0].info.generation, "current": summary(listeners.sol.stream.current())})
	await move_curtain(false)
	var turned := await propose("io", line)
	eyes_by_actor.io.rotation = -PI / 2
	await step()
	var lost := observe("io")
	check("turn_away", preview(turned, W) and lost.items.is_empty() and lost.next == "reobserve" \
			and not confirm("io", turned), {"next": lost.next, "confidence": lost.confidence})
	clock += 5
	var faded := observe("io")
	check("memory_expired", faded.items.is_empty() and faded.memory_count == 0 and faded.next == "abstain")
	eyes_by_actor.io.rotation = PI / 2
	await step()
	var pending := await propose("io", line)
	var approved := confirm("io", pending)
	denied.io = W
	revision += 1
	var struck := observe("io")
	check("permission_while_visible", approved and struck.items.size() == 1 and struck.items[0].id == E \
			and not settle("io", pending) and journal.size() == 1)
	denied.erase("io")
	revision += 1
	pending = await propose("io", line)
	approved = confirm("io", pending)
	points[0].queue_free()
	chimes[0].info.generation += 1
	points[0] = spawn_point(chimes[0])
	revision += 1
	await step()
	var swapped := observe("io")
	check("reused_label_and_id", approved and swapped.items.size() == 2 and swapped.items[0].generation == 2 \
			and not settle("io", pending) and journal.size() == 1)
	var second := await propose("io", line)
	check("reselect_replacement", preview(second, W) and confirm("io", second) and settle("io", second) \
			and journal == [["sol", W, 1], ["io", W, 2]], summary(second))


func run() -> void:
	for language in ["en", "zh-Hans"]:
		lang = language
		layout(2)
		if not start_world(true):
			quit(2)
			return
		build()
		await measure()
		stage.queue_free()
		await process_frame
		points.clear()
		eyes_by_actor.clear()
	print("CHIME_TOTAL ", JSON.stringify({"checked": checked, "failed": failed}))
	quit(1 if failed else 0)
