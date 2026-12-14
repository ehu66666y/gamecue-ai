extends SceneTree
## Run via tests/review_bridge/run.py. The fixture supplies a private, temporary loopback capability.

const Coordinator := preload("res://addons/gamecue_ai/review_coordinator.gd")
const Perception := preload("res://addons/gamecue_ai/perception.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Client := preload("res://addons/gamecue_ai/review_client.gd")
const ACTOR := "porter"
const DOOR := "rack.17"
const WINDOW := "rack.42"
const REQUEST := "Please bring me the umbrella by the window."
const AMBIGUOUS := "帮我拿把伞。"
const VERBS := {"bring": ["bring", "拿"]}

var world := Ledger.new()
var eyes := Perception.new(ACTOR, 1)
var stream := Coordinator.new()
var client := Client.new()
var sequence := 0
var generation := 1
var checks := 0
var failures := 0
var effects := 0
var queries := 0
var guards := 0
var permitted := true
var stopped := {}
var trace := PackedStringArray()


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: " + label)


func _sample(reverse := false) -> Dictionary:
	sequence += 1
	var items := []
	var sight := []
	for id in [DOOR, WINDOW]:
		var row := {"id": id, "generation": generation if id == WINDOW else 1,
				"label": "Blue canopy" if id == DOOR else "Green canopy", "tags": ["physical"],
				"verbs": ["bring"], "names": ["umbrella", "伞"], "distance": 1, "alignment": 0}
		items.append(row)
		sight.append(Perception.sight(row))
	if reverse:
		items.reverse()
		sight.reverse()
	var frame := eyes.sample(ACTOR, 1, 17, sequence, sequence, sight, items)
	_check(frame.valid and frame.items.size() == 2 and frame.items[0].id == items[0].id and \
			frame.items[1].id == items[1].id, "fresh observation in requested sensor order")
	return frame


func _start(reverse_rank := false, unclear := false) -> Dictionary:
	var text := AMBIGUOUS if unclear else REQUEST
	var frame := _sample()
	var local := stream.ask(text, frame)
	_check(local.route == "clarify" and local.reason == "ambiguous" and not local.can_confirm and \
			stream.candidate_ids() == [DOOR, WINDOW], "two eligible local targets")
	var ranked := [
		{"target": DOOR, "label": "拿靠门的雨伞" if unclear else "Get the umbrella by the door"},
		{"target": WINDOW, "label": "拿靠窗的雨伞" if unclear else "Get the umbrella by the window"}
	]
	if reverse_rank:
		ranked.reverse()
	var job := stream.begin_review(local, frame, text, "zh-Hans" if unclear else "en", ranked, 10000)
	var pending := stream.current()
	_check(not job.is_empty() and stream.awaiting_review() and pending.route == "review" and \
			not pending.can_confirm and pending.token == "", "pending without a ticket")
	queries += 1
	_check(job.text == text and job.revision == queries and job.choices.size() == 2, "fresh wire revision")
	for i in 2:
		var choice: Dictionary = job.choices[i]
		_check(choice == {"id": "c%d" % (i + 1), "kind": "bring", "rank": i + 1, "label": ranked[i].label},
				"public aliases and labels")
	return job


func _expect(job: Dictionary, reply: Dictionary, source: String, reason: String, decision: String,
		id := "") -> void:
	var expected := {"id": job.id, "revision": job.revision, "source": source,
			"reason": reason, "decision": decision}
	if not id.is_empty():
		expected.choiceId = id
	_check(reply == expected, "correlated " + source + "/" + reason + "/" + decision)


func _guard(command: Dictionary) -> String:
	guards += 1
	if command.actor == ACTOR and command.verb == "bring" and command.target == WINDOW and \
			command.generation == generation and permitted:
		return ""
	return "permission_changed"


func _apply(command: Dictionary) -> bool:
	effects += 1
	return command.target == WINDOW and command.generation == generation and permitted


func _no_preview(disabled: bool) -> void:
	var job := _start(false, not disabled)
	var reply := await stream.query(job, client)
	if disabled:
		_expect(job, reply, "local", "disabled", "abstain")
	else:
		_expect(job, reply, "gguf", "ok", "clarify")
	var turn := stream.finish(job, reply, _sample(true))
	_check(turn.route == "clarify" and turn.reason == ("disabled" if disabled else "clarify") and \
			not turn.can_confirm and turn.token == "" and not stream.awaiting_review(), "clarification only")
	_check(not stream.confirm(turn.token, _sample(), _guard) and \
			not stream.settle(turn.token, _sample(), _guard, _apply) and effects == 0 and guards == 0,
			"no effects without a preview")
	trace.append(turn.reason)


func _reviewed(reverse_rank := false, replace_item := false, deny := false) -> void:
	var before := effects
	var previous_guards := guards
	var job := _start(reverse_rank)
	var reply := await stream.query(job, client)
	_expect(job, reply, "gguf", "ok", "preview", "c1" if reverse_rank else "c2")
	_check(stream.awaiting_review() and not stream.current().can_confirm and effects == before,
			"advice alone is inert")
	if replace_item:
		generation += 1
	var turn := stream.finish(job, reply, _sample(true))
	_check(not stream.awaiting_review() and stream.finish(job, reply, _sample()).is_empty() and \
			stream.current() == turn, "consume exactly once")
	if replace_item:
		_check(turn.route == "stale" and not turn.can_confirm and not stream.confirm(turn.token, _sample(), _guard) \
				and not stream.settle(turn.token, _sample(), _guard, _apply) and effects == before and \
				guards == previous_guards, "replacement invalidates a real answer")
		trace.append(reply.choiceId + "-" + turn.route)
		return
	_check(turn.can_confirm and turn.reason == "reviewed" and turn.target == WINDOW and \
			turn.verb == "bring" and turn.token != "", "private binding despite reordered observations")
	_check(not stream.settle(turn.token, _sample(), _guard, _apply) and effects == before, "no implicit consent")
	_check(stream.confirm(turn.token, _sample(), _guard) and stream.current().route == "running" and \
			effects == before, "explicit player confirmation")
	permitted = not deny
	var done := stream.settle(turn.token, _sample(true), _guard, _apply)
	permitted = true
	var result := stream.current()
	_check(done != deny and result.route == ("failed" if deny else "succeeded") and \
			(not deny or result.reason == "permission_changed"), "authority rechecked at settlement")
	_check(not stream.settle(turn.token, _sample(), _guard, _apply) and guards == previous_guards + 2 and \
			effects == before + (0 if deny else 1), "only one permitted effect")
	trace.append(reply.choiceId + "-" + result.route)


func _manual_input() -> void:
	_check(stream.awaiting_review(), "manual stop during active review")
	stopped = stream.ask("stop", _sample())


func _manual_stop() -> void:
	var before := effects
	var previous_guards := guards
	var job := _start()
	create_timer(0.09, true, false, true).timeout.connect(_manual_input, CONNECT_ONE_SHOT)
	var reply := await stream.query(job, client)
	# Cancelling an HTTPRequest can resume query inside ask(). Let the manual turn finish first.
	await process_frame
	_check(stopped.get("route") == "cancel" and reply.is_empty() and not stream.awaiting_review(),
			"manual stop retires the job")
	_check(stream.finish(job, reply, _sample()).is_empty() and stream.current() == stopped and \
			not stream.confirm(stopped.token, _sample(), _guard) and \
			not stream.settle(stopped.token, _sample(), _guard, _apply) and effects == before and \
			guards == previous_guards, "cancelled response cannot replace manual input")
	# Test-only receipt probe. This must hit the broker's spent-ID check.
	var proof := await client.review(job)
	_expect(job, proof, "local", "replay", "abstain")
	trace.append(stopped.route + "-" + proof.reason)


func _run() -> void:
	var mode := OS.get_environment("GAMECUE_BRIDGE_MODE")
	root.add_child(client)
	_check(mode in ["disabled", "native"] and world.reset(1) and stream.configure(world, eyes, VERBS, true),
			"test mode and coordinator")
	_check(client.configure(int(OS.get_environment("GAMECUE_BRIDGE_PORT")), OS.get_environment("GAMECUE_BRIDGE_TOKEN")),
			"trusted loopback client")
	await _no_preview(mode == "disabled")
	if mode == "native":
		await _reviewed()
		await _reviewed(true)
		await _reviewed(false, true)
		await _reviewed(false, false, true)
		await _manual_stop()
	stream.invalidate()
	client.queue_free()
	await process_frame
	print("GAMECUE_REVIEW_BRIDGE mode=%s queries=%d guards=%d effects=%d checks=%d trace=%s" % \
			[mode, queries, guards, effects, checks, ",".join(trace)])
	quit(0 if failures == 0 else 1)
