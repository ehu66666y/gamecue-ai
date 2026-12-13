extends SceneTree
const World := preload("res://demo/cabin_world.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")
var w := World.new()
var checks := 0
var failures := 0
var report := {"physics": [], "language": []}
var applied := 0


func check(value: bool, message: String) -> void:
	checks += 1
	if not value:
		failures += 1
		printerr("FAIL: ", message)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	root.add_child(w)
	await physics_frame
	var trigger := StaticBody2D.new()
	var box := CollisionShape2D.new()
	box.shape = RectangleShape2D.new()
	box.shape.size = Vector2(20, 20)
	trigger.position = Vector2(50, 30)
	trigger.collision_layer = 8
	trigger.add_child(box)
	w.add_child(trigger)
	var point := Point.new()
	point.occluders = 8
	point.position = Vector2(100, 30)
	w.add_child(point)
	await physics_frame
	check(point.sample(Vector2(0, 30), Vector2.RIGHT, 110).is_empty(), "Real occlusion ray")
	check(not point.sample(Vector2(80, 30), Vector2.RIGHT, 110).is_empty(), "Visible on same side")
	check(point.sample(Vector2(80, 30), Vector2.RIGHT, 5).is_empty(), "Range")
	check(point.sample(Vector2(80, 30), Vector2.RIGHT, 110, false).is_empty(), "Permission")
	point.queue_free()
	trigger.queue_free()
	ledger()
	await exercise()
	var input_path := OS.get_environment("GAMECUE_CABIN_CASES")
	if not input_path.is_empty():
		var inputs: Array = JSON.parse_string(FileAccess.get_file_as_string(input_path))
		for loft in [false, true]:
			var save := w.save_state()
			save.variant = loft
			save.inventory = []
			w.restore(save)
			for i in inputs.size():
				var trial: Array = inputs[i]
				w.focus = w._key(trial[2]) if trial.size() == 3 else ""
				var start := Time.get_ticks_usec()
				var result := await w.ask(trial[0])
				var us := Time.get_ticks_usec() - start
				var actual: String = result.target.get_slice(".", 1) if result.has("target") and "." in result.target else result.get("target", result.state)
				report.language.append([loft, i, trial[1], actual, us])
				check(actual == trial[1], "Bilingual case %d expected %s got %s" % [i, trial[1], actual])
	print("GAMECUE_CABIN ", JSON.stringify({"checks": checks, "failures": failures, "records": report}))
	quit(1 if failures else 0)


func ledger() -> void:
	var s := Ledger.new()
	check(s.reset(42) and not s.reset(42), "Save epoch never repeats")
	var lamp := {"id": "lamp", "generation": 4, "label": "Lantern", "verbs": ["bring"], "tags": ["lamp"], "names": [],
		"distance": 0.25, "alignment": 0.9, "private": "secret"}
	var a := s.observe("a", 1, [lamp], [{"level":"faint","direction":"left","id":"secret"}])
	var b := s.observe("b", 1, [lamp])
	check("secret" not in JSON.stringify(a), "No private fields or hidden source in observation")
	check(not a.token.is_empty() and a.token != b.token, "Distinct actors")
	a.objects.lamp.generation = 5
	lamp.verbs.clear()
	check(s.propose("a", a.token, 1, "bring", ["ghost"]).is_empty(), "Unknown target")
	check(s.propose("a", a.token, 1, "other", ["lamp"]).is_empty(), "Unavailable verb")
	check(s.propose("a", a.token, 1, "bring", ["lamp"]).generation == 4, "Frozen observation")
	check(s.propose("b", b.token, 1, "bring", ["lamp"]).state == "preview", "Second actor")
	var ok := func(_cmd): return ""
	check(s.confirm("b", a.token, 1, ok).is_empty(), "Cannot steal actor")
	check(s.confirm("a", a.token, 1, ok).state == "running", "First claim")
	check(s.confirm("a", a.token, 1, ok).is_empty(), "No duplicate start")
	check(s.confirm("b", b.token, 1, ok).reason == "busy", "Exclusive claim")
	var effect := func(cmd):
		applied += 1
		check(s.settle("a", cmd.token, 1, ok, ok).is_empty(), "No re-entry")
		return true
	var first := s.settle("a", a.token, 2, ok, effect)
	check(first.state == "succeeded", "Postcondition")
	first.reason = "forged"
	check(s.settle("a", a.token, 2, ok, effect).reason == "verified" and applied == 1, "Exactly once")
	check(s.receipt("b", a.token).is_empty(), "No cross-actor receipt")
	lamp.verbs = ["bring"]
	var n := s.observe("a", 2, [lamp], [], 1)
	s.propose("a", n.token, 2, "bring", ["lamp"])
	check(s.confirm("a", n.token, 3, ok).reason == "expired", "Confirmation at deadline")
	check(s.observe("a", 1, [lamp]).is_empty(), "Monotonic ticks")
	n = s.observe("a", 4, [lamp])
	s.propose("a", n.token, 4, "bring", ["lamp"])
	s.confirm("a", n.token, 4, ok)
	check(s.settle("a", n.token, 5, ok, func(_cmd): return false).reason == "unverified", "No false success")
	check(s.reset(43) and s.settle("a", n.token, 6, ok, effect).is_empty(), "Discard previous save")
	check(s.observe("a", 0, [lamp, lamp]).is_empty(), "Reject duplicate handles")
	lamp.distance = NAN
	check(s.observe("a", 0, [lamp]).is_empty(), "Reject invalid coordinates")


func finish() -> void:
	for i in 360:
		if w.current.state != "running":
			return
		w.step(1.0 / 60.0)
	check(false, "Execution must finish")


func exercise() -> void:
	for mask in 8:
		for cmd in ["bring red umbrella", "light the stove", "go to the door"]:
			w.restore({})
			w.locked = bool(mask & 1)
			w.wet = bool(mask & 2)
			w.set_crate(bool(mask & 4))
			await physics_frame
			var p := await w.ask(cmd)
			var id: String = p.target
			check(p.state == "preview" and w.body.position.x == w.HOME, "Preview only")
			w.confirm()
			finish()
			var arrival: bool = absf(w.body.position.x - 897) < 0.5
			var expected := "succeeded"
			if id == "wood" and w.wet or id == "cabin.red" and w.locked:
				expected = "blocked"
			if id == "exit" and w.crate:
				expected = "failed"
			check(w.current.state == expected, "Receipt " + cmd)
			check((w.inventory.size() == 1) == (id == "cabin.red" and not w.locked), "Inventory delta")
			check(w.lit == (id == "wood" and not w.wet), "Stove delta")
			check(arrival == (id == "exit" and not w.crate), "Reached door")
			report.physics.append([mask, id, w.current.state, w.current.reason, w.inventory.size(), w.lit, arrival, w.tick])
	w.restore({})
	var amb := await w.ask("把伞递给我")
	check(amb.state == "clarify" and w.confirm().is_empty(), "Clarification is not permission")
	check(w.choose("wood").is_empty(), "Choice must belong to the shortlist")
	w.choose("cabin.red")
	w.locked = true
	check(w.confirm().reason == "locked" and w.current.target == "cabin.red", "No substitution")
	w.locked = false
	await w.ask("bring red umbrella")
	w.umbrella("red")
	check(w.confirm().reason == "changed", "Same name, new generation")
	await w.ask("bring red umbrella")
	w.occluded = true
	check(w.confirm().reason == "unavailable", "No hidden reason")
	var masked := w.snapshot("visitor")
	check(not masked.objects.has("cabin.red"), "Hidden object removed")
	w.focus = "cabin.red"
	var unseen := await w.ask("Bring that umbrella")
	check(unseen.state == "none", "Do not redirect a pointing reference after losing sight")
	w.focus = ""
	w.occluded = false
	await w.ask("bring blue umbrella")
	var pending := w.confirm()
	w.step(1.0/60)
	var pos := w.body.position
	w.cancel()
	w.step(1.0/60)
	check(w.body.position == pos and w.inventory.is_empty(), "Cancel wins over movement")
	check(w.book.settle(w.DEMO, pending.token, w.tick, w.guard, w._effect).state == "cancelled", "Late callback")
	w.restore({})
	await w.ask("go to the door")
	w.confirm()
	for i in 25:
		w.step(1.0/60)
	w.set_crate(true)
	await physics_frame
	finish()
	check(w.current.reason == "crate" and w.body.position.x < 748, "Real collision during approach")
	w.restore({})
	await w.ask("bring red umbrella")
	w.confirm()
	for i in 100:
		w.step(1.0/60)
	w.locked = true
	w.step(1.0/60)
	check(w.current.state == "failed" and w.inventory.is_empty(), "Lost authorization before handover")
	w.locked = false
	await w.ask("bring red umbrella")
	var accepted := w.confirm()
	finish()
	var save := w.save_state()
	w.restore(save)
	check(w.book.settle(w.DEMO, accepted.token, 1, w.guard, w._effect).is_empty() and w.inventory.size() == 1, "Reload invalidates attempt")
	check(not w.restore({"version": 9}), "Unknown saves rejected")
