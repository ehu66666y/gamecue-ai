extends SceneTree
## Exercise the room's real ledger and character without a model, network or save files.
const World := preload("res://demo/cabin_world.gd")
const Session := preload("res://demo/refined_session.gd")
const DT := 1.0 / 60.0

var room := World.new()
const Responsive := preload("res://demo/responsive_session.gd")
const Scoped := preload("res://demo/scoped_session.gd")
var session: Session = Scoped.new() if "--scoped" in OS.get_cmdline_user_args() else Responsive.new() if "--responsive" in OS.get_cmdline_user_args() else Session.new()
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label, " | ", room.current, " inventory=", room.inventory,
			" x=", room.body.position.x, " lit=", room.lit)


func _reset(english := false, loft := false) -> void:
	room.en = english
	check(room.restore({"version":1, "variant":loft, "inventory":[], "lit":false,
		"wet":false, "locked":false, "crate":false}), "load room")
	session.setup(room)


func _step(frames: int) -> void:
	for i in frames:
		room.step(DT)


func _still(frames: int, label: String) -> void:
	var start := room.body.position
	var stayed := true
	for i in frames:
		room.step(DT)
		if room.moving or room.body.position != start or room.lit or not room.inventory.is_empty():
			stayed = false
	check(stayed, label)


func _preview(target: String, label: String) -> void:
	check(room.current.get("state") == "preview" and room.current.get("target") == target
		and session.can_confirm(), label + " previews only " + target)
	check(session.trace.get("requires_confirmation") == true and session.trace.get("target") == target,
		label + " agrees with the visible confirmation")
	_still(15, label + " waits for the player")


# Mirror the host's confirmation button. The planner never calls confirm().
func _press_confirm() -> void:
	if session.can_confirm():
		session.clear()
		room.confirm()


func _choose(english := false) -> void:
	await session.ask("Bring me an umbrella" if english else "递给我一把伞")
	check(room.current.get("state") == "clarify" and not session.can_confirm(), "two live choices")


func _old_click(token: String, label: String) -> void:
	var receipt := room.book.confirm(room.DEMO, token, room.tick, room.guard)
	check(token != "" and receipt.get("state") not in ["running", "preview", "succeeded"], label)


func _corrections() -> void:
	_reset()
	await _choose()
	await session.ask("给我红色那把，改拿蓝的吧。")
	_preview("cabin.blue", "corrected colour")
	var old: String = room.current.get("token", "")
	await session.ask("小梅，改成红伞，麻烦了。")
	_preview("cabin.red", "changed an existing preview")
	_old_click(old, "a delayed click cannot revive the blue proposal")
	_press_confirm()
	_press_confirm()
	_step(230)
	check(room.inventory == ["cabin.red"] and room.current.get("state") == "succeeded",
		"two clicks transfer the revised item once")
	_reset(true)
	await session.ask("Walk to the door, actually light the stove instead.")
	_preview("wood", "changed task")
	_press_confirm()
	_step(170)
	check(room.lit and room.body.position.x == room.objects.wood.position.x and room.inventory.is_empty(),
		"only the final task runs")


func _interruptions() -> void:
	for row in [[false, "停下！刚才那句“拿蓝伞”不作数。"], [true, "Stop! Leave both umbrellas where they are."]]:
		_reset(row[0])
		await session.ask("Walk over to the door" if row[0] else "麻烦你走到门口")
		_preview("exit", "walk before interruption")
		var old: String = room.current.get("token", "")
		_press_confirm()
		_step(12)
		check(room.moving and room.body.position.x > room.HOME, "already moving when stop arrives")
		var at_stop := room.body.position
		await session.ask(row[1])
		check(not session.can_confirm() and not room.moving and room.body.position == at_stop,
			"stop applies immediately")
		_old_click(old, "old walk cannot restart")
		_still(170, "no delayed movement after stop")
	_reset(true)
	await _choose(true)
	await session.ask("The blue one, please")
	_preview("cabin.blue", "pending handoff")
	var pending: String = room.current.get("token", "")
	await session.ask("Make that red, scratch that, cancel it all.")
	check(not session.can_confirm(), "last withdrawal takes priority")
	_old_click(pending, "withdrawn proposal stays closed")
	_press_confirm()
	_still(210, "no transfer after withdrawing a correction")


func _conversation() -> void:
	for row in [[false, "招牌上写着「拿红伞」，这是谁写的？"],
			[true, "Do you remember when I asked you to walk to the door?"],
			[false, "你还记得上次我说要点火的事吗？"],
			[true, "If I picked the blue umbrella, would it fit in my bag?"]]:
		_reset(row[0])
		await _choose(row[0])
		await session.ask(row[1])
		check(not session.can_confirm() and room.current.get("state") not in ["preview", "running"],
			"no action for " + row[1])
		_press_confirm()
		_still(40, "quoted, conditional and past actions stay hypothetical")
	_reset()
	await _choose()
	await session.ask("对了，明早咱们吃啥呀？")
	check(session.answer.strip_edges() != "" and not session.can_confirm(), "answers an aside while choosing")
	await session.ask("那就离你近的那把吧")
	_preview("cabin.blue", "resumes the live choice")
	session.composing = true
	_press_confirm()
	_still(30, "typing a correction disables confirmation")
	session.composing = false
	await session.ask("改拿离我最近的那把")
	_preview("cabin.red", "changed point of view")


func _live_authority() -> void:
	for change in ["position", "replacement", "hidden", "permission", "locked", "expiry"]:
		_reset()
		await _choose()
		await session.ask("就拿红色那一把")
		_preview("cabin.red", "before " + change)
		var red: Node2D = room.objects["cabin.red"]
		match change:
			"position":
				red.position.x += 7.0
			"replacement":
				room.umbrella("red")
				check(room.objects["cabin.red"].generation != red.generation, "new instance, same ID")
			"hidden":
				room.occluded = true
			"permission":
				red.verbs.clear()
			"locked":
				room.locked = true
			"expiry":
				_step(901)
		_press_confirm()
		check(room.current.get("state") != "running", "stale click blocked on " + change)
		_still(230, "no delayed handoff after " + change)
	_reset()
	await _choose()
	await session.ask("请把蓝的给我")
	_preview("cabin.blue", "before revoking permission in motion")
	_press_confirm()
	_step(52)
	check(room.returning and room.inventory.is_empty(), "handoff still pending on return")
	room.objects["cabin.blue"].enabled = false
	_still(100, "lost access before handoff stops the return and transfer")


func _scene_changes() -> void:
	var old := ""
	for i in 4:
		var loft := i % 2 == 1
		_reset(false, loft)
		check(not session.can_confirm(), "no inherited confirmation after scene change")
		await _choose()
		await session.ask("给我离你近的那把")
		_preview("loft.red" if loft else "cabin.blue", "same request, current room")
		if i > 0:
			_old_click(old, "previous scene token cannot confirm the current choice")
			check(session.can_confirm(), "a stale click leaves the new choice intact")
		old = room.current.get("token", "")
	_press_confirm()
	_step(180)
	check(room.inventory == ["loft.red"], "only the last room can deliver")


func _boundaries() -> void:
	for line in ["Wet wood won't light in this stove.", "这堆柴是湿的，点不着火。", "You can't walk to the door.", "谁去过门口？", "听说她昨天去门口了", "Do you remember the last time we lit the stove?"]:
		_reset()
		await _choose()
		await session.ask(line)
		check(not session.can_confirm() and not room.moving, "description is not an action "+line)
	_reset(true)
	await _choose(true)
	await session.ask("When will the rain stop?")
	check(room.current.get("state")=="clarify" and session.talk.events().back().fact=="forecast","weather is not a stop instruction")
	await session.ask("Red")
	_preview("cabin.red","explicit first selection")
	await session.ask("Not the red one")
	check(not session.can_confirm(), "a negative reply invalidates the preview")
	_press_confirm()
	_still(100,"negated preview cannot run")
	_reset(true)
	await _choose(true)
	await session.ask("Blue and red")
	check(not session.can_confirm(),"conflicting target names")
	await session.ask("The red one instead of the blue one")
	_preview("cabin.red","two alternatives with one exclusion")
	await session.ask("Stop, blue please")
	check(not session.can_confirm(),"hard stop beats an unmarked change")


func _responsive(host: Responsive) -> void:
	for line in ["不要改成蓝的","我不想换成红的","我够得着哪把？","我够得着吗？","他说过，我要蓝的","She said, I'll take the red one","I once owned a blue umbrella","My cousin lent me a red umbrella","Can I reach the easiest one?","Don't switch to blue","假如我说拿红伞呢？"]:
		_reset()
		await _choose()
		await host.ask(line)
		check(not host.can_confirm() and host.review == "", "preserve scope "+line)
		_still(2, "no hidden interaction")
	for line in ["我以前借过了，不用了", "I had one, I don't need it.", "不用了，别再跑一趟", "Never mind the easiest one."]:
		_reset()
		await _choose()
		await host.ask("red")
		_preview("cabin.red", "original proposal")
		await host.ask(line)
		check(not host.can_confirm() and room.current.get("state") == "cancelled", "revoke old preview "+line)
		_press_confirm()
		_still(20, "retracted proposal")
	_reset()
	await _choose()
	await host.ask("不要红的，改成蓝的")
	_preview("cabin.blue", "replace a rejected target")
	host.invalidate_reviews()
	check(host.can_confirm(), "model invalidation leaves an explicit choice alone")
	_reset()
	await _choose()
	var scope := host._context(true)
	var planner := host.planner
	var text := "Easiest to reach"
	var options := {"budget_us":200000, "experts":true, "cache":true}
	var t := planner.decide(text, scope, options)
	check(t.decision == "review" and not t.requires_confirmation, "indirect always needs evidence")
	var accepted := [{"expert":"encoder","target":t.target,"score":0.9,"us":0}]
	var calibration := {"encoder":0.7}
	var changed := scope.duplicate(true)
	changed.targets.front().generation += 1
	check(planner.finish(t.ticket, changed, accepted, calibration).reason == "stale", "live generation vetoes old evidence")
	var old: int = t.ticket
	t = planner.decide(text, scope, options)
	check(t.ticket != old and planner.finish(old, scope, accepted, calibration).is_empty(), "fresh request identity")
	check(planner.finish(t.ticket, scope, accepted, calibration).reason == "consensus", "current evidence")
	check(planner.finish(t.ticket, scope, accepted, calibration).is_empty(), "one shot")
	options.experts = false
	check(planner.decide(text, scope, options).decision == "clarify", "disabled even after reuse")
	options.experts = true
	options.budget_us = 0
	check(planner.decide(text, scope, options).decision == "clarify", "no budget even after reuse")
	await host.ask(text)
	check(not host.can_confirm() and host.source == "clarify", "model absent")
	host._warming_anchors = true
	host.warming = true
	host.invalidate_reviews()
	check(not host.warming and not host._warming_anchors, "invalidating during warmup releases the wait")
	# Simulate delivery of a trusted vote after the gate, with no native service.
	var cache := host.evidence
	cache.bind_model("fixture")
	var key := cache._fingerprint(text, t.target, "p", ["a","b"], "intent", false)
	check(key != "" and key != cache._fingerprint(text, t.target, "v2", ["a","b"], "intent", false), "prompt-scoped cache")
	cache._delivered = {"key":key,"ticket":t.ticket,"votes":accepted,"calibration":calibration}
	cache.accept({"reason":"stale","ticket":t.ticket})
	check(cache._entries.is_empty(), "stale votes rejected")
	cache._delivered = {"key":key,"ticket":t.ticket,"votes":accepted,"calibration":calibration}
	cache.accept({"reason":"consensus","decision":"propose","requires_confirmation":true,"ticket":t.ticket,"target":t.target})
	check(cache.begin(812,text,t.target,"p",["a","b"],"intent",100000,false) and cache.immediate(), "instant evidence delivery")
	var record := cache.poll()
	check(record.ticket==812 and record.votes[0].us==0 and not cache.immediate(), "no copied latency or ticket")
	check(cache.begin(813,text,t.target,"p",["a","b"],"intent",100000,false), "second evidence delivery")
	cache.cancel()
	check(cache.poll().is_empty(), "cancel pending hit")
	room.objects[t.target].generation += 1
	check(key != cache._fingerprint(text,t.target,"p",["a","b"],"intent",false), "object replacement prevents replay")
	room.objects[t.target].generation -= 1
	cache._entries[key].expires = 0
	check(not cache.begin(814,text,t.target,"p",["a","b"],"intent",100000,false) and cache._entries.is_empty(), "expired entry evicted without native provider")
	cache.bind_model("other")
	check(key != cache._fingerprint(text,t.target,"p",["a","b"],"intent",false), "provider replacement")
	host.setup(room)
	check(cache._entries.is_empty(), "room reset drops cache")


func _run() -> void:
	root.add_child(room)
	await physics_frame
	await _boundaries()
	await _corrections()
	await _interruptions()
	await _conversation()
	await _live_authority()
	await _scene_changes()
	if session is Responsive:
		await _responsive(session)
	session.close()
	room.queue_free()
	await process_frame
	print("GAMECUE_REFINED_SESSION checks=", checks, " failures=", failures)
	quit(2 if failures else 0)
