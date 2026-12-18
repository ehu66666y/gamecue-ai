extends SceneTree
## Deterministic queue tests followed by the actual Node2D host running one local CPU worker.

const Cast := preload("res://addons/gamecue_reader/story_cast.gd")
const Host := preload("res://samples/cast_host.gd")
const EMPHASIS := [0.87, 0.4, 0.14, 0.68, 0.82]
const CALM := [0.38, 0.43, 0.35, 0.12, 0.55]
const HEADER := "GCM1|lantern_lane|counter|ling"
var checks := 0
var failed := false
var metrics := {}


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failed = true
		push_error(message)


func _wait(cast: Cast) -> void:
	var limit := Time.get_ticks_msec() + 18000
	while not cast.ready and cast.error.is_empty() and Time.get_ticks_msec() < limit:
		await process_frame
	_check(cast.ready, "startup: " + cast.error)


static func _provider(instructions: String, prompt: String, count: int, timeout: int, stop: Callable) -> String:
	if Thread.is_main_thread() or instructions != Cast.Advisor.INSTRUCTIONS or count != 1 or \
			timeout <= 0 or "private_" in prompt or "lantern_lane" in prompt:
		return "invalid"
	if '"beat":"slow"' in prompt:
		while not stop.call():
			OS.delay_msec(1)
	if '"beat":"malformed"' in prompt:
		return '{"choice":1,"choice":1}'
	if '"beat":"observed"' in prompt and '"id":"bell_rang"' not in prompt:
		return "missing"
	return '{"choice":0}' if '"beat":"welcome"' in prompt else '{"choice":1}'


func _say(cast: Cast, actor: Cast.Actor, t: int, beat := "explain") -> RefCounted:
	return cast.speak(actor, t, actor.speaker, "shop", "lost_property", beat, "emphatic", EMPHASIS)


func _poll(cast: Cast, actor: Cast.Actor, t: int) -> void:
	var limit := Time.get_ticks_msec() + 4000
	while actor.status == "waiting" and Time.get_ticks_msec() < limit:
		cast.tick(actor, t, true)
		await process_frame
	_check(actor.status != "waiting" and actor.weight == 0, "poll or early motion")


func _fixtures() -> void:
	var cast := Cast.new()
	_check(cast.start_provider(_provider) and not cast.start_provider(_provider), "single startup")
	await _wait(cast)
	var actors: Array[Cast.Actor] = []
	for i in Cast.CAPACITY + 1:
		actors.append(cast.add_actor("lantern_lane", "private_%d" % i, "ling", ["expressive"]))
	var a := actors[0]
	var b := actors[1]
	_check(cast.add_actor("lantern_lane", "private_0", "ling") == null and
		cast.add_actor("bad world", "slot", "actor") == null, "duplicate or malformed scope")
	_check(cast.speak(a, 0, "guest", "s", "p", "id", "t", EMPHASIS) == null and
		cast.speak(a, 0, "ling", "s", "p", "id", "t", [0, 1, 0, NAN, 0]) == null and
		cast.speak(a, 0, "ling", "s", "p", "id", "t", EMPHASIS, false) == null, "validation")
	var old := _say(cast, a, 0, "slow")
	for i in range(1, Cast.CAPACITY):
		_check(_say(cast, actors[i], 0, "welcome") != null and cast.position(actors[i]) == i + 1, "FIFO")
	_check(_say(cast, actors.back(), 0) == null and actors.back().error == "queue_full" and
		cast.count == Cast.CAPACITY, "overflow")
	_check(cast.tick(actors[3], 2350, true) == 0 and actors[3].status == "late", "game deadline")
	_check(cast.import_memory(actors[2], "GCM1|lantern_lane|private_2|ling", 0) and
		cast.count == Cast.CAPACITY - 2, "queued save change")
	var next := _say(cast, a, 600)
	var other := b.handle
	_check(next != null and cast.position(a) == cast.count and cast.position(b) == 1 and
		not cast.end_line(a, old) and not cast.end_line(b, next), "fair replacement")
	for i in range(2, actors.size()):
		cast.interrupt(actors[i])
	for i in 40:
		cast.tick(a, 600, true)
	_check(cast.count == 2 and a.status == "waiting", "tail stole the head")
	await _poll(cast, b, 0)
	await _poll(cast, a, 600)
	cast.tick(b, 910, true)
	cast.tick(a, 1510, true)
	_check(b.status == "still" and cast.tick(a, 1640, true) > 0.024 and
		not cast.confirm_visible(a, old, 1640, true) and not cast.confirm_visible(a, other, 1640, true) and
		not cast.confirm_visible(a, next, 1641, true) and cast.confirm_visible(a, next, 1640, true) and
		not cast.confirm_visible(a, next, 1640, true), "receipt identity")
	var saved := cast.export_memory(a, 1650)
	_check("private_0|ling\nplayed|" in saved and "private_1|ling\nnone|" in cast.export_memory(b, 1650),
		"separate actor histories")
	_check(not cast.import_memory(b, saved, 0) and _say(cast, b, 5000) == null and b.status == "invalid",
		"foreign save accepted")
	_check(cast.clear_memory(b, 0) and cast.import_memory(a, saved, 0) and
		_say(cast, a, 1000) == null and a.status == "guarded", "repeat after load")
	for t in [100000, 25000, 0]:
		var handle := _say(cast, a, t)
		await _poll(cast, a, t)
		cast.tick(a, t + 910, true)
		_check(cast.tick(a, t + 1040, true) > 0.024 and
			cast.confirm_visible(a, handle, t + 1040, true), "clock rebase")
		if t == 100000:
			_check(cast.import_memory(a, cast.export_memory(a, t + 1040), 0), "earlier clock")
		if t == 25000:
			_check(cast.clear_memory(a, 0), "reset clock")
	cast.interrupt(a)
	var stale := _say(cast, b, 0)
	await _poll(cast, b, 0)
	_check(cast.tick(b, 910, false) == 0 and cast.tick(b, 1100, true) == 0 and
		not cast.confirm_visible(b, stale, 1100, true), "veto at accent")
	var features := EMPHASIS.duplicate()
	var observed := cast.speak(b, 1200, "ling", "shop", "door", "observed", "warm", features,
		true, 4100, 910, 2350, "bell_rang")
	features.clear()
	await _poll(cast, b, 1200)
	cast.tick(b, 2110, true)
	_check(cast.tick(b, 2240, true) > 0.024 and not cast.confirm_visible(b, observed, 2240, false)
		and b.weight == 0 and "\nplayed|" not in cast.export_memory(b, 2240), "veto before receipt")
	_say(cast, b, 2600, "malformed")
	await _poll(cast, b, 2600)
	_check(b.status == "invalid" and b.weight == 0, "malformed wire")
	_check(cast.clear_memory(b, 0), "expiry setup")
	cast.speak(b, 0, "ling", "shop", "door", "slow", "quiet", CALM, true, 100, 1, 35)
	_say(cast, actors[2], 0)
	await create_timer(0.07).timeout
	await _poll(cast, actors[2], 0)
	_check(b.status == "late" and actors[2].status == "queued", "abandoned head")
	var foreign := Cast.new()
	_check(foreign.tick(a, 2000, true) == 0 and not foreign.remove_actor(a) and
		foreign.export_memory(a, 2000).is_empty(), "cross-model actor access")
	foreign.close()
	_check(cast.remove_actor(actors[2]) and actors[2].handle == null and
		_say(cast, actors[2], 0) == null, "removed actor")
	_check(_say(cast, b, 1000, "slow") != null, "shutdown setup")
	cast.close()
	cast.close()
	_check(cast.closed and not cast.ready and cast.count == 0 and cast.error == "closed" and
		cast.add_actor("w", "s", "a") == null and not cast.start_provider(_provider) and
		_say(cast, b, 2000) == null and b.handle == null and b.weight == 0, "terminal close")


func _index(at: Vector2) -> Polygon2D:
	var pivot := Polygon2D.new()
	pivot.polygon = PackedVector2Array([Vector2.ZERO, Vector2(3, 0), Vector2(3, -12), Vector2(0, -12)])
	pivot.position = at
	pivot.rotation = 0.17
	return pivot


func _explain(host: Host, name: String) -> RefCounted:
	return host.speak(name, "shop", "lost_property", "explain", "emphatic", EMPHASIS)


func _until(actor: Cast.Actor, states: Array, ms := 3600) -> void:
	var limit := Time.get_ticks_msec() + ms
	while actor.status not in states and Time.get_ticks_msec() < limit:
		await process_frame
	_check(actor.status in states, "unexpected host status " + actor.status + " " + actor.error)


func _local(folder: String) -> void:
	var host := Host.new()
	host.worker_directory = folder
	var size := root.get_visible_rect().size
	host.ling_index = _index(size * Vector2(0.3, 0.6))
	host.mei_index = _index(size * Vector2(0.7, 0.6))
	host.add_child(host.ling_index)
	host.add_child(host.mei_index)
	root.add_child(host)
	var cast := host.cast
	await _wait(cast)
	if not cast.ready:
		host.free()
		return
	var a := host.actor("ling")
	var b := host.actor("mei")
	var neutral := host.ling_index.rotation
	var before := Time.get_ticks_usec()
	var first := _explain(host, "ling")
	var second := host.speak("mei", "shop", "first_visit", "welcome", "calm", CALM)
	metrics.submit_pair_us = Time.get_ticks_usec() - before
	_check(first != null and second != null and cast.count == 2 and cast.position(a) == 1 and
		cast.position(b) == 2, "two speakers queued")
	host.end_line("mei", first)
	host.end_line("ling", second)
	var frames := 0
	var limit := Time.get_ticks_msec() + 3500
	while b.status == "waiting" and Time.get_ticks_msec() < limit:
		frames += 1
		await process_frame
	await _until(a, ["raised"])
	await _until(b, ["still"])
	metrics.waiting_frames = frames
	metrics.explain_ms = a.reply_ms
	metrics.welcome_ms = b.reply_ms
	_check(frames > 0 and a.reply_ms >= 0 and b.reply_ms >= 0 and a.weight > 0.024 and
		host.ling_index.rotation != neutral and host.mei_index.rotation == neutral, "real pose and reply")
	var memory := host.export_memory("ling")
	_check(host.ling_index.rotation == neutral and HEADER + "\nplayed|" in memory and
		"\nnone|" in host.export_memory("mei"), "draw ownership or restore")
	_check(host.import_memory("ling", memory) and _explain(host, "ling") == null and
		a.status == "guarded", "real reload guard")
	_check(host.clear_memory("ling") and host.clear_memory("mei"), "fresh second pair")
	var cancelled := _explain(host, "ling")
	var survivor := _explain(host, "mei")
	await process_frame
	host.unbind_actor("ling")
	_check(cancelled != null and survivor != null and a.status == "removed" and
		not cast.end_line(b, cancelled) and not cast.closed, "peer departure")
	await _until(b, ["raised"])
	metrics.survivor_ms = b.reply_ms
	host.mei_index.rotation = 0.73
	var changed := host.mei_index.rotation
	host.interrupt("mei")
	_check(host.mei_index.rotation == changed, "external writer overwritten")
	_check(host.clear_memory("mei"), "offscreen setup")
	host.mei_index.position = size * 2
	_explain(host, "mei")
	await _until(b, ["unseen"])
	_check("\nplayed|" not in host.export_memory("mei") and host.mei_index.rotation == changed,
		"offscreen receipt")
	host.mei_index.position = size / 2
	_check(_explain(host, "mei") != null, "pause setup")
	paused = true
	await process_frame
	await process_frame
	paused = false
	_check(b.handle == null and b.weight == 0 and cast.count == 0, "scene pause")
	host.set_allowed("mei", false)
	_check(_explain(host, "mei") == null and host.mei_index.rotation == changed, "host permission")
	var start := Time.get_ticks_usec()
	host.free()
	metrics.close_us = Time.get_ticks_usec() - start
	_check(cast.closed and not cast.ready and b.handle == null, "scene release")


func _run() -> void:
	await _fixtures()
	var args := OS.get_cmdline_user_args()
	if args.size() == 1 and not failed:
		await _local(args[0])
	if not failed:
		print("CAST_OK " + JSON.stringify({"checks": checks, "metrics": metrics}))
	quit(1 if failed else 0)
