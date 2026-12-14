extends SceneTree
## Star Chimes. Two listeners annotate an imaginary score, never physical devices.
## No network, microphone, models, files, real people or hardware controls.
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const P := preload("res://addons/gamecue_ai/perception.gd")
const Coordinator := preload("res://addons/gamecue_ai/review_coordinator.gd")
const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Scene := preload("res://addons/gamecue_ai/scene_reference.gd")
const Attributes := preload("res://addons/gamecue_ai/attribute_evidence.gd")
const Client := preload("res://addons/gamecue_ai/review_client.gd")
const VERBS := {"annotate": ["annotate", "记谱"]}
const COLORS := {"gold": ["gold", "金色"], "violet": ["violet", "紫色"]}
const SEATS := {"io": Vector2(-2, 0), "sol": Vector2(2, 0)}
const W := "music.w"
const E := "music.e"
const CASES := [1, 2, 7, 8, 9, 16, 32, 64, 96, 100, 112, 127, 128]

var world := Ledger.new()
var listeners := {}
var chimes := []
var journal := []
var clock := 0
var revision := 1
var lang := "en"
var screen_down := false
var denied := {}
var failed := 0
var checked := 0
var reviewer: Client


class EchoReviewer extends Client:
	var calls := 0
	var private_id_leak := false

	func review(payload: Dictionary) -> Dictionary:
		calls += 1
		# No service. Return one frame later, and only on the authored gold case.
		await get_tree().process_frame
		for choice in payload.choices:
			if choice.id.begins_with("music.") or choice.has("target"):
				private_id_leak = true
			if "Gold" in choice.label or "金色" in choice.label:
				return {"id": payload.id, "revision": payload.revision, "decision": "preview",
					"choiceId": choice.id, "source": "gguf", "reason": "ok"}
		return {}


func local(en: String, zh: String) -> String:
	return zh if lang == "zh-Hans" else en


func check(case_name: String, ok: bool, detail := {}) -> void:
	checked += 1
	failed += 0 if ok else 1
	print("CHIME ", JSON.stringify({"case": case_name, "lang": lang, "pass": ok,
			"details": detail, "writes": journal.size(), "clock": clock}))


func summary(turn: Dictionary) -> Dictionary:
	var out := {}
	for field in ["route", "reason", "target", "can_confirm", "verb"]:
		if turn.has(field):
			out[field] = turn[field]
	return out


func row(id: String, x: float, label: String, aliases: Array, colors: Array) -> Dictionary:
	return {"x": x, "info": {"id": id, "generation": 1, "label": label, "verbs": ["annotate"],
			"names": aliases, "tags": colors, "distance": 8, "alignment": 1}}


func layout(count: int) -> void:
	chimes.clear()
	chimes.append(row(W, -2, local("Gold chime in Lyra", "天琴座金色音铃"),
			["chime", "音铃", "willow", "柳叶"], ["gold"]))
	for i in range(1, count - 1):
		chimes.append(row("music.middle%d" % i, i + 3, local("Note %d" % i, "音符%d" % i),
				["note", "音符"], []))
	if count > 1:
		chimes.append(row(E, 2, local("Violet chime in Cygnus", "天鹅座紫色音铃"),
				["chime", "音铃", "iris", "鸢尾"], ["violet"]))
	revision += 1


func start_world(use_review: bool) -> bool:
	world = Ledger.new()
	if not world.reset(1):
		return false
	listeners.clear()
	journal.clear()
	clock = 0
	screen_down = false
	denied.clear()
	for actor in SEATS:
		var eyes := P.new(actor, 1, 4, 8)
		var stream
		if use_review:
			stream = Coordinator.new()
			if not stream.configure(world, eyes, VERBS, true):
				return false
		else:
			stream = Commands.new()
			if not stream.configure(VERBS, [], 12, world, true):
				return false
		listeners[actor] = {"eyes": eyes, "stream": stream, "seq": 0}
	return true


func clear_line(actor: String, bell: Dictionary) -> bool:
	if not screen_down:
		return true
	# Bell is at (x,8). A screen crossing y=4 spans -2.5..-1.5.
	var cross_x: float = (SEATS[actor].x + bell.x) * 0.5
	return cross_x < -2.5 or cross_x > -1.5


func permitted(actor: String, bell: Dictionary) -> bool:
	return denied.get(actor, "") != bell.info.id and clear_line(actor, bell)


func observe(actor: String, pulse := false) -> Dictionary:
	clock += 1
	var listener: Dictionary = listeners[actor]
	listener.seq += 1
	var sensed := []
	var live := []
	if pulse:
		sensed.append(P.sound("unknown", 47))
	for bell in chimes:
		if clear_line(actor, bell):
			sensed.append(P.sight(bell.info, 93, "front"))
	for bell in chimes:
		if permitted(actor, bell):
			live.append(bell.info)
	return listener.eyes.sample(actor, 1, revision, clock, listener.seq, sensed, live)


func guard(action: Dictionary, actor: String) -> String:
	if action.actor == actor and action.verb == "annotate":
		for bell in chimes:
			if bell.info.id == action.target and bell.info.generation == action.generation \
					and action.verb in bell.info.verbs and permitted(actor, bell):
				return ""
	return "unavailable"


func record(action: Dictionary, actor: String) -> bool:
	if guard(action, actor) != "":
		return false
	var note := [action.actor, action.target, action.generation]
	journal.append(note)
	return journal.back() == note


func location(text: String) -> Array:
	return [1, 2 if "Lyra" in text or "天琴座" in text else 0,
			2 if "Cygnus" in text or "天鹅座" in text else 0]


func propose(actor: String, line: String, share := false) -> Dictionary:
	var frame := observe(actor)
	var stream = listeners[actor].stream
	var turn: Dictionary = stream.ask(line, frame)
	var ids: Array = stream.candidate_ids()
	if turn.get("route") != "clarify" or ids.size() < 2 or ids.size() > 8:
		return turn
	var offered: Array = frame.items.filter(func(item): return item.id in ids)
	var options := offered.map(func(item): return {"target": item.id, "label": item.label})
	var q: Dictionary = stream.begin_review(turn, frame, line, lang, options, 2000)
	if q.is_empty():
		return stream.current()
	var rows := []
	var vectors := []
	for choice in q.choices:
		var tag: String = offered[choice.rank - 1].tags[0]
		rows.append(Scene.publish(q, choice, [COLORS[tag]]))
		vectors.append(location(choice.label))
	var color := Attributes.vote(q, rows, ["chime", "音铃"], ["annotate", "记谱"])
	var stars := Plan.cosines(q, "constellation", location(q.text), vectors, 9000, 1000)
	var serial: int = stream.current().turn
	var reply: Dictionary = await stream.decide(q, [color, stars], reviewer if share else null)
	if stream.current().get("turn") != serial:
		return {}
	return stream.finish(q, reply, observe(actor))


func confirm(actor: String, shown: Dictionary) -> bool:
	return listeners[actor].stream.confirm(shown.get("token", ""), observe(actor), guard.bind(actor))


func settle(actor: String, shown: Dictionary) -> bool:
	return listeners[actor].stream.settle(shown.get("token", ""), observe(actor), guard.bind(actor), record.bind(actor))


func preview(turn: Dictionary, id: String) -> bool:
	return turn.get("can_confirm", false) and turn.get("target", "") == id


func cancel_while_waiting(actor: String) -> void:
	var stop: Dictionary = listeners[actor].stream.ask(local("stop", "停"), observe(actor))
	check("stop_pending", stop.get("route") == "cancel", summary(stop))


func exercise() -> void:
	layout(2)
	var west := local("Annotate the gold chime by Lyra", "记谱天琴座的金色音铃")
	var east := local("Annotate the violet chime by Cygnus", "记谱天鹅座的紫色音铃")
	var short_line := local("Annotate the gold chime", "记谱金色音铃")
	var before: int = reviewer.calls
	var io := await propose("io", west, true)
	var sol := await propose("sol", east, true)
	check("dual_local", preview(io, W) and preview(sol, E) and reviewer.calls == before \
			and io.get("reason") == "consensus" and sol.get("reason") == "consensus" \
			and journal.is_empty(), {"io": summary(io), "sol": summary(sol)})
	var cancelled: Dictionary = listeners.io.stream.ask(local("stop", "停"), observe("io"))
	check("manual_stop", cancelled.get("route") == "cancel" and not confirm("io", io) \
			and not settle("io", io) and journal.is_empty(), summary(cancelled))
	check("other_listener_survives", confirm("sol", sol) and journal.is_empty() and settle("sol", sol) \
			and not settle("sol", sol) and journal == [["sol", E, 1]])
	io = await propose("io", west)
	# Movement across one listener's view leaves the other sight line clear.
	screen_down = true
	var first := observe("io", true)
	var second := observe("sol")
	check("separate_views", first.items.size() == 1 and first.items[0].id == E \
			and second.items.size() == 2 and P.for_signal(first).next == "listen" \
			and not confirm("io", io), {"io_count": first.items.size(), "sol_count": second.items.size()})
	screen_down = false
	io = await propose("io", west)
	var consent := confirm("io", io)
	denied.io = W
	revision += 1
	var masked := observe("io")
	var refused := not settle("io", io)
	denied.erase("io")
	revision += 1
	check("permission_revoked_and_restored", consent and masked.items.size() == 1 and refused \
			and not settle("io", io) and journal.size() == 1)
	io = await propose("io", west)
	consent = confirm("io", io)
	chimes[0].info.generation += 1
	revision += 1
	check("id_recycled", consent and not settle("io", io) and journal.size() == 1)
	io = await propose("io", west)
	clock += 301
	check("expired", preview(io, W) and not confirm("io", io) and journal.size() == 1)
	io = await propose("io", west)
	var fresh := await propose("io", east)
	check("retarget", preview(fresh, E) and not confirm("io", io) and confirm("io", fresh) \
			and settle("io", fresh) and journal.back() == ["io", E, 1] and journal.size() == 2)
	var kept := await propose("io", short_line)
	check("private", not kept.get("can_confirm", false) and reviewer.calls == before, summary(kept))
	var reviewed := await propose("io", short_line, true)
	check("callback", preview(reviewed, W) and reviewer.calls == before + 1 \
			and not reviewer.private_id_leak and confirm("io", reviewed) and settle("io", reviewed) \
			and journal.back() == ["io", W, 2], summary(reviewed))
	cancel_while_waiting.call_deferred("io")
	var retired := await propose("io", short_line, true)
	await process_frame
	check("retired_callback", retired.is_empty() and reviewer.calls == before + 2 and journal.size() == 3,
			summary(retired))


func view(actor: String) -> Dictionary:
	var frame := observe(actor)
	if not frame.get("valid", false):
		return {}
	return {"actor": frame.actor, "revision": frame.revision, "items": frame.items}


func scale(count: int) -> void:
	layout(count)
	var stream = listeners.sol.stream
	var start := Time.get_ticks_usec()
	var frame := view("sol")
	var common: Dictionary = stream.ask(local("Annotate the chime", "记谱音铃"), frame, clock)
	var common_us := Time.get_ticks_usec() - start
	var ambiguity: bool = preview(common, W) if count == 1 else common.get("route") == "clarify"
	start = Time.get_ticks_usec()
	frame = view("sol")
	var exact: Dictionary = stream.ask(local("Annotate willow", "记谱柳叶") if count == 1 else \
			local("Annotate iris", "记谱鸢尾"), frame, clock)
	var exact_us := Time.get_ticks_usec() - start
	var target := W if count == 1 else E
	var initial := journal.size()
	var fresh := view("sol")
	var accepted: bool = stream.confirm(exact.get("token", ""), fresh, clock, guard.bind("sol"))
	fresh = view("sol")
	var committed: bool = stream.settle(exact.get("token", ""), fresh, clock, guard.bind("sol"), record.bind("sol"))
	fresh = view("sol")
	var replayed: bool = stream.settle(exact.get("token", ""), fresh, clock, guard.bind("sol"), record.bind("sol"))
	check("density_%03d" % count, ambiguity and frame.items.size() == count and preview(exact, target) \
			and accepted and committed and not replayed and journal.size() == initial + 1 \
			and journal.back() == ["sol", target, 1], {"common": summary(common), "exact": summary(exact),
			"common_us": common_us, "exact_us": exact_us, "visible": frame.items.size()})


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	reviewer = EchoReviewer.new()
	root.add_child(reviewer)
	for language in ["en", "zh-Hans"]:
		lang = language
		if not start_world(true):
			quit(2)
			return
		await exercise()
		if not start_world(false):
			quit(3)
			return
		for count in CASES:
			scale(count)
	print("CHIME_TOTAL ", JSON.stringify({"checked": checked, "failed": failed, "callbacks": reviewer.calls}))
	quit(1 if failed else 0)
