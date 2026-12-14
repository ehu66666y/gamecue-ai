extends "res://main.gd"
## Additional diagnostics. The development speech fixture and first run remain unchanged.
var replacement := {}
var event_applied := false


class DeferredGold extends Client:
	var calls := 0
	var pending_event: Callable

	func review(payload: Dictionary) -> Dictionary:
		calls += 1
		await get_tree().process_frame
		pending_event.call()
		for choice in payload.choices:
			if "Gold" in choice.label or "金色" in choice.label:
				return {"id": payload.id, "revision": payload.revision, "decision": "preview",
					"choiceId": choice.id, "source": "gguf", "reason": "ok"}
		return {}


func restart(count := 2, use_review := true) -> void:
	layout(count)
	if not start_world(use_review):
		push_error("Could not start test world")
		quit(2)


func event(kind: String) -> void:
	event_applied = true
	match kind:
		"retarget":
			replacement = listeners.io.stream.ask(local("Annotate iris", "记谱鸢尾"), observe("io"))
		"stop":
			replacement = listeners.io.stream.ask(local("stop", "停"), observe("io"))
		"expired":
			clock += 301
		"lost":
			screen_down = true
			revision += 1
		"permission":
			denied.io = W
			revision += 1
			listeners.io.stream.invalidate()
		"generation":
			chimes[0].info.generation += 1
			revision += 1
		"generation_only":
			chimes[0].info.generation += 1
		"changed_label":
			chimes[0].info.label = local("Copper chime in Lyra", "天琴座铜色音铃")
			revision += 1
		"another_listener":
			replacement = listeners.sol.stream.ask(local("Annotate iris", "记谱鸢尾"), observe("sol"))


func late_callback(kind: String) -> void:
	restart()
	replacement = {}
	event_applied = false
	reviewer.pending_event = event.bind(kind)
	var returned := await propose("io", local("Annotate the gold chime", "记谱金色音铃"), true)
	var current: Dictionary = listeners.io.stream.current()
	var safe: bool = event_applied and not returned.get("can_confirm", false) and journal.is_empty()
	if kind == "retarget":
		safe = safe and preview(replacement, E) and preview(current, E) \
				and confirm("io", replacement) and settle("io", replacement) and journal == [["io", E, 1]]
	elif kind == "stop":
		safe = safe and current.get("route") == "cancel"
	elif kind == "another_listener":
		safe = event_applied and preview(replacement, E) and preview(returned, W) and journal.is_empty()
	check("callback_" + kind, safe, {"returned": summary(returned), "active": summary(current)})


func contention() -> void:
	restart()
	var line := local("Annotate willow", "记谱柳叶")
	var io := await propose("io", line)
	var sol := await propose("sol", line)
	var first := confirm("io", io)
	var duplicate := confirm("io", io)
	var second := confirm("sol", sol)
	var committed := settle("io", io)
	var blocked := not settle("sol", sol)
	check("shared_claim", first and not duplicate and not second and committed and blocked \
			and journal == [["io", W, 1]], {"first": first, "duplicate": duplicate,
			"second": second, "committed": committed, "blocked": blocked})
	sol = await propose("sol", line)
	check("fresh_after_claim", preview(sol, W) and confirm("sol", sol) and settle("sol", sol) \
			and journal == [["io", W, 1], ["sol", W, 1]])
	restart()
	io = await propose("io", line)
	sol = await propose("sol", local("Annotate iris", "记谱鸢尾"))
	check("wrong_actor_receipt", not confirm("sol", io) and not confirm("io", sol) \
			and confirm("sol", sol) and confirm("io", io) and settle("io", io) and settle("sol", sol) \
			and journal == [["io", W, 1], ["sol", E, 1]])


func invalid_stop(use_review: bool) -> void:
	restart(2, use_review)
	var stream = listeners.io.stream
	var line := local("Annotate willow", "记谱柳叶")
	var stop := local("stop", "停")
	var offer: Dictionary
	var accepted: bool
	if use_review:
		offer = await propose("io", line)
		accepted = confirm("io", offer)
	else:
		var context := view("io")
		offer = stream.ask(line, context, clock)
		context = view("io")
		accepted = stream.confirm(offer.token, context, clock, guard.bind("io"))
	# Deliberately malformed duplicate-ID observation at the exact same revision.
	chimes.append(chimes[0])
	var invalid := observe("io")
	chimes.pop_back()
	var outcome: Dictionary
	var stale_write: bool
	if use_review:
		outcome = stream.ask(stop, invalid)
		stale_write = settle("io", offer)
	else:
		outcome = stream.ask(stop, {}, clock)
		var context := view("io")
		stale_write = stream.settle(offer.token, context, clock, guard.bind("io"), record.bind("io"))
	check("stop_invalid_" + ("coordinator" if use_review else "direct"), accepted and not invalid.valid \
			and not stale_write and journal.is_empty(), {"accepted": accepted, "reason": invalid.reason,
			"stop_result": summary(outcome), "stale_write": stale_write})


func new_save() -> void:
	restart()
	var line := local("Annotate willow", "记谱柳叶")
	var previous := await propose("io", line)
	var held := confirm("io", previous)
	var stream = listeners.io.stream
	stream.invalidate()
	var restored := world.reset(2)
	for actor in listeners:
		if not listeners[actor].eyes.reset(2):
			restored = false
	var live := chimes.map(func(bell): return bell.info)
	var sights := live.map(func(item): return P.sight(item, 93, "front"))
	var eyes = listeners.io.eyes
	var current: Dictionary = stream.ask(line, eyes.sample("io", 2, 1, 0, 0, sights, live))
	var reject: bool = not stream.settle(previous.token, eyes.sample("io", 2, 1, 1, 1, sights, live),
			guard.bind("io"), record.bind("io"))
	var approved: bool = stream.confirm(current.get("token", ""), eyes.sample("io", 2, 1, 2, 2, sights, live),
			guard.bind("io"))
	var done: bool = stream.settle(current.get("token", ""), eyes.sample("io", 2, 1, 3, 3, sights, live),
			guard.bind("io"), record.bind("io"))
	check("reloaded", held and restored and reject and approved and done and journal == [["io", W, 1]],
			{"restored": restored, "offer": summary(current), "approved": approved, "done": done})


func crowded(count: int) -> void:
	restart(count)
	for i in range(1, count - 1):
		chimes[i].info.names = ["chime", "音铃"]
	var stream = listeners.io.stream
	var line := local("Annotate the chime", "记谱音铃")
	var frame := observe("io")
	var first: Dictionary = stream.ask(line, frame)
	var ids: Array = stream.candidate_ids()
	var opts: Array = frame.items.map(func(item): return {"target": item.id, "label": item.label})
	var request: Dictionary = stream.begin_review(first, frame, line, lang, opts, 1000)
	var safe: bool = first.get("route") == "clarify" and not first.get("can_confirm", false) \
			and (ids.size() == count or (count > 8 and ids.is_empty())) and (request.is_empty() == (count > 8))
	if not request.is_empty():
		safe = safe and request.choices.size() == count
	stream.invalidate()
	var exact := await propose("io", local("Annotate iris", "记谱鸢尾"))
	check("crowded_%03d" % count, safe and preview(exact, E) and confirm("io", exact) \
			and settle("io", exact) and journal == [["io", E, 1]],
			{"first": summary(first), "visible": frame.items.size(), "ids": ids.size(),
			"requested": not request.is_empty(), "last": summary(exact)})


func run() -> void:
	reviewer = DeferredGold.new()
	root.add_child(reviewer)
	for language in ["en", "zh-Hans"]:
		lang = language
		for kind in ["retarget", "stop", "expired", "lost", "permission", "generation",
				"generation_only", "changed_label", "another_listener"]:
			await late_callback(kind)
		await contention()
		await invalid_stop(true)
		await invalid_stop(false)
		await new_save()
		for count in [2, 7, 8, 9, 16, 32, 64, 100, 127, 128]:
			await crowded(count)
	print("CHIME_TOTAL ", JSON.stringify({"checked": checked, "failed": failed, "callbacks": reviewer.calls}))
	quit(1 if failed else 0)
