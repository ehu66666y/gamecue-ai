extends SceneTree
const Crowd := preload("res://addons/gamecue_ai/crowd.gd")
const Scene := preload("res://demo/crowd_scenario.gd")
const TRIALS := 100
const TICKS := 420
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		printerr("CROWD FAILURE ", label)
		failures += 1


func _checks() -> void:
	var sim := Crowd.new()
	check(not sim.setup(PackedVector2Array([Vector2(NAN, 20)])), "Reject invalid positions")
	check(sim.setup(PackedVector2Array([Vector2(388, 329), Vector2(548, 329)])), "Cross-curtain pair")
	var soft := Crowd.Cue.new(1, Crowd.Stimulus.CHIME, Vector2(378, 329), 0.3, 600, 1)
	sim.step([soft, soft])
	check(sim.heard == 1 and sim.masked == 1 and sim.merged == 1, "SNR and replay filtering")
	check(sim.actors[0].direction == -1 and sim.actors[1].direction == 0, "Coarse direction only")
	sim.step([Scene.bell(sim, 2, Vector2(385, 329))])
	check(sim.cooled == 1 and sim.glances == 1, "No repeated reaction during cooldown")
	var events := Scene.rain(sim, "shared", 0, 3)
	events.append(Scene.bell(sim, 4, Vector2(540, 329)))
	sim.step(events)
	check(sim.owner == 0 and sim.disputes == 1 and sim.glances == 1, "Rain priority and stable tie break")
	var where := sim.actors[0].pos
	check(sim.stop(0) and not sim.stop(0), "Idempotent cancellation")
	sim.step(Scene.rain(sim, "shared", 0, 5))
	for i in 100:
		sim.step([])
	check(sim.receipts == 0 and sim.owner == -1 and sim.released == 1 and sim.actors[0].pos == where,
		"An interrupted actor cannot settle a late receipt")
	sim = Scene.spawn(1)
	sim.step(Scene.rain(sim, "shared", 0))
	sim.withdraw()
	for i in 150:
		sim.step([])
	check(sim.receipts == 0 and sim.outcome().sheltered == 1, "Withdraw before arrival")
	sim = Scene.spawn(100)
	sim.step(Scene.rain(sim, "shared", 0), 25)
	check(sim.deferred == 75 and sim.acted == 25, "Bounded selection")
	for i in 3:
		sim.step([], 25)
	check(sim.deferred == 0 and sim.expired == 0, "Backlog drains")
	sim = Scene.spawn(32)
	sim.step(Scene.rain(sim, "shared", 0), 0)
	for i in 8:
		sim.step([], 0)
	check(sim.expired == 32 and sim.owner == -1, "No expired reaction")
	sim.step([null, Crowd.Cue.new(2, 0, Vector2.ZERO, NAN, 2, 10),
		Crowd.Cue.new(3, 1, Vector2.ZERO, 1, 2, 10, 8, 999), Crowd.Cue.new(4, 0, Vector2.ZERO, 1, 2, 1)])
	check(sim.rejected == 4, "Reject invalid, out-of-scope and stale cues")
	for mode in Scene.MODES:
		sim = Scene.spawn(100)
		for phase in Scene.phases(mode, 100):
			sim.step(Scene.rain(sim, mode, phase, 1 + phase * 100))
		for i in 400:
			sim.step([])
		var outcome := sim.outcome()
		check(outcome.receipts == 1 and outcome.duplicateSlots == 0 and outcome.unfinished == 0,
			"All 100 complete once: " + mode)
		sim.step(Scene.rain(sim, "shared", 0, 1000))
		check(sim.outcome() == outcome, "Repeated rain has no second award")


func _sample(sim: Crowd, events: Array, started: int) -> Array:
	sim.step(events)
	var elapsed := Time.get_ticks_usec() - started
	return [elapsed, sim.sense_us, sim.select_us, sim.resolve_us, sim.move_us, events.size(),
		sim.sensed, sim.acted, sim.deferred]


func _launch(sim: Crowd, mode: String) -> Array:
	var rows := []
	for phase in Scene.phases(mode, sim.actors.size()):
		var start := Time.get_ticks_usec()
		var events := Scene.rain(sim, mode, phase, 1 + phase * sim.actors.size())
		rows.append(_sample(sim, events, start))
	return rows


func _capture(count: int, mode: String) -> Dictionary:
	var starts := []
	for repeat in range(-4, TRIALS):
		var sim := Scene.spawn(count, repeat + 4)
		var samples := _launch(sim, mode)
		if repeat >= 0:
			starts.append(samples)
	var replay := Scene.spawn(count)
	var timeline := _launch(replay, mode)
	var arrived := -1
	while timeline.size() < TICKS:
		var start := Time.get_ticks_usec()
		var events := []
		if replay.tick in [12, 18, 65]:
			events.append(Scene.bell(replay, 2000 + replay.tick, Vector2(280, 325)))
		timeline.append(_sample(replay, events, start))
		if arrived < 0 and replay.outcome().unfinished == 0:
			arrived = replay.tick
	return {"actors":count, "mode":mode, "starts":starts, "replay":timeline,
		"completedTick":arrived, "outcome":replay.outcome()}


func _run() -> void:
	_checks()
	print("CROWD_TEST ", checks, " failures=", failures)
	if failures:
		quit(1)
		return
	if "--measure-crowd" in OS.get_cmdline_user_args():
		var file := FileAccess.open("res://crowd.jsonl", FileAccess.WRITE)
		file.store_line(JSON.stringify({"engine":Engine.get_version_info().string, "tickHz":60,
			"trials":TRIALS, "ticks":TICKS, "columns":["totalUs","senseUs","selectUs","resolveUs",
			"moveUs","events","sensed","acted","deferred"]}))
		for count in [1, 32, 100, 256]:
			for mode in Scene.MODES:
				file.store_line(JSON.stringify(_capture(count, mode)))
		file.close()
	quit()
