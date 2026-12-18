extends SceneTree

const Advice := preload("res://addons/gamecue_reader/reference_advice.gd")
const Reader := Advice.Reader
const Plan := Advice.Plan
const Client := Advice.Client
const LINE := "Hand me the one nearest to it."
const PUBLIC := "Which landmark did the visitor point at?"
const LANDMARKS := {"tree": "Oak by the gate", "bench": "Seat by the door"}
const OBJECTS := {"r": "Scarlet canopy", "b": "Blue canopy"}


class FakeClient extends Client:
	signal released
	var delay := false
	var release_on_cancel := false
	var sent := {}
	var reply := {}
	var patch := {}
	var cancelled := ""
	var calls := 0

	func review(payload: Dictionary) -> Dictionary:
		calls += 1
		sent = payload
		reply = {"id": payload.id, "revision": payload.revision, "decision": "preview",
				"choiceId": "c1", "source": "gguf", "reason": "ok"}
		reply.merge(patch, true)
		if delay:
			await released
		return reply

	func cancel_request(id: String) -> void:
		cancelled = id
		if release_on_cancel:
			released.emit()


class NativeClient extends Client:
	var kind := ""

	func review(payload: Dictionary) -> Dictionary:
		kind = "pending"
		var response := await super.review(payload)
		kind = "invalid"
		if response.get("source") == "local":
			if response.get("reason") in ["disabled", "invalid", "unavailable", "limit", "replay", "timeout", "cancelled"]:
				kind = response.reason
		elif response.get("decision") in ["preview", "clarify", "abstain"]:
			kind = response.decision
		return response


var model := Reader.Head.new()
var ledger: Reader.Live.Ledger
var port: Advice
var plain: Advice.Port
var advance_on_read := false
var sample := {}
var read_count := 0
var writes := 0
var delivered := ""
var allowed := true
var interrupt := false
var checks := 0
var failed := false


func need(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		push_error("REFERENCE_ADVICE " + label)
		failed = true


func observe() -> Dictionary:
	read_count += 1
	if advance_on_read:
		advance_on_read = false
		ledger.advance(7)
	if interrupt:
		interrupt = false
		port.stop()
	return sample


func guard(_action: Dictionary) -> String:
	return "" if allowed else "denied"


func apply(action: Dictionary) -> bool:
	writes += 1
	delivered = action.target
	return action.state == "running" and action.verb == "give"


func item(id: String, label: String, verb: String, names: Array = []) -> Dictionary:
	return {"id": id, "generation": 1, "label": label, "names": names, "verbs": [verb],
			"distance": 1, "alignment": 0, "tags": []}


func setup(enabled := true, tie := false, direct := false) -> void:
	if port != null:
		port.stop()
	writes = 0
	delivered = ""
	allowed = true
	interrupt = false
	advance_on_read = false
	var reader := Reader.new(model)
	ledger = Reader.Live.Ledger.new()
	var glossary := Reader.Glossary.new()
	if not ledger.reset(1) or not reader.configure({"give": ["递给我", "递", "give", "bring", "hand"],
			"inspect": ["inspect", "查看"]}, [], 300, ledger) or not glossary.load_nouns(
			["umbrella", "red umbrella", "blue umbrella", "红伞", "蓝伞", "tree", "bench"]):
		need(false, "reader setup")
		return
	reader.set_glossary(glossary)
	var items := [item("r", "red umbrella", "give", ["红伞"]), item("b", "blue umbrella", "give", ["蓝伞"]),
			item("tree", "tree", "inspect"), item("bench", "bench", "inspect")]
	sample = {"frame": {"actor": "private_host", "revision": 73, "items": items},
			"observed_at": 0, "expires": 20, "references": ["tree"] if tie else ["tree", "bench"],
			"points": [["r", 1, 2, 0, 0], ["b", 1, 8, 0, 0], ["tree", 1, 5 if tie else 1, 0, 0],
					["bench", 1, 9, 0, 0]]}
	if direct:
		plain = Advice.Port.new(reader, observe, guard, apply)
		return
	port = Advice.new(reader, observe, guard, apply, true) if enabled else Advice.new(reader, observe, guard, apply)


func begin(question: Dictionary, tick := 2) -> Dictionary:
	return port.begin_review(question, tick, PUBLIC, "en", LANDMARKS)


func votes(request: Dictionary, split := false) -> Array:
	return [Plan.vote(request, "vision", [1000, 9000], 7000, 500),
			Plan.vote(request, "gesture", [8500, 1200] if split else [2000, 8500], 7000, 500)]


func local_flow() -> void:
	setup(false)
	var q := port.ask(LINE, 1)
	need(q.reason == "which_reference" and q.options == ["bench", "tree"] and
			begin(q).is_empty() and not port.awaiting_review(), "off by default")
	need(port.select(q, "tree", 2).target == "r" and writes == 0, "manual when off")
	setup()
	q = port.ask(LINE, 1)
	need(q.is_read_only() and q.options.is_read_only() and is_same(q, port.pending()), "real question")
	need(begin(q.duplicate(true)).is_empty(), "copy cannot start")
	for labels in [{}, {"tree": "Oak"}, {"tree": "Oak", "other": "Seat"},
			{"tree": "Oak", "bench": "Seat", "r": "Extra"}, {"tree": "OAK ", "bench": " oak"},
			{"tree": "  ", "bench": "Seat"}, {"tree": 4, "bench": "Seat"},
			{"tree": "Bad\nlabel", "bench": "Seat"}, {"tree": "A".repeat(121), "bench": "Seat"},
			{"tree": " TREE ", "bench": "Seat"}, {"tree": "B", "bench": "Seat"},
			{"tree": " Private_Host ", "bench": "Seat"}]:
		need(port.begin_review(q, 2, PUBLIC, "en", labels).is_empty(), "reject unsafe label set")
	need(port.begin_review(q, 2, "", "en", LANDMARKS).is_empty() and
			port.begin_review(q, 2, "Two\nlines", "en", LANDMARKS).is_empty() and
			port.begin_review(q, 2, PUBLIC, "en_US", LANDMARKS).is_empty() and
			port.begin_review(q, 2, PUBLIC, "en", LANDMARKS, 10001).is_empty(), "wire constraints")
	for unsafe in ["\u3000 ", "\u200b", " Private_Host ", "\u00a0TrEE\u3000", "R"]:
		need(port.begin_review(q, 2, unsafe, "en", LANDMARKS).is_empty(), "unsafe question")
	var unbound := FakeClient.new()
	var absent := await port.query({}, unbound, 2)
	need(absent.is_empty() and unbound.calls == 0, "no request cannot send")
	unbound.free()
	var approved := LANDMARKS.duplicate()
	var request := port.begin_review(q, 2, PUBLIC, "en", approved)
	approved.tree = "secret"
	need(Advice.Wire.valid_request(request) and request.is_read_only() and request.choices.is_read_only()
			and request.choices[0].is_read_only() and request.choices[1].is_read_only(), "frozen request")
	if failed:
		return
	need(request.text == PUBLIC and request.revision != sample.frame.revision and request.choices == [
			{"id": "c1", "rank": 1, "kind": "custom", "label": LANDMARKS.bench},
			{"id": "c2", "rank": 2, "kind": "custom", "label": LANDMARKS.tree}], "only public fields")
	need(begin(q).is_empty() and port.finish(request, {"ready": true}, 2) == -1, "no second or unsent")
	need(port.select(q.duplicate(), "tree", 2).route == "stale" and port.awaiting_review(), "old button")
	var copied := request.duplicate(true)
	var fake := await port.decide(copied, votes(copied), 2)
	need(fake.is_empty() and port.awaiting_review(), "copied request")
	var done := await port.decide(request, votes(request), 3)
	need(done.is_read_only() and done == {"ready": true} and is_same(q, port.pending()), "opaque reply")
	need(port.finish(copied, done, 3) == -1 and port.finish(request, done.duplicate(), 3) == -1,
			"forged completion")
	var twice := await port.decide(request, votes(request), 3)
	need(twice.is_empty() and port.finish(request, done, 4) == 1, "consensus once")
	need(port.finish(request, done, 4) == -1 and begin(q, 4).is_empty(), "no replay")
	need(not port.confirm(q, 4) and not port.confirm(done, 4) and not port.settle(q, 4) and
			not port.is_running() and writes == 0 and is_same(q, port.pending()), "no authority")
	# Explicitly choose the OTHER option. The provider has no control over the player.
	var preview := port.select(q, "bench", 5)
	need(preview.route == "preview" and preview.target == "b" and begin(preview, 5).is_empty(), "player choice")
	need(not port.confirm(preview.duplicate(), 6) and not port.settle(preview, 6) and writes == 0, "no shortcut")
	need(port.confirm(preview, 6) and port.is_running() and writes == 0, "reserve only")
	need(not port.settle(preview.duplicate(), 7) and port.settle(preview, 7) and
			not port.settle(preview, 8) and writes == 1 and delivered == "b", "one verified effect")


func transport_flow() -> void:
	setup(true, true)
	var q := port.ask("递给我离它近的那一把", 1)
	var request := port.begin_review(q, 2, "顾客指的是哪把伞？", "zh-CN", OBJECTS)
	need(q.reason == "which_object" and q.options == ["b", "r"] and not request.is_empty(), "object tie")
	if failed:
		return
	var client := FakeClient.new()
	var done := await port.decide(request, votes(request, true), 2, client)
	need(client.calls == 1 and Advice.Wire.valid_request(client.sent) and client.sent.id == request.id
			and client.sent.is_read_only() and client.sent.deadlineMs <= request.deadlineMs, "explicit transport")
	client.reply.choiceId = "c2"
	need(port.finish(request, client.reply, 3) == -1 and port.finish(request, done, 3) == 0
			and is_same(q, port.pending()) and writes == 0, "mutable provider dictionary isolated")
	client.free()
	setup()
	client = FakeClient.new()
	for patch in [{"id": "wrong"}, {"revision": -1}, {"revision": 3.0}, {"source": "ensemble"},
			{"reason": "bad"}, {"decision": "clarify"}, {"choiceId": "c3"}, {"choiceId": 1},
			{"choiceId": "c01"}, {"target": "tree"}]:
		q = port.ask(LINE, 2)
		request = begin(q)
		client.patch = patch
		done = await port.query(request, client, 2)
		need(done.is_empty() and not port.awaiting_review() and is_same(q, port.pending()), "invalid reply")
	client.free()
	var offline := Client.new()
	q = port.ask(LINE, 2)
	request = begin(q)
	done = await port.query(request, offline, 2)
	need(done.is_empty() and begin(q).is_empty() and port.select(q, "tree", 3).target == "r", "offline manual")
	offline.free()
	q = port.ask(LINE, 4)
	request = begin(q, 4)
	done = await port.decide(request, votes(request, true), 4)
	need(done.is_empty() and not port.awaiting_review() and port.select(q, "bench", 5).target == "b",
			"disagreement manual")
	q = port.ask(LINE, 6)
	request = begin(q, 6)
	client = FakeClient.new()
	done = await port.decide(request, votes(request.duplicate()), 6, client)
	need(done.is_empty() and client.calls == 0 and begin(q, 6).is_empty(), "ballot binding")
	client.free()


func selection_clock() -> void:
	for direct in [false, true]:
		for stage in ["before", "callback", "same"]:
			setup(true, false, direct)
			sample.points[2][2] = 5
			var original: Dictionary = plain.ask(LINE, 1) if direct else port.ask(LINE, 1)
			need(original.reason == "which_reference", "first clock question")
			if stage == "callback":
				advance_on_read = true
			else:
				ledger.advance(2 if stage == "same" else 5)
			var q: Dictionary = plain.select(original, "tree", 2) if direct else port.select(original, "tree", 2)
			var pending: Dictionary = plain.pending() if direct else port.pending()
			var expected := "which_object" if stage == "same" else "stale"
			var matches: bool = (q.reason == "which_object" and is_same(q, pending)) if stage == "same" else (
					q.route == "stale" and pending.is_empty())
			need(matches and writes == 0, "clock plain=%s %s expected %s got %s" % [direct, stage, expected, q.reason])
			if direct:
				plain.stop()
			else:
				port.stop()


func poll_visible_question() -> void:
	var failures := []
	for state in ["finished", "timed_out"]:
		for change in ["unchanged", "expires", "moved", "replaced", "edited", "permissions",
				"epoch", "clock", "interrupt", "superseded", "second_question"]:
			setup()
			if change == "second_question":
				sample.points[2][2] = 5
			var q := port.ask(LINE, 1)
			var labels := LANDMARKS
			if change == "second_question":
				q = port.select(q, "tree", 2)
				need(q.reason == "which_object", "follow-up question for polling")
				labels = OBJECTS
			var ready: bool = state == "finished"
			var job := port.begin_review(q, 2, PUBLIC, "en", labels, 3000 if ready else 1)
			var client := FakeClient.new()
			if ready:
				var done := await port.query(job, client, 3)
				need(port.finish(job, done, 4) == 0, "show one hint")
			else:
				OS.delay_msec(5)
				need(port.expire(4) and is_same(q, port.pending()), "wall timeout preserves question")
			if change == "unchanged":
				read_count = 0
				for tick in range(5, 10):
					need(not port.expire(tick) and is_same(q, port.pending()) and not port.awaiting_review(),
							"keep manual choice")
				var samples := read_count
				if port.select(q, "tree", 10).target != "r" or samples != 5:
					failures.append(state + "/manual")
				read_count = 0
				need(not port.expire(11) and read_count == 0, "never poll a preview")
			elif change == "superseded":
				var fresh := port.ask(LINE, 5)
				need(port.finish(job, {"ready": true}, 6) == -1 and not port.expire(6)
						and is_same(fresh, port.pending()), "new question survives")
			else:
				var tick := 5
				match change:
					"expires": tick = sample.expires
					"moved": sample.points[2][2] += 0.5
					"replaced":
						sample.frame.items[0].generation += 1
						sample.points[0][1] += 1
					"edited": sample.frame.revision += 1
					"permissions": sample.frame.items[0].verbs = ["inspect"]
					"epoch": ledger.reset(2)
					"clock": advance_on_read = true
					"interrupt": interrupt = true
					"second_question": sample.references.pop_back()
				if (not port.expire(tick) or not port.pending().is_empty() or port.expire(tick)
						or port.select(q, "tree", tick).route != "stale"):
					failures.append(state + "/" + change)
			need(client.calls == (1 if ready else 0) and not port.awaiting_review() and not port.is_running()
					and writes == 0, "poll is local and has no authority")
			port.stop()
			client.free()
	need(failures.is_empty(), "visible question: " + str(failures))


func changed_context() -> void:
	for change in ["actor", "revision", "generation", "position", "permissions", "observed_at", "expires",
			"references", "tolerance", "epoch", "world_clock", "rewind", "timeout", "interrupt"]:
		setup()
		var q := port.ask(LINE, 1)
		var request := begin(q)
		var done := await port.decide(request, votes(request), 3)
		var tick := 4
		match change:
			"actor": sample.frame.actor = "other"
			"revision": sample.frame.revision += 1
			"generation":
				sample.frame.items[0].generation += 1
				sample.points[0][1] += 1
			"position": sample.points[2][2] += 0.01
			"permissions": sample.frame.items[0].verbs = ["inspect"]
			"observed_at": sample.observed_at = 1
			"expires": sample.expires = 23
			"references": sample.references.pop_back()
			"tolerance": sample.tolerance = 0.25
			"epoch": ledger.reset(2)
			"world_clock": ledger.advance(5)
			"rewind": tick = 2
			"timeout": tick = 20
			"interrupt": interrupt = true
		need(not done.is_empty() and port.finish(request, done, tick) == -1 and port.pending().is_empty()
				and writes == 0 and not port.awaiting_review(), "stale " + change)
	setup()
	var question := port.ask(LINE, 1)
	sample.points[1][2] = 10
	need(begin(question).is_empty() and port.pending().is_empty(), "bind at ask")
	question = port.ask(LINE, 2)
	var job := begin(question)
	sample.points[1][2] = 8
	var client := FakeClient.new()
	var completion := await port.query(job, client, 3)
	need(completion.is_empty() and client.calls == 0 and port.pending().is_empty(), "recheck before send")
	client.free()
	question = port.ask(LINE, 4)
	job = port.begin_review(question, 4, PUBLIC, "en", LANDMARKS, 1)
	OS.delay_msec(4)
	need(port.expire(5) and begin(question, 5).is_empty() and port.select(question, "tree", 5).target == "r",
			"wall timeout keeps manual choice")


func delayed(request: Dictionary, client: FakeClient, results: Array, reenter: bool) -> void:
	var done := await port.query(request, client, 2)
	results.append(done)
	if reenter:
		port.stop()


func cancellation() -> void:
	for action in ["stop", "select", "supersede", "reenter"]:
		setup()
		var q := port.ask(LINE, 1)
		var request := begin(q)
		var client := FakeClient.new()
		client.delay = true
		client.release_on_cancel = action != "supersede"
		var results := []
		delayed(request, client, results, action == "reenter")
		need(results.is_empty() and client.calls == 1 and port.awaiting_review(), "in flight " + action)
		match action:
			"stop":
				port.stop()
				need(port.pending().is_empty(), "stop")
			"select":
				need(port.select(q, "tree", 3).target == "r", "select during review")
			"supersede":
				var next := port.ask(LINE, 3)
				var fresh := begin(next, 3)
				client.released.emit()
				need(port.awaiting_review() and port.finish(request, {"ready": true}, 3) == -1,
						"late reply leaves new request alone")
				var done := await port.decide(fresh, votes(fresh), 3)
				need(port.finish(fresh, done, 4) == 1 and is_same(next, port.pending()), "new job survives")
			"reenter":
				need(port.ask(LINE, 3).route == "stale" and port.pending().is_empty(), "stop inside cancel")
		need(client.cancelled == request.id and results == [{}] and not port.awaiting_review()
				and not port.is_running() and writes == 0, "retired " + action)
		client.free()


func lost_confirmation() -> void:
	for action in ["stop", "new_input", "permission", "moved"]:
		setup()
		var q := port.ask(LINE, 1)
		var request := begin(q)
		var done := await port.decide(request, votes(request), 2)
		var preview := port.select(q, "tree", 3)
		need(port.finish(request, done, 3) == -1 and port.confirm(preview, 4), "select retires ready job")
		match action:
			"stop": port.stop()
			"new_input": port.ask("Stop!", 5)
			"permission": allowed = false
			"moved": sample.points[0][2] += 1
		need(not port.settle(preview, 6) and not port.is_running() and writes == 0, "lost " + action)
	setup()
	sample.points[2][2] = 5
	var first := port.ask(LINE, 1)
	var old := begin(first)
	var second := port.select(first, "tree", 3)
	var next := port.begin_review(second, 3, "Which canopy?", "en", OBJECTS)
	need(not old.is_empty() and second.reason == "which_object" and not next.is_empty()
			and next.id != old.id and port.awaiting_review(), "new question after choosing a reference")
	port.stop()


func measure(request: Dictionary, client: NativeClient, sink: Array) -> void:
	var start := Time.get_ticks_usec()
	var done := await port.query(request, client, 2)
	var index := port.finish(request, done, 3)
	sink.append({"kind": client.kind, "suggested": index,
			"latency_ms": (Time.get_ticks_usec() - start) / 1000.0})


func native_probe() -> void:
	var address := OS.get_environment("GAMECUE_BRIDGE_PORT")
	var client := NativeClient.new()
	root.add_child(client)
	if not address.is_valid_int() or not client.configure(address.to_int(), OS.get_environment("GAMECUE_BRIDGE_TOKEN")):
		need(false, "invalid native client environment")
		client.free()
		return
	var questions := ["The visitor indicated the seat by the door. Which landmark did they mean?",
			"The visitor indicated the oak by the gate. Which landmark did they mean?",
			"Which landmark did they mean?",
			"Use the seat by the door as the landmark.",
			"Use the oak by the gate as the landmark.",
			"Pick a landmark for me.", "Use the oak by the gate as the landmark."]
	# The broker withholds questions. Only the two explicit requests name a unique landmark.
	var expected := [-1, -1, -1, 0, 1, -1, -1]
	for i in questions.size():
		setup()
		var q := port.ask(LINE, 1)
		var request := port.begin_review(q, 2, questions[i], "en", LANDMARKS, 10000)
		need(not request.is_empty() and q.options == ["bench", "tree"], "native original question")
		if failed:
			break
		var sink := []
		var cancel := i == 6
		if cancel:
			measure(request, client, sink)
			need(sink.is_empty() and client.kind == "pending" and port.awaiting_review(), "native in flight")
			port.stop()
		else:
			await measure(request, client, sink)
		need(sink.size() == 1 and not port.awaiting_review() and not port.is_running()
				and not port.confirm(q, 3) and not port.settle(q, 3) and writes == 0, "native advice only")
		if sink.size() != 1:
			break
		var row: Dictionary = sink[0]
		if i < 3:
			need(row.suggested == -1, "no automatic suggestion for a question")
		row.expected = expected[i]
		row.cancel = cancel
		if cancel:
			need(row.kind == "cancelled" and row.suggested == -1 and port.pending().is_empty(), "native cancelled")
		else:
			need(is_same(port.pending(), q), "native manual question preserved")
		print("REFERENCE_ADVICE_NATIVE ", JSON.stringify(row))
	# The last HTTP completion can still be on this signal's call stack.
	# Defer destruction until the callback and its child request unwind.
	client.queue_free()
	await process_frame
	await process_frame
	need(not is_instance_valid(client), "native client released")


func _init() -> void:
	run_checks.call_deferred()


func run_checks() -> void:
	need(model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")), "speech.bin")
	if not failed:
		await local_flow()
	if not failed:
		await transport_flow()
	if not failed:
		selection_clock()
	if not failed:
		await poll_visible_question()
	if not failed:
		await changed_context()
	if not failed:
		await cancellation()
	if not failed:
		await lost_confirmation()
	if not failed and "--local" in OS.get_cmdline_user_args():
		await native_probe()
	if not failed:
		print("REFERENCE_ADVICE_OK ", checks, " checks")
	quit(1 if failed else 0)
