extends SceneTree
# Only this isolated driver blocks between polls, never the game script.
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Local := preload("res://addons/gamecue_reader/local_story.gd")
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
const Story := preload("res://addons/gamecue_reader/gesture_recollection.gd")
const MODEL := "studio/local-8b:q4"
const CATALOG := ["nod","wave"]
var worker := Worker.new()
var failed := false


func _init() -> void:
	call_deferred("_run")


func _check(passed: bool, what: String) -> void:
	if not passed:
		failed = true
		push_error("LOCAL failed " + what)


func _wait_ready() -> void:
	var limit := Time.get_ticks_msec() + 500
	while not worker.ready and Time.get_ticks_msec() < limit:
		OS.delay_msec(1)
	_check(worker.ready, "worker unavailable")


func _read(job: int, case_name: String) -> Worker.Reply:
	var limit := Time.get_ticks_msec() + 4000
	var reply := worker.poll()
	while not reply and Time.get_ticks_msec() < limit:
		OS.delay_msec(1)
		reply = worker.poll()
	_check(reply != null and reply.job == job and worker.poll() == null and not worker.busy,
			"reply identity " + case_name)
	_wait_ready()
	return reply


func _reject(instructions: String, prompt: String, count: int) -> void:
	var job := worker.submit(instructions, prompt, count)
	_check(job > 0, "invalid fixture")
	var reply := _read(job, "privacy")
	_check(reply != null and reply.wire.is_empty() and reply.error == "invalid", "unapproved prompt")


func _privacy(port: int) -> void:
	for bad in ["", "a\r\nX:y", "two words", "https://example.invalid", "../m", "a//b", "/model",
			"a?key=x", "m".repeat(97), 7]:
		_check(not Local.start(worker, port, bad), "model validation")
	for bad_port in [0,65536,0.5,"port",true]:
		_check(not Local.start(worker, bad_port, MODEL), "port range")
	var advisor := Advisor.new("private_world", "private_save", "private_actor", CATALOG)
	_check(advisor.update(0, "private", "lost", "arrive", "warm"), "advisor")
	var prompt := advisor.request(0).prompt
	var ins := Advisor.INSTRUCTIONS
	_check(worker.submit(ins, prompt, 2) == 0 and Local.start(worker, port, MODEL), "opt in")
	_wait_ready()
	_check(not Local.start(worker, port, MODEL), "second start")
	_check(worker.submit(ins, "m".repeat(4097), 2) == 0, "prompt length")
	_reject("private_instructions", prompt, 2)
	_reject(ins, prompt, 1)
	_reject(ins, "private_player_text", 2)
	_reject(ins, prompt.replace('"v":1', '"v":1,"v":1'), 2)
	_reject(ins, prompt.replace('"v":1', '"v":1,"save":"private_save"'), 2)
	_reject(ins, prompt.replace('"nod"', '"private text"'), 2)
	_reject(ins, prompt.replace('"count":0', '"count":0,"actor":"private_actor"'), 2)
	_reject(ins, prompt.replace('"nod"', '"wave"'), 2)
	print("LOCAL privacy")


func _case(id: String, expected: int) -> void:
	var story := Story.new("private_world", "private_save", "private_actor", CATALOG,
			["arrive/warm"], true, ["calm"])
	_check(story.update(0, id, "lost", "arrive", "warm"), id)
	if id == "weekly":
		var first := story.request(0)
		_check(story.resolve(first, 0, '{"choice":1}', true) == "nod" and story.report(first, 0, true), "seed")
	_check(story.observe(3000, "door"), id)
	var ticket := story.request(3000)
	var prompt := story.prompt(ticket, 3000)
	var before := story.memory_summary()
	var trends := story.export_trends()
	var start := Time.get_ticks_msec()
	var job := worker.submit(Advisor.INSTRUCTIONS, prompt, ticket.choices.size(), 180 if id == "timeout" else 3000)
	_check(job > 0 and worker.busy and worker.submit(Advisor.INSTRUCTIONS, prompt, 2) == 0, "single flight " + id)
	if id in ["cancel", "close"]:
		while not FileAccess.file_exists("res://seen-" + id) and Time.get_ticks_msec() - start < 1000:
			OS.delay_msec(1)
		_check(Time.get_ticks_msec() - start < 1000 and worker.poll() == null, "blocked submit " + id)
		start = Time.get_ticks_msec()
		story.interrupt()
		if id == "cancel":
			worker.cancel()
			_wait_ready()
		else:
			worker.close()
		_check(Time.get_ticks_msec() - start < 500 and not worker.busy and worker.poll() == null and
				not story.pending(ticket, 3000) and story.memory_summary() == before, "abandon " + id)
	else:
		var reply := _read(job, id)
		if reply == null:
			return
		if id == "timeout":
			_check(Time.get_ticks_msec() - start < 1000 and reply.error == "timeout", id)
		if expected < 0:
			_check(reply.error == ("timeout" if id == "timeout" else "invalid") and reply.wire.is_empty(), "accepted " + id)
		else:
			_check(reply.error.is_empty() and reply.wire == '{"choice":%d}' % expected, "rejected " + id)
		if id == "scene_changed":
			story.update(3000, "elsewhere", "lost", "arrive", "warm")
		var now := 6500 if id == "expired" else 3000
		if id == "expired":
			_check(not story.pending(ticket, now), id)
			before = story.memory_summary()
			trends = story.export_trends()
		var permitted := id not in ["denied","denied_zero"]
		var gesture := story.resolve(ticket, now, reply.wire, permitted)
		var allowed := expected > 0 and permitted and id not in ["scene_changed","expired"]
		_check(gesture == (CATALOG[expected - 1] if allowed else "") and
				story.resolve(ticket, now, reply.wire, true) == "", "host decision " + id)
		var played := id != "not_played"
		_check(story.report(ticket, now, played) == allowed and not story.report(ticket, now, true), "ack " + id)
		_check((story.memory_summary() != before) == (allowed and played or permitted and expected == 0), "memory " + id)
		_check((story.export_trends() != trends) == (allowed and played), "trends " + id)
	print("LOCAL " + id)


func _run() -> void:
	_privacy(FileAccess.get_file_as_string("res://port.txt").to_int())
	for line in FileAccess.get_file_as_string("res://cases.txt").split("\n", false):
		if failed:
			break
		var pair := line.split(" ")
		_case(pair[0], pair[1].to_int())
	worker.close()
	if not failed:
		print("GAMECUE_LOCAL_OK")
	quit(1 if failed else 0)
