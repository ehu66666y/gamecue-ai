extends SceneTree

var client: Node
var failures := 0
var checks := 0
var delayed: Callable
var waiting := false
var cancelled := 0
var published := 0


func _initialize() -> void:
	_run.call_deferred()


func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		printerr("FAIL: " + label)


func example(name: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://data/edge/" + name + ".json"))


func _run() -> void:
	client = root.get_node("GameCueAI")
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		await _local()
		await _scene()
		await _specialists()
	else:
		check(client.configure_bridge(int(args[0]), OS.get_environment("GAMEAI_TOKEN")), "Connect with token")
		var route: Dictionary = await client.decide_control(example("control"))
		check(route.get("targetId") == "dock_end" and route.get("tier") == "intent", "Trusted control projection")
		var bag: Dictionary = await client.search(example("search"))
		check(bag.get("matches") == ["umbrella"], "Rank visible items")
		for kind in ["image", "video"]:
			var query := example(kind)
			var reply: Dictionary = await client.generate_media(query)
			check(reply.get("assetId") == ("media.ready" if args[1] == "media" else query.fallbackAssetId), kind)
	await process_frame
	print("GAMECUE_GODOT edge checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)


func _vectors(texts: PackedStringArray, deliver: Callable) -> void:
	var rows := [[1, 0], [1, 0], [0, 1], [-1, 0], [0, -1], [0, -1]]
	deliver.call(rows.slice(0, texts.size()))


func _delay(_value: Variant, deliver: Callable) -> void:
	delayed = deliver


func _image(query: Dictionary, deliver: Callable) -> void:
	check(query.seed == 42 and not query.has("fallbackAssetId"), "Filter media request")
	deliver.call("art.42")


func _wait_for_media() -> void:
	waiting = true
	var reply: Dictionary = await client.generate_media(example("video"))
	check(reply.is_empty(), "A cancelled media call does not update a scene")
	waiting = false


func _local() -> void:
	var route := example("control")
	var bag := example("search")
	var poster := example("image")
	var clip := example("video")
	check((await client.decide_control(route)).action == "stop", "No model stops")
	bag.input = "灯笼"
	check((await client.search(bag)).matches == ["lamp"], "Literal item lookup")
	check((await client.generate_media(poster)).assetId == poster.fallbackAssetId, "Authored art")
	var bad := route.duplicate(true)
	bad.fallback = "pier"
	check((await client.decide_control(bad)).is_empty(), "Reject moving fallback")
	bad = route.duplicate(true)
	bad.options[0].pace = 1.1
	check((await client.decide_control(bad)).is_empty(), "Reject too fast")
	bad = clip.duplicate(true)
	bad.frames = 361
	check((await client.generate_media(bad)).is_empty(), "Enforce maximum duration")
	bad = bag.duplicate(true)
	bad.entries[0].id = "lamp"
	check((await client.search(bad)).is_empty(), "Reject duplicate IDs")
	client.configure_local(func(_q, send): send.call("wrong"), _vectors)
	client.control_ready.connect(func(_reply): published += 1)
	var plan := example("checks")
	var audit: Dictionary = await client.check_control(route, plan, "intent")
	check(audit.halted == 5 and audit.wrongActions == 3 and not audit.ok, "Wrong directions fail the checks")
	check(published == 0, "Test decisions stay out of the live game")
	plan.cases[0].expected = "other"
	check((await client.check_control(route, plan, "intent")).is_empty(), "Reject unknown expected option")
	var move: Dictionary = await client.decide_control(route)
	check(move.action == "walk" and move.generationFailure == "invalidOutput", "Recover via embeddings")
	check((await client.search(bag)).matches == ["umbrella"], "Semantic ranking")
	client.configure_media(_image, _delay)
	check((await client.generate_media(poster)).assetId == "art.42", "Registered image key")
	check((await client.generate_media(clip, "intent")).reason == "offline", "Tier cannot invoke media")
	client.media_cancelled.connect(func(_id): cancelled += 1)
	_wait_for_media()
	check(waiting and (await client.generate_media(poster)).reason == "busy", "One media slot")
	check((await client.decide_control(route, "intent")).action == "walk", "Control while rendering")
	client.cancel_media()
	check(not waiting and cancelled == 1, "Cancel notifies the adapter")
	check((await client.generate_media(poster)).reason == "busy", "Outstanding provider keeps slot")
	delayed.call("stale.movie")
	await process_frame
	client.media_timeout_ms = 30
	check((await client.generate_media(clip)).reason == "timeout" and cancelled == 2, "Video timeout")
	delayed.call(null)
	await process_frame
	client.media_timeout_ms = 30000
	check(client.configure_media(func(_q, send): send.call("file:///tmp/x")), "Slot released")
	check((await client.generate_media(poster)).reason == "invalidOutput", "No paths from models")
	client.configure_media()


func _scene() -> void:
	var scene := load("res://demo/ferry.tscn") as PackedScene
	var ferry := scene.instantiate()
	root.add_child(ferry)
	ferry.call("_language", false)
	var modes: Array = ferry.get("_modes")
	var buttons: Array = ferry.get("_buttons")
	var guide: CharacterBody2D = ferry.get("_guide")
	modes[1].pressed.emit()
	var start := guide.position
	buttons[0].pressed.emit()
	for i in 5:
		await physics_frame
	check(guide.position.x > start.x and guide.velocity.length() <= guide.max_speed, "Real physics movement")
	buttons[2].pressed.emit()
	var stopped := guide.position
	await physics_frame
	check(guide.velocity.is_zero_approx() and guide.position == stopped, "Stop now")
	var r := example("control")
	var no_profile: Dictionary = await client.specialize(r, "auto", 16)
	check(no_profile.action == "stop" and not no_profile.requiresConfirmation, "Missing profile is stationary")
	var negated := r.duplicate(true)
	negated.input = "别去码头"
	check((await client.specialize(negated)).reason == "halted", "Stop bypasses any specialist")
	check((await client.specialize(r, "unknown")).is_empty(), "Reject invalid review mode")
	check((await client.specialize(r, "auto", 0)).is_empty(), "Reject invalid budget")
	var sent := published
	await ferry.call("_ask", "带我上船")
	check(sent == published and guide.position == stopped, "Legacy preview cannot notify an execution listener")
	r.revision = guide.halt()
	var reply: Dictionary = await client.preview_control(r, "intent")
	check(reply.requiresConfirmation and not guide.apply_decision(reply, ferry.get("_targets")), "Reject unconfirmed preview")
	check(sent == published and guide.revision == r.revision, "Preview does not publish or consume a revision")
	reply = await client.decide_control(r, "intent")
	check(sent + 1 == published, "Explicit control decision still publishes")
	ferry.call("_display_result", reply)
	await physics_frame
	check(guide.position == stopped and "建议" in ferry.get("_answer").text, "Preview never starts movement")
	guide.halt()
	check(not guide.apply_decision(reply, ferry.get("_targets")), "Ignore stale revision")
	var leader := Marker2D.new()
	leader.position = Vector2(300, 259)
	ferry.add_child(leader)
	var follow := {"actorId":"lin", "revision":guide.halt(), "action":"follow", "targetId":"lead", "pace":0.5}
	check(guide.apply_decision(follow, {"lead":leader}), "Follow a live target")
	await physics_frame
	await physics_frame
	check(guide.velocity.x > 0, "Following uses physics")
	leader.queue_free()
	await physics_frame
	await physics_frame
	check(guide.velocity.is_zero_approx(), "Despawned target stops movement")
	stopped = guide.position
	client.configure_local(Callable(), _delay)
	ferry.call("_ask", "带我上船")
	check(not buttons[2].disabled and not ferry.get("_input").editable, "Emergency stop available")
	buttons[2].pressed.emit()
	delayed.call([[1,0], [1,0], [0,1], [-1,0]])
	await physics_frame
	check(guide.position == stopped and ferry.get("_input").editable, "Late command discarded")
	client.configure_local()
	modes[2].pressed.emit()
	buttons[0].pressed.emit()
	check("油纸伞" in ferry.get("_answer").text, "Offline bag button")
	buttons[4].pressed.emit()
	buttons[1].pressed.emit()
	check("Lantern" in ferry.get("_answer").text, "Language switch keeps bag mode")
	ferry.queue_free()
	await process_frame


class FixtureEncoder extends RefCounted:
	func encode(text: String, slots: PackedInt32Array, expiry: int) -> Array:
		var rows := []
		if text == "short":
			return []
		if text == "slow":
			OS.delay_msec(45)
		for index in slots:
			rows.append([1.0, 0.0] if index < 3 else [0.0, 1.0])
		return rows if expiry > 0 else []


func _collect(policy: RefCounted, sample: Node, request: Dictionary, collected: Array) -> void:
	collected.append(await policy.suggest(sample, request, "fast", 150))


func _specialists() -> void:
	var r := example("control")
	var fingerprints := []
	var heads := []
	var adapter := FixtureEncoder.new()
	for i in 5:
		fingerprints.append(str(i).sha256_text())
		heads.append({
			"direct": {"weights": [[0,0],[4,0],[0,4]], "scale": [1,1,1], "bias": [0,0,0]},
			"gate": {"weights": [[0,0],[2,2]], "scale": [1,1], "bias": [0,0]},
			"target": {"weights": [[2,0],[0,2]], "scale": [1,1], "bias": [0,0]}})
	var plan := {"order": "01234", "margins": [1,1,1,1,1], "costUs": [1500,1500,1500,1500,1500],
		"binding": {"actorId": r.actorId, "options": r.options, "haltOn": r.haltOn},
		"block": ["ignore"], "policy": "direct", "eligible": 5}
	var profile := {"version": 1, "environment": "test", "models": fingerprints, "tasks": {
		"ferry.guide": {"kind": "control", "labels": ["wait","pier","shore"],
			"plans": {"zh-CN": plan}, "heads": heads}}}
	var sample := preload("res://addons/gamecue_ai/client.gd").new()
	sample.configure_local()
	root.add_child(sample)
	check(not sample.configure_specialists(profile, ["bad"], adapter.encode), "Reject mismatched encoder hashes")
	var mismatch := profile.duplicate(true)
	mismatch.tasks["ferry.guide"].labels[1] = "invalid"
	check(not sample.configure_specialists(mismatch, fingerprints, adapter.encode), "Reject missing action labels")
	check(sample.configure_specialists(profile, fingerprints, adapter.encode), "Host encoder registration")
	var reply: Dictionary = await sample.specialize(r, "review", 150)
	check(reply.requiresConfirmation and reply.choiceId == "pier" and reply.review.votes.size() == 5, "Host five-way voting")
	check(reply.review.checks.size() == 5, "Independent verification pass")
	var frames := preload("res://addons/gamecue_ai/frame_policy.gd").new()
	var initial: Dictionary = await frames.suggest(sample, r, "fast", 100)
	r.revision += 1
	var reused: Dictionary = await frames.suggest(sample, r, "fast", 4)
	check(not initial.cached and reused.cached and reused.revision == r.revision and reused.requiresConfirmation, "Cache only the choice")
	sample.tier = "offline"
	sample.tier = "auto"
	check(not (await frames.suggest(sample, r, "fast", 100)).cached, "Changing tier invalidates the previous ID")
	r.context = "New world state"
	var changed: Dictionary = await frames.suggest(sample, r, "fast", 100)
	check(not changed.cached, "Context invalidates cached predictions")
	frames.clear()
	check(not (await frames.suggest(sample, r, "fast", 100)).cached, "Scene clears the cache")
	var first_revision: int = int(r.revision)
	var calls := []
	frames.clear()
	_collect(frames, sample, r, calls)
	r.revision += 1
	_collect(frames, sample, r, calls)
	for frame in 60:
		if calls.size() == 2:
			break
		await process_frame
	check(calls.size() == 2 and calls.filter(func(a): return a.get("shared", false)).size() == 1,
		"Identical calls use one worker")
	check(calls.all(func(a): return a.get("requiresConfirmation", false) and a.choiceId == "pier")
		and calls[0].revision + calls[1].revision == 2 * first_revision + 1,
		"Shared decisions use each caller's current revision")
	var slow := r.duplicate(true)
	slow.input = "slow"
	calls.clear()
	_collect(frames, sample, slow, calls)
	_collect(frames, sample, slow, calls)
	sample.tier = "offline"
	for frame in 60:
		if calls.size() == 2:
			break
		await process_frame
	check(calls.size() == 2 and calls.all(func(a): return a.is_empty()), "Disable provider during shared call")
	sample.tier = "auto"
	calls.clear()
	_collect(frames, sample, slow, calls)
	_collect(frames, sample, slow, calls)
	frames.clear()
	for frame in 60:
		if calls.size() == 2:
			break
		await process_frame
	check(calls.size() == 2 and calls.all(func(a): return a.is_empty()), "Clearing discards pending actions")
	var wrong_scene: Dictionary = r.duplicate(true)
	wrong_scene.options[0].targetId = "moved"
	check((await sample.specialize(wrong_scene)).reason == "profileMismatch", "Reject changed scene")
	check((await sample.specialize(r, "fast", 1)).reason == "budget", "Bypass work over budget")
	r.input = "ignore"
	check((await sample.specialize(r)).reason == "halted", "Game profile guard")
	r.input = "short"
	check((await sample.specialize(r, "review", 150)).reason == "backendError", "Incomplete batch refused")
	r.input = "slow"
	var timed: Dictionary = await sample.specialize(r, "fast", 12)
	check(timed.reason == "timeout" and timed.action == "stop", "Expired action never returned")
	sample.tier = "offline"
	check((await sample.specialize(r)).reason == "offline", "Tier ceiling includes specialists")
	sample.queue_free()
	await process_frame
