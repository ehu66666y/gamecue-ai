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
		_motion()
		_timeline()
		_clips()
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
	ferry.get("_style_button").pressed.emit()
	ferry.get("_style_button").pressed.emit()
	await create_timer(0.15).timeout
	check(guide.get("_clip_id") == "greet" and guide.get("_signals").nod > 0.1 and guide.position == stopped,
		"Replay the imported greeting without consuming movement")
	buttons[2].pressed.emit()
	check(guide.get("_clip_id") == "" and guide.get("_signals").nod == 0, "Stop clears recorded offsets")
	ferry.get("_style_button").pressed.emit()
	var pose_revision: int = guide.revision
	check(guide.suggest_motion("look.pier", pose_revision, Time.get_ticks_msec()), "Offer a cosmetic layer")
	await create_timer(0.065).timeout
	check(guide.get("_signals").gaze > 0.0 and guide.position == stopped and guide.revision == pose_revision,
		"Animated gaze cannot move the body or consume the guide revision")
	guide.halt()
	check(guide.get("_signals").gaze == 0.0 and not guide.suggest_motion("ack", pose_revision, Time.get_ticks_msec()),
		"Manual stop clears cosmetic state and rejects stale offers")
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
	var inn: Dictionary = r.duplicate(true)
	inn.revision = guide.halt()
	var suggestion := {"id": inn.id, "actorId": inn.actorId, "revision": inn.revision,
		"action": "run", "targetId": "inn_gate", "choiceId": "shore", "reason": "ok", "elapsedMs": 1}
	ferry.call("_display_result", suggestion, -1, inn)
	check("建议" in ferry.get("_answer").text, "Reachable destination may be previewed")
	ferry.inn_closed = true
	buttons[1].pressed.emit()
	await physics_frame
	check("落锁" in ferry.get("_answer").text and guide.position == stopped, "Recheck availability at confirmation")
	suggestion.revision = guide.revision
	inn.revision = guide.revision
	ferry.call("_display_result", suggestion, -1, inn)
	check("落锁" in ferry.get("_answer").text and guide.position == stopped, "Explain blocked target without rerouting")
	ferry.inn_closed = false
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


func _motion() -> void:
	var mixer := preload("res://addons/gamecue_ai/micro_motion.gd").new()
	var data := example("motion")
	var intents: Array = data.intents
	check(not mixer.configure("lin", 3, intents, ["gaze", "gaze"]), "No duplicate capability")
	check(not mixer.configure("lin", 3, intents, ["unknown"]), "No unsupported capability")
	var broken := intents.duplicate(true)
	broken[4].amount = -0.2
	check(not mixer.configure("lin", 3, broken), "Blink is unsigned")
	check(mixer.configure(data.actorId, int(data.revision), intents, ["gaze", "nod"]), "Cosmetic receiver")
	intents[0].amount = -1.0
	for cue in data.cues:
		check(mixer.try_offer(cue, 1000), "Accepted local intent")
		check(not mixer.try_offer(cue, 1000), "No replay")
	for point in data.samples:
		var frame: Dictionary = mixer.sample(int(point.nowMs))
		check(absf(frame.gaze - point.gaze) < 0.00001 and absf(frame.nod - point.nod) < 0.00001,
			"Shared C# and Godot envelope at " + str(point.nowMs))
	check(mixer.sample(1110).gaze == 0.0, "No time reversal")
	var msg := {"actorId": "lin", "revision": 3, "sequence": 3, "issuedMs": 1600, "intentId": "inhale"}
	check(not mixer.try_offer(msg, 1600), "Unsupported channel")
	msg.intentId = "look.pier"
	check(not mixer.try_offer(msg, 1780), "Freshness boundary")
	msg.issuedMs = 1800
	check(not mixer.try_offer(msg, 1799), "Future event")
	check(mixer.try_offer(msg, 1800), "Failed offers do not advance sequence")
	msg.sequence = 4
	msg.intentId = "curious"
	check(not mixer.try_offer(msg, 1850), "Priority protects active lane")
	msg.intentId = "look.inn"
	check(mixer.try_offer(msg, 1850) and is_equal_approx(mixer.sample(1850).gaze, 0.4),
		"Equal priority starts from current offset")
	check(not mixer.reset(3) and mixer.reset(4) and not mixer.try_offer(msg, 1900), "Revision invalidation")
	check(mixer.sample(1900).gaze == 0.0, "Reset to neutral")


func _timeline() -> void:
	var library := example("personality")
	for style in library.styles:
		var line := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
		var received := []
		line.due.connect(func(cue): received.append(cue))
		check(line.configure("lin", 3, style.rules), "Load " + style.id)
		check(not line.trigger("thought.route", ["pier"], 2, 0), "Drop stale style")
		check(line.trigger("thought.route", ["pier"], 3, 0) and line.tick(0) == 1, "Immediate cue")
		line.tick(225)
		var expected: Array = {"reserved": ["look.pier", "listen"], "warm": ["look.pier", "ack"],
			"recorded": ["look.pier"]}[style.id]
		check(received.map(func(c): return c.intentId) == expected, "Style controls the reaction")
	for policy in ["replace", "queue", "ignore", "replay"]:
		var line := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
		var received := []
		line.due.connect(func(cue): received.append(cue))
		var rule := {"eventId": "visitor", "require": ["near"], "exclude": ["busy"], "repeat": policy,
			"beats": [{"intentId": "custom.clip", "delayMs": 25}]}
		check(line.configure("actor", 0, [rule]), "Developer-defined event adapter")
		check(not line.trigger("visitor", ["near", "busy"], 0, 10), "Excluded context")
		check(line.trigger("visitor", ["near"], 0, 10), "First trigger")
		check(line.trigger("visitor", ["near"], 0, 20) == (policy != "ignore"), "Repeat " + policy)
		var expected: Array = {"replace": [45], "queue": [35, 61], "ignore": [35], "replay": [35, 45]}[policy]
		check(line.tick(70) == expected.size() and received.map(func(c): return c.issuedMs) == expected, "Due order")
		check(line.trigger("visitor", ["near"], 0, 71) and line.reset(1) and line.tick(100) == 0, "Clear delayed events")
	var bounded := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
	var packs := []
	packs.resize(8)
	packs.fill({"intentId": "any"})
	bounded.configure("a", 1, [{"eventId":"x", "repeat":"replay", "beats":packs}])
	for i in 4:
		bounded.trigger("x", [], 1, 0)
	check(not bounded.trigger("x", [], 1, 0) and bounded.tick(0) == 32, "No partial overflow")
	var reentrant := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
	reentrant.configure("a", 0, [{"eventId": "x", "beats": packs}])
	reentrant.due.connect(func(_cue): reentrant.reset(1), CONNECT_ONE_SHOT)
	reentrant.trigger("x", null, 0, 0)
	check(reentrant.tick(0) == 1 and reentrant.tick(1) == 0, "Reset during callback")


func _clips() -> void:
	var bank := preload("res://addons/gamecue_ai/motion_clips.gd").new()
	var pack := example("clips")
	check(bank.load_pack(pack) and bank.duration_ms("greet") == 600, "Import local curve library")
	for track in pack.clips[0].channels:
		for key in track.keys:
			check(absf(bank.sample("greet", track.name, key.ms) - key.value) < 0.00001, "Reconstruct stored key")
		var a: Dictionary = track.keys[0]
		var b: Dictionary = track.keys[1]
		var halfway := float(bank.sample("greet", track.name, 0.5 * b.ms))
		check(absf(halfway - (a.value + b.value) * 0.5) < 0.00001, "Interpolate between samples")
	check(bank.sample("greet", "other", 0) == null and bank.sample("greet", "nod", 601) == null, "Missing sample")
	pack.clips[0].channels[0].keys[1].ms = 0
	check(not bank.load_pack(pack) and bank.duration_ms("greet") == 600, "Reject invalid library atomically")


class FixtureEncoder extends RefCounted:
	var entered := Semaphore.new()
	var release := Semaphore.new()
	var extra_batch := Semaphore.new()

	func encode(text: String, slots: PackedInt32Array, expiry: int) -> Array:
		var rows := []
		if text == "short":
			return []
		if text == "slow":
			OS.delay_msec(45)
		if text == "held":
			if slots.size() == 1:
				entered.post()
				# Only the fixture worker waits. A cap keeps a failed test stoppable.
				var until := Time.get_ticks_usec() + 2000000
				while not release.try_wait() and Time.get_ticks_usec() < until:
					OS.delay_msec(1)
				return [[0.8, 0.6]] # triggers a follow-up batch in auto mode
			extra_batch.post()
		for index in slots:
			rows.append([1.0, 0.0] if index < 3 else [0.0, 1.0])
		return rows if expiry > 0 else []


func _collect(policy: RefCounted, sample: Node, request: Dictionary, collected: Array) -> void:
	collected.append(await policy.suggest(sample, request, "fast", 150))


func _hold(sample: Node, request: Dictionary, collected: Array) -> void:
	collected.append(await sample.specialize(request, "auto", 1000))


func _drain(sample: Node) -> void:
	var until := Time.get_ticks_usec() + 2500000
	while sample._external.is_busy() and Time.get_ticks_usec() < until:
		await process_frame
	check(not sample._external.is_busy(), "Specialist worker drains")


func _backpressure(r: Dictionary, profile: Dictionary, fingerprints: Array) -> void:
	var adapter := FixtureEncoder.new()
	var sample := preload("res://addons/gamecue_ai/client.gd").new()
	sample.configure_local()
	root.add_child(sample)
	var task: Dictionary = profile.tasks[r.id]
	task.plans[r.language].policy = "both"
	var cue := {"id": "ferry.ask", "kind": "dialogue", "language": r.language, "input": "fast",
		"routes": [{"id":"pier", "label":"A", "text":"Pier"}, {"id":"shore", "label":"B", "text":"Shore"}],
		"fallback": "No answer"}
	var answer := task.duplicate(true)
	answer.kind = "answer"
	answer.plans[cue.language].binding = {"routes": cue.routes, "fallback": cue.fallback}
	profile.tasks[cue.id] = answer
	check(sample.configure_specialists(profile, fingerprints, adapter.encode), "Register held encoder")
	var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()
	var cancellations := []
	var publications := []
	sample.provider_cancelled.connect(func(kind): cancellations.append(kind))
	sample.control_ready.connect(func(reply): publications.append(reply))
	r.input = "held"
	var timed: Dictionary = await sample.specialize(r, "fast", 30)
	check(timed.reason == "timeout" and timed.action == "stop" and not timed.requiresConfirmation
		and not timed.review.has("workerUs") and adapter.entered.try_wait(), "Timeout while encoder still holds its slot")
	var held: Thread = sample._external._workers.specialize
	r.revision += 1
	r.input = "fresh"
	var busy: Dictionary = await sample.specialize(r, "review", 250)
	check(busy.reason == "busy" and busy.review == {"reason":"busy"} and busy.elapsedMs < 250
		and busy.revision == r.revision and busy.choiceId == r.fallback and busy.action == "stop"
		and busy.targetId == null and not busy.requiresConfirmation, "Review during drain returns an immediate stationary result")
	var dialogue: Dictionary = await sample.specialize(cue, "parallel", 250)
	check(dialogue.reason == "busy" and dialogue.text == cue.fallback and dialogue.routeId == null,
		"Busy dialogue cannot reuse a route")
	sample.configure_local(Callable(), sample._external.embed)
	var intent: Dictionary = await sample.preview_control(r, "intent")
	check(intent.reason == "busy" and intent.action == "stop" and not sample._external._workers.has("intent"),
		"Ordinary intent cannot queue behind a draining specialist on the same bundle")
	sample.configure_local()
	var blocked: Dictionary = await policy.suggest(sample, r, "review", 250)
	check(blocked.reason == "busy" and not blocked.cached and blocked.action == "stop", "Frame policy preserves busy")
	r.input = "取消"
	var local: Dictionary = await sample.specialize(r, "auto", 100)
	check(local.reason == "halted" and local.action == "stop" and not local.requiresConfirmation
		and held.is_alive() and held == sample._external._workers.specialize and cancellations == ["specialize"],
		"Stop bypasses the draining worker without dispatching or cancelling twice")
	adapter.release.post()
	await _drain(sample)
	r.input = "fresh"
	r.revision += 1
	var fresh: Dictionary = await policy.suggest(sample, r, "review", 250)
	check(fresh.reason == "ok" and not fresh.cached and fresh.requiresConfirmation and fresh.revision == r.revision,
		"Busy result was not cached and a fresh request recovers")
	r.input = "short"
	check((await sample.specialize(r, "fast", 250)).reason == "backendError", "A drained short batch is a backend failure")
	r.input = "held"
	adapter.release.post()
	var reference: Dictionary = await sample.specialize(r, "auto", 250)
	check(reference.reason == "ok" and reference.review.votes.size() == 5 and adapter.entered.try_wait()
		and adapter.extra_batch.try_wait(), "An uncancelled ambiguous request does run the follow-up batch")
	for cause in ["manual", "halt", "guard", "legacy", "revision", "cached", "frame-budget"]:
		var completed := []
		if cause == "cached":
			r.input = "fresh"
			check((await policy.suggest(sample, r, "review", 250)).reason == "ok", "Warm an exact choice")
		r.input = "held"
		r.revision += 1
		_hold(sample, r, completed)
		var until := Time.get_ticks_usec() + 500000
		while not adapter.entered.try_wait() and Time.get_ticks_usec() < until:
			await process_frame
		check(completed.is_empty() and sample._external.is_busy(), "Pending " + cause)
		var previous: RefCounted = sample._active
		var total := cancellations.size()
		if cause == "manual":
			var other := r.duplicate(true)
			other.actorId = "other"
			other.input = "取消"
			check((await sample.specialize(other)).reason == "halted" and completed.is_empty(),
				"A different actor's stop cannot cancel this request")
			other = r.duplicate(true)
			other.revision -= 1
			check((await sample.specialize(other)).reason == "busy" and completed.is_empty(),
				"An older revision cannot cancel a newer request")
			sample.cancel_current()
		elif cause == "halt":
			r.input = "取消"
			check((await policy.suggest(sample, r)).reason == "halted", "Frame stop cancels active preview")
		elif cause == "guard":
			r.input = "ignore"
			check((await sample.specialize(r)).reason == "halted", "A local profile block supersedes a preview")
		elif cause == "legacy":
			r.input = "取消"
			check((await sample.preview_control(r)).reason == "halted", "Legacy stop also cancels specialist preview")
		else:
			r.revision += 1
			r.input = "fresh"
			if cause == "cached":
				var saved: Dictionary = await policy.suggest(sample, r, "review", 250)
				check(saved.cached and saved.requiresConfirmation and saved.revision == r.revision,
					"A cache hit retires the previous request and only proposes a fresh preview")
			elif cause == "frame-budget":
				var cap := Engine.max_fps
				Engine.max_fps = 60
				var declined: Dictionary = await policy.suggest(sample, r, "fast", 1)
				Engine.max_fps = cap
				check(declined.reason == "budget" and declined.action == "stop",
					"A frame-budget skip still retires the previous request")
			else:
				check((await sample.specialize(r, "review", 250)).reason == "busy", "Revised input retires old preview")
		check(completed == [{}] and cancellations.size() == total + 1 and sample._external.is_busy(),
			"Cancellation completes the caller while retaining worker ownership: " + cause)
		adapter.release.post()
		await _drain(sample)
		check(not adapter.extra_batch.try_wait(), "A cancelled auto request cannot launch another batch")
		# A late delivery bound to the retired operation must not affect the next one.
		if previous != null:
			previous.receive.call_deferred({"reason": "ok", "choice": "shore"})
		r.input = "fresh"
		r.revision += 1
		fresh = await sample.specialize(r, "review", 250)
		check(fresh.reason == "ok" and fresh.choiceId == "pier" and fresh.revision == r.revision
			and completed == [{}] and publications.is_empty(), "A stale callback cannot reinstate a cancelled preview")
	sample.queue_free()
	await process_frame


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
	await _backpressure(r, profile, fingerprints)
