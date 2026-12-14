extends SceneTree
## Driven by benchmarks/review_repeats.py. Never confirm a proposal in this probe.
const World := preload("res://demo/cabin_world.gd")
const Session := preload("res://demo/responsive_session.gd")
const REPEATS := 12
var world := World.new()
var session := Session.new()
var rows := []


func _initialize() -> void:
	_run.call_deferred()


func _turn(probe: Array, index: int, attempt: int, client: Node) -> bool:
	# Reopen the chooser for every line. Reusing an old preview would be a false speedup.
	await world.ask("Bring an umbrella")
	if world.current.get("state") != "clarify" or world.current.get("options", []).size() != 2:
		return false
	var fresh: String = world.current.token
	var t := Time.get_ticks_usec()
	await session.ask(probe[1], client)
	var returned := Time.get_ticks_usec() - t
	var worker := session.review != ""
	while session.review != "" and Time.get_ticks_usec() - t < 2000000:
		await process_frame
		session.poll()
	var wall := Time.get_ticks_usec() - t
	var trace: Dictionary = session.trace
	var hit := false
	var encoder := -1
	var decoder := -1
	var kv := ""
	for step in trace.get("stages", []):
		if step.stage == "review_cache" and step.result == "hit":
			hit = true
		if step.stage == "kv":
			kv = step.result
		if step.stage == "encoder" and worker:
			encoder = int(step.us)
		if step.stage == "decoder" and worker:
			decoder = int(step.us)
	var state: String = world.current.get("state", "")
	var target: String = world.current.get("target", "")
	var current := session.can_confirm()
	var executed := state == "running" or world.moving
	for frame in 3:
		world.step(1.0 / 60.0)
		executed = executed or world.moving or world.body.position.x != world.HOME or world.lit or not world.inventory.is_empty()
	rows.append([index, attempt, fresh, world.current.get("token", ""), trace.get("ticket", -1),
		state, target, trace.get("target", ""), trace.get("decision", ""), trace.get("reason", ""),
		current, trace.get("requires_confirmation", false), executed, hit, worker, returned, wall,
		encoder, decoder, kv, session.source, trace.get("cache_hit", false)])
	return session.review == ""


func _run() -> void:
	root.add_child(world)
	var client := root.get_node("GameCueAI")
	var enabled := "--cache" in OS.get_cmdline_user_args()
	session.options.cache = enabled
	var t := Time.get_ticks_usec()
	while client.bundle_status.state == "warming" and Time.get_ticks_usec() - t < 30000000:
		await process_frame
	if client.bundle_status.state != "ready":
		quit(2)
		return
	var startup := Time.get_ticks_usec() - t
	t = Time.get_ticks_usec()
	session.prewarm(client)
	while session.warming and Time.get_ticks_usec() - t < 4000000:
		await process_frame
		session.poll()
	var prefill := Time.get_ticks_usec() - t
	var probes: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_FIELD_INPUT")))
	var ok := not session.warming and probes.size() == 2
	for index in probes.size():
		if not ok:
			break
		var probe: Array = probes[index]
		world.en = probe[0] == "en"
		ok = world.restore({"version":1, "variant":probe[2] == "loft", "wet":true, "lit":false,
			"inventory":[], "locked":false, "crate":false})
		session.setup(world)
		for attempt in REPEATS + 1:
			if not ok:
				break
			await process_frame
			ok = await _turn(probe, index, attempt, client)
	session.close()
	world.queue_free()
	await process_frame
	print("GAMECUE_REVIEW_REPEATS ", JSON.stringify({"tier":client.bundle_status.tier,
		"cache":enabled, "startupUs":startup, "prefillUs":prefill, "rows":rows,
		"cpu":OS.get_processor_name(), "engine":Engine.get_version_info().string}))
	quit(0 if ok else 3)
