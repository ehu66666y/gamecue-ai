extends SceneTree

const Worker := preload("res://story_worker.gd")
const Advisor := preload("res://story_advisor.gd")
var _checks := 0
var _peak := 0
var _failed := false


func _check(ok: bool, message: String) -> void:
	if not ok:
		_failed = true
		push_error(message)
	_checks += 1


func _wait(worker, ms := 18000) -> void:
	var end := Time.get_ticks_msec() + ms
	while not worker.ready and worker.error == "" and Time.get_ticks_msec() < end:
		OS.delay_msec(1)
	_check(worker.ready, "Worker not ready: " + worker.error)


func _reply(worker, job: int):
	var end := Time.get_ticks_msec() + 6500
	while Time.get_ticks_msec() < end:
		var start := Time.get_ticks_usec()
		var result = worker.poll()
		_peak = maxi(_peak, Time.get_ticks_usec() - start)
		if result != null:
			_check(result.job == job and not worker.busy and worker.poll() == null, "job mismatch or replay")
			return result
		OS.delay_msec(1)
	_check(false, "reply timeout")
	return null


func _bad_start(directory: String, seal: String, reason: String) -> void:
	var worker := Worker.new()
	_check(worker.start(directory, seal), "missing start")
	var end := Time.get_ticks_msec() + 3000
	while worker.error == "" and Time.get_ticks_msec() < end:
		OS.delay_msec(1)
	_check(worker.error == reason and not worker.ready, "startup error " + worker.error)
	worker.close()


static func _provide(_instructions: String, prompt: String, _count: int, _ms: int, stopped: Callable) -> String:
	if Thread.is_main_thread():
		return "wrong-thread"
	if prompt == "delay":
		while not stopped.call():
			OS.delay_msec(1)
		return '{"choice":1}'
	return "" if prompt == "empty" else prompt


func _providers() -> void:
	var worker := Worker.new()
	_check(worker.start_provider(_provide), "start provider")
	_wait(worker)
	_check(worker.submit("role", "bad\nline", 1) == 0 and worker.submit("role", "s".repeat(4097), 1) == 0
		and worker.submit("role", "x", 9) == 0 and worker.submit("role", "", 1) == 0, "bounds")
	for bad in ["empty", "{}", '{"choice":3}', '{"choice":true}', '{"choice":0,"choice":1}',
			'{"choice":1}x', "X".repeat(65)]:
		var result = _reply(worker, worker.submit("role", bad, 2))
		_check(result.error == "invalid" and result.wire == "", "accepted invalid choice")
	var job := worker.submit("role", "delay", 1, 20)
	_check(_reply(worker, job).error == "timeout", "deadline ignored")
	_wait(worker, 1000)
	job = worker.submit("role", "delay", 1)
	OS.delay_msec(10)
	worker.cancel()
	_wait(worker, 1000)
	_check(not worker.busy and worker.poll() == null, "stale callback")
	var next := worker.submit("role", '{"choice":2}', 2)
	_check(next > job and _reply(worker, next).wire == '{"choice":2}', "provider recovery")
	job = worker.submit("role", '{"choice":1}', 1, 15)
	OS.delay_msec(30)
	_check(_reply(worker, job).error == "timeout", "late polling accepted")
	worker.close()


func _cases(worker) -> void:
	for line in FileAccess.get_file_as_string("res://cases.tsv").split("\n", false):
		var f := line.strip_edges().split("\t")
		var gestures := ["index_raise", "small_nod"] if f[0] == "multi" else ["index_raise"]
		var advisor := Advisor.new("world", "private_save", "private_actor", gestures, false, [f[5]])
		if f[6] == "1":
			_check(advisor.update(0, "shop", "first_visit", "welcome", "warm"), "previous frame")
			var old := advisor.request(0)
			# Seed one confirmed past movement. The current decision always comes from the actual worker.
			_check(advisor.resolve(old, 1, '{"choice":1}', true) == "index_raise"
				and advisor.report(old, 2, true), "previous receipt")
		_check(advisor.update(25002, f[1], f[2], f[3], f[4]), "current frame")
		var ticket := advisor.request(25002, 6000)
		_check(ticket != null and not "private_" in ticket.prompt, "ticket")
		var start := Time.get_ticks_usec()
		var job: int = worker.submit(Advisor.INSTRUCTIONS, ticket.prompt, ticket.choices.size())
		var submit := Time.get_ticks_usec() - start
		_check(job > 0 and worker.busy and worker.submit("role", "busy", 1) == 0, "queue")
		var result = _reply(worker, job)
		_check(result.error == "" and result.wire.length() == 12, "bad reply: " + result.error)
		var choice := int(result.wire[10])
		var allowed := advisor.resolve(ticket, 25002 + result.elapsed_ms, result.wire, true)
		_check(allowed == ("" if choice == 0 else gestures[choice - 1]), "resolution")
		var sha := (Advisor.INSTRUCTIONS + "\n" + ticket.prompt).sha256_text()
		print("STAGE\tcase\t%s\t%d\t%d\t%d\t%s" % [f[0], choice, result.elapsed_ms, submit, sha])


func _metric(name: String, start: int) -> void:
	print("STAGE\tmetric\t%s\t%d" % [name, Time.get_ticks_usec() - start])


func _initialize() -> void:
	var directory := OS.get_cmdline_user_args()[0]
	_bad_start(directory.path_join("missing"), "", "missing")
	_bad_start(directory, "0".repeat(64), "checksum")
	_providers()
	var worker := Worker.new()
	_check(worker.start(directory), "warmup")
	OS.delay_msec(50)
	var start := Time.get_ticks_usec()
	worker.close()
	_metric("close_loading_us", start)
	_check(not worker.ready and not worker.busy and not worker.start(directory), "closed")
	worker = Worker.new()
	start = Time.get_ticks_usec()
	_check(worker.start(directory), "start")
	_metric("start_us", start)
	_wait(worker)
	_metric("load_us", start)
	_cases(worker)
	var job := worker.submit("role", "a".repeat(3000), 1)
	OS.delay_msec(15)
	start = Time.get_ticks_usec()
	worker.cancel()
	_metric("cancel_us", start)
	_wait(worker, 1000)
	_metric("cancel_ready_us", start)
	_check(job > 0 and worker.poll() == null, "canceled result")
	job = worker.submit("role", "a".repeat(3000), 1, 10)
	_check(_reply(worker, job).error == "timeout", "native deadline")
	_wait(worker, 1000)
	job = worker.submit("role", "test", 1)
	_check(_reply(worker, job).error == "", "post-cancel recovery")
	_check(worker.submit("role", "a".repeat(3000), 1) > 0, "last submit")
	OS.delay_msec(15)
	start = Time.get_ticks_usec()
	worker.close()
	_metric("close_running_us", start)
	_check(not worker.ready and not worker.busy and worker.poll() == null, "closing")
	print("STAGE\tmetric\tpeak_poll_us\t", _peak)
	print("STAGE\tdone\t", _checks)
	quit(1 if _failed else 0)
