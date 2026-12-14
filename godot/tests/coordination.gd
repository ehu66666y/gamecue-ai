extends SceneTree
## Guards at the boundary between perception, local intent, asynchronous advice and consent.

const Coordinator := preload("res://addons/gamecue_ai/review_coordinator.gd")
const Perception := preload("res://addons/gamecue_ai/perception.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Client := preload("res://addons/gamecue_ai/review_client.gd")
const VERBS := {"scan": ["scan", "扫描"], "inspect": ["检查", "examine"]}
const OPTIONS := [{"target": "vault.a", "label": "Window terminal"}, {"target": "vault.b", "label": "Door terminal"}]

var world := Ledger.new()
var eyes := Perception.new("mei", 1)
var stream := Coordinator.new()
var sequence := 0
var checks := 0
var failures := 0
var effects := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		printerr("FAIL: ", reason)
		failures += 1


func sample(change := "", tick := 2, revision := 1) -> Dictionary:
	var allowed := []
	var evidence := []
	sequence += 1
	for i in (9 if change == "wide" else 2):
		var id := "vault." + String.chr(97 + i)
		var mint := i == 0
		var row := {"id": id, "generation": 2 if not mint and change == "generation" else 1,
				"label": "Mint terminal" if mint else "Amber terminal", "tags": ["physical"],
				"verbs": ["inspect" if not mint and change == "permission" else "scan"],
				"names": ["terminal", "终端", "mint" if mint else "amber"],
				"distance": 2 if change == "distance" else 1, "alignment": 0,
				"horizontal": 7 if change == "x" else i, "player_distance": 8 if change == "player" else i}
		allowed.append(row)
		if change != "covered":
			evidence.append(Perception.sight(row))
	if change == "swap":
		evidence.reverse()
		allowed.reverse()
	if change == "covered":
		evidence.append(Perception.sound("left", 43))
	return eyes.sample("mei", world._epoch, revision, tick, sequence, evidence, allowed)


func allow(_command: Dictionary) -> String:
	return ""


func apply(command: Dictionary) -> bool:
	effects += 1
	return command.target == "vault.b"


func pick(job: Dictionary, id := "c2") -> Dictionary:
	return {"id": job.id, "revision": job.revision, "source": "gguf",
			"decision": "preview", "choiceId": id, "reason": "ok"}


func start(deadline := 2000) -> Dictionary:
	var frame := sample()
	var t := stream.ask("scan terminal", frame)
	check(t.route == "clarify" and t.reason == "ambiguous", "local ambiguity " + str(t))
	var job := stream.begin_review(t, frame, "Scan the terminal by the door", "en", OPTIONS, deadline)
	check(not job.is_empty() and stream.awaiting_review() and not stream.current().can_confirm, "begin")
	return job


func _independent_worlds() -> void:
	var first := Ledger.new()
	var second := Ledger.new()
	var a := Perception.new("mei", 1)
	var b := Perception.new("mei", 1)
	var x := Coordinator.new()
	var y := Coordinator.new()
	var mint := {"id": "vault.a", "generation": 1, "label": "Mint terminal", "tags": [],
			"verbs": ["scan"], "names": ["mint", "terminal"], "distance": 1, "alignment": 0}
	var amber := mint.duplicate(true)
	amber.id = "vault.b"
	amber.label = "Amber terminal"
	amber.names = ["amber", "terminal"]
	var items := [mint, amber]
	var pulses := [Perception.sight(mint), Perception.sight(amber)]
	check(first.reset(1) and second.reset(1) and x.configure(first, a, VERBS, true) and
			y.configure(second, b, VERBS, true), "two worlds")
	var old := x.ask("scan mint", a.sample("mei", 1, 1, 1, 1, pulses, items))
	var frame := b.sample("mei", 1, 1, 1, 1, pulses, items)
	var foreign := y.ask("scan terminal", frame)
	check(y.begin_review(old, frame, "test", "en", OPTIONS).is_empty() and y.current() == foreign, "foreign review")
	check(x.configure(second, b, VERBS, true), "replace session at same epoch")
	var fresh := x.ask("scan amber", frame)
	check(old.token != fresh.token and fresh.can_confirm, "distinct world tokens")
	frame = b.sample("mei", 1, 1, 2, 2, pulses, items)
	check(not x.confirm(old.token, frame, allow), "earlier mouse release")
	check(x.confirm(fresh.token, frame, allow), "current button")
	check(not x.settle(old.token, b.sample("mei", 1, 1, 3, 3, pulses, items), allow, apply), "earlier callback")
	x.invalidate()


func _local() -> void:
	check(world.reset(1) and stream.configure(world, eyes, VERBS), "default configuration")
	var frame := sample()
	var ticket := stream.ask("scan mint", frame)
	check(ticket.can_confirm and stream.candidate_ids().is_empty(), "local default")
	check(stream.begin_review(ticket, frame, "text", "en", OPTIONS, 1000, true).is_empty() and \
			stream.current().can_confirm, "disabled")
	check(not stream.confirm(ticket.token, frame, allow) and not stream.current().can_confirm, "must resample")
	ticket = stream.ask("scan mint", sample())
	check(stream.confirm(ticket.token, sample(), allow), "local confirmation")
	check(not stream.settle(ticket.token, sample("covered"), allow, apply), "occlusion")
	ticket = stream.ask("scan mint", sample())
	check(not stream.confirm(ticket.token, sample(), func(_c): sample(); return ""), "resample in guard")
	ticket = stream.ask("scan mint", sample())
	check(not stream.confirm(ticket.token, sample(), func(_c): stream.invalidate(); return ""), "manual in guard")
	ticket = stream.ask("scan mint", sample())
	check(stream.ask("stop", {}).route == "stale" and not stream.confirm(ticket.token, sample(), allow), "invalid frame")
	check(stream.configure(world, eyes, VERBS, true, [], 15), "enabled")
	for text in ["stop", "don't scan mint", "what is that?", "取消", "别扫描终端"]:
		frame = sample()
		ticket = stream.ask(text, frame)
		check(not ticket.can_confirm and stream.begin_review(ticket, frame, text, "en", OPTIONS, 1000, true).is_empty(),
				"no escalation " + text)


func _bindings() -> void:
	var job := start()
	check(job.is_read_only() and job.choices.is_read_only() and job.choices[1].is_read_only(), "immutable offer")
	check(job.choices[1].kind == "custom" and job.choices[1].id == "c2" and job.choices[1].rank == 2 and \
			not JSON.stringify(job).contains("vault") and job.id.length() == 32, "projection")
	check(stream.current().token == "" and stream.current().route == "review", "no pending action")
	check(stream.finish(job.duplicate(true), pick(job), sample()).is_empty() and stream.awaiting_review(), "copied job")
	var t := stream.finish(job, pick(job), sample("swap"))
	check(t.can_confirm and t.target == "vault.b" and t.verb == "scan", "binding after reorder")
	check(stream.finish(job, pick(job, "c1"), sample()).is_empty() and stream.current() == t, "replay")
	check(not stream.settle(t.token, sample(), allow, apply), "no automatic consent")
	check(stream.confirm(t.token, sample(), allow), "reviewed confirmation")
	check(stream.settle(t.token, sample(), allow, apply) and not stream.settle(t.token, sample(), allow, apply) and \
			effects == 1 and stream.current().route == "succeeded", "one effect")
	var f := sample()
	var old := stream.ask("scan mint", f)
	check(stream.candidate_ids() == ["vault.a"] and old.can_confirm, "name restriction")
	check(stream.begin_review(old, f, "scan", "en", OPTIONS, 2000, true).is_empty() and not stream.current().can_confirm,
			"wrong rank veto")
	f = sample()
	old = stream.ask("scan mint", f)
	job = stream.begin_review(old, f, "scan", "en", OPTIONS.slice(0, 1), 2000, true)
	check(not job.is_empty() and not stream.confirm(old.token, sample(), allow), "old confirm disabled")
	t = stream.finish(job, pick(job, "c1"), sample())
	check(t.can_confirm and t.token != old.token and not stream.confirm(old.token, sample(), allow), "fresh token")
	check(stream.ask("stop", sample()).route == "cancel" and not stream.confirm(t.token, sample(), allow), "manual veto")
	f = sample("wide")
	t = stream.ask("scan terminal", f)
	check(stream.candidate_ids().is_empty() and stream.begin_review(t, f, "text", "en", OPTIONS).is_empty(), "no truncation")
	for wrong in [[], [OPTIONS[0], OPTIONS[0]], [OPTIONS[0], {"target": "vault.b", "label": " window terminal "}],
			[OPTIONS[0], {"target": "outside", "label": "Other"}], [OPTIONS[0], {"target": "vault.b", "label": "x\ny"}]]:
		f = sample()
		t = stream.ask("scan terminal", f)
		check(stream.begin_review(t, f, "check", "en", wrong).is_empty() and not stream.awaiting_review(), "bad binding")


func _stale() -> void:
	for change in ["distance", "x", "player", "permission", "generation", "covered", "wide", "expired", "superseded",
			"fake", "actor", "tick", "reload", "revision", "same"]:
		var job := start()
		var fresh := eyes._current if change == "same" else sample(change, 17 if change == "expired" else 2,
				2 if change == "revision" else 1)
		match change:
			"superseded": sample()
			"fake": fresh = fresh.duplicate(true)
			"actor": fresh = Perception.new("ren", world._epoch).sample("ren", world._epoch, 1, 2, 1, [], [])
			"tick": world.advance(3)
			"reload":
				world.reset(world._epoch + 1)
				eyes.reset(world._epoch)
				fresh = sample()
		var t := stream.finish(job, pick(job), fresh)
		check(t.route == "stale" and not t.can_confirm and not stream.awaiting_review(), "stale " + change)
		stream.invalidate()
		world.reset(world._epoch + 1)
		eyes.reset(world._epoch)


func _failures() -> void:
	for bad in [{"choiceId": "c0"}, {"choiceId": "c3"}, {"choiceId": "vault.b"}, {"choiceId": "c01"},
			{"choiceId": "c２"}, {"source": "local"}, {"source": "other"}, {"decision": "execute"},
			{"decision": "abstain"}, {"reason": "timeout"}, {"revision": 0}, {"id": ""}, {"extra": 1}]:
		var job := start()
		var wrong := pick(job)
		wrong.merge(bad, true)
		var t := stream.finish(job, wrong, sample())
		check(t.reason == "invalid_review" and not t.can_confirm and not stream.awaiting_review(), "bad response")
	var revise := start()
	var response := pick(revise)
	response.erase("choiceId")
	response.decision = "abstain"
	check(stream.finish(revise, response, sample()).route == "clarify", "abstain")
	var pending := start()
	check(stream.ask("stop", sample()).route == "cancel" and not stream.awaiting_review(), "stop during review")
	var latest := stream.ask("scan amber", sample())
	check(stream.finish(pending, pick(pending), sample()).is_empty() and latest == stream.current(), "late")
	var hung := start(1)
	# A simulated frame can advance faster than the monotonic clock.
	var until := Time.get_ticks_usec() + 2200
	while Time.get_ticks_usec() < until:
		await process_frame
	check(stream.finish(hung, pick(hung), sample()).reason == "timeout", "wall deadline")
	var never := start()
	check(stream.expire(17) and not stream.awaiting_review() and stream.finish(never, pick(never), sample()).is_empty(),
			"expire")
	var client := Client.new()
	root.add_child(client)
	var disabled := start()
	var reply := await stream.query(disabled, client)
	check(reply.reason == "unavailable" and (await stream.query(disabled, client)).is_empty(), "one dispatch")
	check(stream.finish(disabled, reply, sample()).reason == "unavailable", "unavailable")
	client.queue_free()


func _votes() -> void:
	var q := start()
	var scores := [-9000, 7001]
	var language := Plan.vote(q, "zh", scores, 6800, 400)
	scores[0] = 9999
	var vector := Plan.cosines(q, "retrieval", [0.6, 0.8], [[0, 1], [3, 4]], 9500, 2000)
	check(vector.scores == [8000, 10000], "fixed-point cosine")
	var one := Plan.combine(q, [language])
	check(one.next == "review" and one.reason == "quorum" and one.decisive == 1, "default two families")
	check(Plan.combine(q, [language], 1).next == "preview", "single family explicit")
	var plan := Plan.combine(q, [language, vector])
	check(plan.next == "preview" and plan.decisive == 2 and plan.choice_id == "c2" and \
			plan.request.choices[1].rank == 1 and q.choices[1].rank == 2, "matching families")
	for bad in [Plan.vote(q, "zh", scores, 0, 1), null, Plan.vote(q, "UPPER", scores, 0, 1),
			Plan.vote(q, "x", [10001, 0], 0, 1), Plan.vote(q, "x", [1], 0, 1), Plan.vote(q, "x", scores, 0, 0)]:
		check(Plan.combine(q, [language, bad]).is_empty(), "reject incomplete or duplicate ballot")
	for invalid in [[NAN], [INF], [0], [1, 2], ["x"]]:
		check(Plan.cosines(q, "vector", [1], [invalid, invalid], 1, 1).is_empty(), "bad vector")
	var tie := Plan.vote(q, "scene", [9700, 9700], 8100, 1)
	var weak := Plan.combine(q, [language, tie, vector])
	check(weak.next == "review" and weak.decisive == 2 and weak.reason == "uncertain", "weak vote veto")
	var split := Plan.combine(q, [language, Plan.vote(q, "scene", [9700, 900], 8100, 500), vector])
	check(split.next == "review" and split.disagreement and split.choice_id.is_empty(), "minority veto")
	for n in range(2, 17):
		var many := []
		for i in n:
			many.append(Plan.vote(q, "v%d" % i, [55, 500], 400, 100))
		check(Plan.combine(q, many).next == "preview", "family count")
	var reply := await stream.decide(q, [language, vector])
	check(reply.source == "ensemble" and reply.is_read_only(), "consensus never shared")
	var t := stream.finish(q, reply, sample())
	check(t.can_confirm and t.reason == "consensus" and t.target == "vault.b", "consensus preview")
	var fresh := start()
	check(Plan.combine(fresh, [language]).is_empty() and (await stream.decide(fresh, [language])).reason == "invalid",
			"stale vote")
	var forged := pick(fresh)
	forged.source = "ensemble"
	check(stream.finish(fresh, forged, sample()).reason == "invalid_review", "provider cannot claim agreement")
	fresh = start()
	check((await stream.decide(fresh, [Plan.vote(fresh, "en", scores, 0, 20)])).reason == "unavailable",
			"no client fallback")
	var next := start()
	reply = await stream.decide(next, [Plan.vote(next, "en", [1, 9], 2, 5), Plan.vote(next, "zh", [0, 0], 2, 5)])
	check(reply.reason == "unavailable" and stream.finish(next, reply, sample()).route == "clarify", "missing client")


func _run() -> void:
	_independent_worlds()
	_local()
	_bindings()
	_stale()
	await _votes()
	await _failures()
	check(effects == 1, "unexpected effect")
	print("GAMECUE_COORDINATION checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
