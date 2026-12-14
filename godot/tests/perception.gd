extends SceneTree
const P := preload("res://addons/gamecue_ai/perception.gd")
const Sensor := preload("res://addons/gamecue_ai/perception_sensor_2d.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
var checks := 0
var failures := 0
var effects := 0
var trace := PackedStringArray()


class CustomCatalog extends P.Catalog:
	func _init() -> void:
		# A subclass can replace the initializer. It does not own the built-in index.
		_owns = func(_row: Dictionary) -> bool: return true


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", message)


static func item(id := "red", generation := 1, distance := 3, verb := "bring") -> Dictionary:
	return {"id": id, "generation": generation, "label": id, "verbs": [verb], "tags": ["umbrella"],
		"names": [id], "distance": distance, "alignment": 1}


func step(p: P, tick: int, evidence: Array, allowed: Array, expected: String, revision := 0) -> Dictionary:
	var frame := p.sample("mei", 1, revision, tick, trace.size(), evidence, allowed)
	var row := "%s/%s/%s/%d/%d/%d" % [frame.next, frame.reason, frame.direction, frame.confidence, frame.age, frame.items.size()]
	check(frame.valid and row == expected, "Step %d got %s expected %s" % [trace.size(), row, expected])
	for cue in frame.cues:
		check(cue.size() == 3 and cue.has("kind") and cue.has("direction") and cue.has("strength"), "Identity in cue")
	trace.append(row)
	return frame


# See tests/perception/Program.cs for the same ordered events in C#.
func walk() -> void:
	var p := P.new("mei", 1, 4, 2)
	var a := item()
	var b := item("red", 2)
	var seen := P.sight(a, 90, "left")
	step(p, 10, [P.sound("right", 20)], [a], "listen/sound/unknown/20/0/0")
	step(p, 11, [P.sound("left", 65), P.sound("right", 55)], [a], "ask/conflicting_cues/unknown/0/0/0")
	step(p, 12, [P.proximity("left", 70), P.sound("left", 65)], [a], "reobserve/proximity/left/70/0/0")
	step(p, 13, [P.sight(a, 69, "front")], [a], "reobserve/glimpse/front/69/0/0")
	var fresh := step(p, 14, [seen], [a], "preview/fresh_sight/left/90/0/1")
	step(p, 14, [seen], [], "reobserve/last_seen/left/90/0/0")
	check(not p.is_current(fresh, "mei", 1, 0, 14, 4), "Same tick refresh")
	step(p, 15, [seen], [b], "reobserve/last_seen/left/68/1/0")
	step(p, 16, [P.sound("unknown", 80)], [b], "listen/sound/unknown/80/0/0")
	step(p, 17, [], [b], "reobserve/last_seen/left/23/3/0")
	step(p, 18, [], [b], "abstain/no_evidence/unknown/0/0/0")
	var simultaneous := step(p, 19, [P.sight(b), P.sound("right", 80)], [b], "preview/fresh_sight/unknown/100/0/1")
	var advice := P.for_signal(simultaneous)
	check(advice.next == "listen" and advice.direction == "right" and advice.items.is_empty(), "Signal bound to visible ID")
	step(p, 20, [seen, P.sight(b)], [b], "ask/conflicting_sight/unknown/0/0/0")
	step(p, 21, [], [b], "abstain/no_evidence/unknown/0/0/0", 1)
	print("PERCEPTION_TRACE ", " ".join(trace))


func boundaries() -> void:
	var p := P.new("mei", 2)
	var a := item()
	a["private_key"] = "do_not_share"
	var sight := [P.sight(a)]
	var frame := p.sample("mei", 2, 5, 90, 1, sight, [a])
	check(frame.valid and p.is_current(frame, "mei", 2, 5, 90, 1), "Fresh")
	check(not p.is_current(frame.duplicate(true), "mei", 2, 5, 90, 1), "Copied receipt")
	check(not p.is_current(frame, "mei", 2, 5, 91, 1), "Wrong tick")
	check(not p.sample("lin", 2, 5, 90, 2, sight, [a]).valid, "Foreign actor")
	check(not p.sample("mei", 1, 5, 90, 2, sight, [a]).valid, "Cross-save")
	check(not p.sample("mei", 2, 4, 91, 2, sight, [a]).valid, "Prior revision")
	check(not p.sample("mei", 2, 6, 89, 2, sight, [a]).valid, "Clock rewind")
	check(not p.sample("mei", 2, 5, 91, 1, sight, [a]).valid, "Replayed sequence")
	check(p.is_current(frame, "mei", 2, 5, 90, 1), "Old packet corrupted new frame")
	check(frame.is_read_only() and frame.items.is_read_only() and frame.items[0].is_read_only() \
		and frame.items[0].verbs.is_read_only(), "Read-only public output")
	check(not JSON.stringify(frame).contains("do_not_share"), "Private item field")
	a.verbs[0] = "visit"
	check(frame.items[0].verbs == ["bring"] and sight[0].item.verbs == ["bring"], "Aliased input")
	a.verbs[0] = "bring"
	check(not p.sample("mei", 2, 5, 90, 2, sight, [a, a]).valid and not p.is_current(frame, "mei", 2, 5, 90, 1),
		"Broken refresh left last frame current")
	check(not p.sample("mei", 2, 5, 90, 2, sight, [a]).valid, "Malformed sequence replay")
	check(not p.reset(2) and not p.reset(1) and p.reset(3), "Save reset")
	check(p.sample("mei", 3, 0, 0, 0, [], [a]).next == "abstain", "Carried memory across saves")
	check(not p.sample("mei", 2, 9, 100, 10, sight, [a]).valid, "Old save")
	check(not p.sample("mei", 3, 0, 1, 1, [null], [a]).valid, "Null pulse")
	var over := []
	over.resize(129)
	check(not p.sample("mei", 3, 0, 1, 2, [], over).valid, "Too many items")
	over.fill(sight[0])
	check(not p.sample("mei", 3, 0, 1, 3, over, [a]).valid, "Too many sights")
	var noise := []
	noise.resize(32)
	noise.fill(P.sound("left", 20))
	var faint := p.sample("mei", 3, 0, 1, 4, noise, [a])
	check(faint.confidence == 20 and faint.direction == "unknown" and faint.items.is_empty(), "Noise amplification")
	check(not p.sample("mei", 3, 0, 1, 5, noise + [noise[0]], [a]).valid, "Too many cues")
	check(p.sample("mei", 3, 0, 1, 6, sight, [item("red", 1, 4)]).items.is_empty(), "Moved")
	check(p.sample("mei", 3, 0, 1, 7, sight, [item("red", 1, 3, "visit")]).items.is_empty(), "Capability changed")
	check(p.sample("mei", 3, 0, 1, 8, sight, [item("blue")]).items.is_empty(), "Wrong ID")
	check(p.sample("mei", 3, 0, 1, 9, [], [a]).next == "abstain", "Denied evidence entered memory")
	var same := p.sample("mei", 3, 0, 1, 10, [P.sight(item(), 71), P.sight(item(), 81)], [a])
	check(same.items.size() == 1 and same.confidence == 81 and same.memory_count == 1, "Repeated sight")
	check(p.sample("mei", 3, 0, 1, 11, [P.sight(a, 80, "left"), P.sight(a, 80, "right")], [a]).items.is_empty(),
		"Contradictory sight")
	check(p.sample("mei", 3, 0, 9223372036854775807, 9223372036854775807, [], []).next == "abstain", "Overflow")
	check(not P.new("mei", 0).sample("mei", 0, 0, 1, 1, sight, [a]).valid, "Invalid epoch")
	check(P.sound("vault.key", 80).is_empty(), "Free-form signal")
	var clean := P.new("mei", 1)
	var hidden := item("hidden.chest")
	for kind in ["sound", "proximity", "glimpse", "sight"]:
		var raw := {"kind": kind, "strength": 25, "direction": "left", "id": hidden.id, "item": hidden, "position": Vector2(0, 42)}
		var pulse := clean.sample("mei", 1, 0, 0, ["sound", "proximity", "glimpse", "sight"].find(kind), [raw], [hidden])
		check(pulse.valid and not JSON.stringify(pulse).contains("hidden.chest") and pulse.direction == "unknown" \
			and pulse.cues[0].size() == 3, "Raw pulse disclosed ID or position")
	check(not clean.sample("mei", 1, 0, 1, 4, [{"kind": "sound", "strength": INF, "direction": "left"}], []).valid, "Infinite level")
	check(not clean.sample("mei", 1, 0, 1, 5, [], [{"id": "item"}]).valid, "Malformed live item")
	var recent := P.new("mei", 1, 12, 1)
	var blue := item("blue")
	var both := recent.sample("mei", 1, 0, 1, 1, [P.sight(a, 100, "left"), P.sight(blue, 72, "right")], [blue, a])
	check(both.next == "ask" and both.items.size() == 2 and both.items[0].id == "red" and both.memory_count == 1, "Order and cap")
	check(recent.sample("mei", 1, 0, 2, 2, [], []).direction == "right", "Oldest memory evicted")
	var forgetful := P.new("mei", 1, 12, 0)
	forgetful.sample("mei", 1, 0, 0, 0, sight, [a])
	check(forgetful.sample("mei", 1, 0, 1, 1, [], []).next == "abstain", "Disabled memory")


func catalog_and_memory() -> void:
	var catalog := P.Catalog.new()
	var native := catalog.prepare(item())
	check(is_same(P.sight(native, 91, "left", catalog).item, native), "Registered immutable record reused")
	var other := CustomCatalog.new()
	check(P.sight({"id": "red"}, 91, "left", other).is_empty(), "Subclass bypassed validation")
	var source := item()
	source.private_key = "private"
	var projected := P.sight(source, 91, "left", other)
	check(projected.item.is_read_only() and not projected.item.has("private_key"), "Subclass projection")
	var a := item("a")
	var b := item("b")
	var c := item("c")
	var d := item("d")
	var p := P.new("mei", 1, 4, 2)
	p.sample("mei", 1, 0, 0, 0, [P.sight(native, 100, "front")], [native])
	var evidence := [P.sight(a, 100, "front"), P.sight(b, 72, "left"), P.sight(c, 84, "right"),
		P.sight(b, 92, "left"), P.sight(d, 100, "front")]
	var fresh := p.sample("mei", 1, 0, 1, 1, evidence, [d, c, b, a])
	check(fresh.memory_count == 2 and fresh.items.size() == 4 and fresh.items[1].id == "b",
		"Duplicate sightings retain first position")
	var limited := p.sample("mei", 1, 0, 2, 2, evidence, [c, b, a])
	check(limited.items.size() == 3 and limited.memory_count == 2, "Only agreed sightings enter bounded history")
	var recall := p.sample("mei", 1, 0, 3, 3, [], [])
	check(recall.direction == "left" and recall.confidence == 69 and recall.items.is_empty(),
		"Latest accepted suffix retains strongest duplicate without its target")
	p.sample("mei", 1, 0, 4, 4, [P.sight(c, 71, "right")], [c])
	var expired := p.sample("mei", 1, 0, 6, 5, [], [])
	check(expired.direction == "right" and expired.memory_count == 1 and expired.confidence == 36,
		"Partial refresh after full history preserves expiry")


func physics() -> void:
	var sensor := Sensor.new()
	sensor.sight_range = 100
	sensor.hearing_range = 100
	sensor.proximity_range = 10
	sensor.occluders = 8
	root.add_child(sensor)
	var wall := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	shape.shape = RectangleShape2D.new()
	shape.shape.size = Vector2(4, 12)
	wall.position = Vector2(10, 0)
	wall.collision_layer = 8
	wall.add_child(shape)
	root.add_child(wall)
	var point := Point.new()
	point.object_id = "hidden.chest"
	point.description = "Cabinet"
	point.verbs = ["open"]
	point.position = Vector2(20, 0)
	root.add_child(point)
	await physics_frame
	var p := P.new("mei", 1)
	var hidden := sensor.scan(p, "mei", 1, 0, 1, 1, [point], [point.position])
	check(hidden.next == "listen" and hidden.direction == "unknown" and hidden.confidence == 40, "Wall muffles and obscures")
	check(hidden.items.is_empty() and not JSON.stringify(hidden).contains(point.object_id), "Wall leaks identity")
	check(sensor.hear(Vector2(100, 0)).is_empty() and sensor.nearby(Vector2(0, -10)).is_empty(), "Cutoff")
	check(sensor.nearby(Vector2(0, -2)).direction == "left", "Proximity")
	check(sensor.see(item(), Vector2(-5, 0), true).is_empty(), "Behind")
	check(sensor.see(item(), Vector2(45, -60), false).is_empty(), "Permission")
	check(sensor.see(item(), Vector2(NAN, 0), true).is_empty(), "NaN position")
	point.position = Vector2(30, -40)
	var visible := sensor.scan(p, "mei", 1, 0, 2, 2, [point])
	check(visible.next == "preview" and visible.items[0].distance == 50 and visible.direction == "left", "Unobstructed")
	var generation: int = visible.items[0].generation
	sensor.rotation = PI
	var behind := sensor.scan(p, "mei", 1, 0, 3, 3, [point])
	check(behind.items.is_empty() and behind.reason == "last_seen" and not JSON.stringify(behind).contains(point.object_id),
		"Lost sight after turning")
	sensor.rotation = 0
	point.position = Vector2(48, -64)
	var far := sensor.scan(p, "mei", 1, 0, 4, 4, [point])
	check(far.reason == "glimpse" and far.items.is_empty() and not JSON.stringify(far).contains(point.object_id), "Far silhouette")
	point.position = Vector2(30, -40)
	point.enabled = false
	check(sensor.scan(p, "mei", 1, 0, 5, 5, [point]).items.is_empty(), "Disabled")
	point.enabled = true
	point.visible = false
	check(sensor.scan(p, "mei", 1, 0, 6, 6, [point]).items.is_empty(), "Hidden")
	point.visible = true
	root.remove_child(point)
	check(sensor.scan(p, "mei", 1, 0, 7, 7, [point]).items.is_empty(), "Removed")
	root.add_child(point)
	var reused := sensor.scan(p, "mei", 1, 0, 8, 8, [point])
	check(reused.items[0].generation != generation, "Pooled node kept former identity")
	point.queue_free()
	check(sensor.scan(p, "mei", 1, 0, 9, 9, [point]).items.is_empty(), "Pending deletion")
	await physics_frame
	check(sensor.scan(p, "mei", 1, 0, 10, 10, [point]).items.is_empty(), "Deleted node")
	sensor.position = wall.position
	check(sensor.see(item(), Vector2(12, 0), true).is_empty(), "Origin inside wall")
	sensor.queue_free()
	wall.queue_free()


static func guard(command: Dictionary, frame: Dictionary) -> String:
	if not frame.valid or frame.actor != command.actor or frame.epoch != command.epoch or frame.tick != command.tick:
		return "stale"
	for target in frame.items:
		if target.id == command.target and target.generation == command.generation and command.verb in target.verbs:
			return ""
	return "unavailable"


func apply(_command: Dictionary) -> bool:
	effects += 1
	return true


func turns() -> void:
	var p := P.new("mei", 1)
	var ledger := Ledger.new()
	ledger.reset(1)
	var a := item()
	var b := item("blue")
	var live := [a, b]
	var pulses := [P.sight(a), P.sight(b)]
	for i in 3:
		var tick := 3 * i
		var first := p.sample("mei", 1, i, tick, tick, pulses, live)
		var observation := ledger.observe("mei", tick, first.items)
		check(ledger.propose("mei", observation.token, tick, "bring", ["red"]).state == "preview", "Preview")
		var confirm := p.sample("mei", 1, i, tick + 1, tick + 1, pulses, [b] if i == 0 else live)
		var result := ledger.confirm("mei", observation.token, tick + 1, guard.bind(confirm))
		check(result.state == ("blocked" if i == 0 else "running"), "Recheck visibility on confirm")
		if result.state != "running":
			continue
		var settle := p.sample("mei", 1, i, tick + 2, tick + 2, pulses, [item("red", 2), b] if i == 1 else live)
		var end := ledger.settle("mei", observation.token, tick + 2, guard.bind(settle), apply)
		check(end.state == ("failed" if i == 1 else "succeeded"), "Recheck generation on settlement")
	check(effects == 1, "Only a confirmed, still-visible target succeeds")


func budget() -> void:
	var p := P.new("mei", 1, 12, 32)
	var allowed := []
	var evidence := []
	for i in 128:
		allowed.append(item("item%d" % i))
		evidence.append(P.sight(allowed[-1]))
	for i in 32:
		evidence.append(P.sound())
	var us := []
	var frame := {}
	for i in 550:
		var start := Time.get_ticks_usec()
		frame = p.sample("mei", 1, 0, i, i, evidence, allowed)
		if i >= 50:
			us.append(Time.get_ticks_usec() - start)
	check(frame.valid and frame.items.size() == 128 and frame.memory_count == 32 and frame.cues.size() == 32, "Maximal batch")
	us.sort()
	print("PERCEPTION_BUDGET 128 sights + 32 cues, 500 samples, P95 ", us[474], " us")


func run() -> void:
	walk()
	boundaries()
	catalog_and_memory()
	await physics()
	turns()
	budget()
	print("PERCEPTION_OK ", checks, " failures=", failures)
	quit(1 if failures else 0)
