extends SceneTree

const Courier := preload("courier.gd")
const Motion := Courier.Motion
const WALK := "Walk to the gate."
const CHINESE := "前往大门。"
var _model := Motion.Reader.Head.new()
var _checks := 0
var _failed := false


class Probe:
	extends Courier
	var on_read: Callable
	var on_move: Callable
	var after_write: Callable
	var on_halt: Callable
	var on_verify: Callable
	var on_guard: Callable
	var guard_count := 0
	var deny := false
	var jam := false
	var failed_brake := false
	var bad_readback := false
	var previous: Callable

	func observe() -> Dictionary:
		if on_read.is_valid():
			on_read.call()
		return super.observe()

	func allowed(goal: Dictionary) -> bool:
		guard_count += 1
		if guard_count == 2 and on_guard.is_valid():
			on_guard.call()
		return not deny and super.allowed(goal)

	func move(goal: Dictionary, can_write: Callable) -> Motion.Progress:
		if previous.is_valid() and previous.call():
			push_error("stale write gate")
		previous = can_write
		if on_move.is_valid():
			on_move.call()
		if jam:
			return Motion.Progress.FAILED
		var result := super.move(goal, can_write)
		if can_write.call():
			push_error("second grant")
		if after_write.is_valid():
			after_write.call()
		return result

	func halt() -> bool:
		if on_halt.is_valid():
			on_halt.call()
		return super.halt() and not failed_brake

	func verify(goal: Dictionary) -> bool:
		if on_verify.is_valid():
			on_verify.call()
		return super.verify(goal) and not bad_readback


func _need(ok: bool, label: String) -> void:
	_checks += 1
	if not ok:
		push_error(label)
		_failed = true


func _world() -> Motion.Ledger:
	var world := Motion.Ledger.new()
	world.reset(1)
	return world


func _start(port: Motion, tick := 1) -> Motion.Request:
	var r := port.begin(WALK, tick, tick + 60)
	_need(r != null and r.phase == "preview" and r.view.target == "gate" and r.view.verb == "walk",
			"walk preview")
	_need(port.confirm(r, tick) and r.phase == "reserved", "reserve")
	return r


func _boundaries() -> void:
	var world := _world()
	var host := Probe.new()
	var port := host.connect_actor(_model, world)
	var old := port.begin(WALK, 1, 20, true)
	var r := port.begin(CHINESE, 2, 20, true)
	_need(old.phase == "cancelled" and r.phase == "review", "new input")
	_need(not port.review(old, "walk", "gate", 2) and not port.confirm(r, 2), "old response and early press")
	_need(port.review(r, "walk", "gate", 2) and not port.review(r, "walk", "gate", 2), "one agreement")
	_need(not port.step(r, 3) and not port.confirm(old, 3) and port.confirm(r, 3), "exact preview")
	_need(not port.step(r, 3) and not port.confirm(r, 3) and host.writes == 0, "confirm cannot move")
	_need(port.step(r, 4) and not port.step(r, 4) and not port.finish(r, 4) and host.cell == 1, "duplicate tick")
	_need(port.step(r, 5) and port.step(r, 6) and r.phase == "arrived" and host.auto_direction == 0, "arrival")
	_need(not port.step(r, 7) and port.finish(r, 7) and not port.finish(r, 8), "one finish")
	_need(r.phase == "verified" and r.started_at == 4 and r.steps == 3 and host.verifications == 1, "verified")
	host.cell = 0
	var next := _start(port, 8)
	_need(not port.finish(r, 9) and not port.step(r, 9) and port.step(next, 9), "late completion leaves new move alive")
	port.take_over()
	host.cell = -4
	_need(port.is_manual() and port.begin(WALK, 10, 30) == null and not port.step(next, 11) and host.cell == -4, "manual wins")
	_need(port.return_control() and not port.step(next, 12) and not host.previous.call(), "release never resumes")
	var disagree := port.begin(WALK, 13, 30, true)
	_need(not port.review(disagree, "walk", "other", 14) and not port.review(disagree, "walk", "gate", 15),
			"no retarget or retry")
	var slow := port.begin(WALK, 16, 17, true)
	_need(not port.review(slow, "walk", "gate", 17) and slow.reason == "expired", "late review")
	var expiring := _start(port, 20)
	_need(port.step(expiring, 21) and not port.step(expiring, 50) and expiring.reason == "expired", "reader TTL")
	_need(port.begin(WALK, 49, 70) == null, "expiry advances shared clock")
	var rollback := _start(port, 51)
	_need(port.step(rollback, 52) and not port.step(rollback, 51) and not port.step(rollback, 53), "clock rollback")
	for input: String in ["", "Stop!", "x".repeat(257), "No question today."]:
		host.cell = 0
		var pending := _start(port, 55)
		_need(port.step(pending, 56), "moving before edit")
		var edit := port.begin(input, 56, 80)
		_need(edit.phase == "cancelled" and pending.phase == "interrupted" and host.auto_direction == 0,
				"all new input interrupts")
		world.reset(world._epoch + 1)
	var copied := port.begin(WALK, 1, 30)
	copied.view = copied.view.duplicate()
	_need(not port.confirm(copied, 2), "copied view")
	var spoof := port.begin(WALK, 3, 30, true)
	spoof.phase = "preview"
	_need(not port.confirm(spoof, 4), "request fields do not grant consent")
	port.stop()


func _callbacks() -> void:
	for label: String in ["stop", "manual", "nested", "observe", "deny", "replace", "revision",
			"jam", "brake", "halt_reenter", "verify_stop", "unverified"]:
		var host := Probe.new()
		var port := host.connect_actor(_model, _world())
		var r := _start(port)
		_need(port.step(r, 2) and host.cell == 1, "first move")
		match label:
			"stop": host.on_move = port.stop
			"manual": host.on_move = port.take_over
			"nested": host.on_move = port.begin.bind(WALK, 3, 30)
			"observe": host.on_read = port.stop
			"deny": host.on_move = host.set.bind("deny", true)
			"replace": host.on_move = host.set.bind("generation", 2)
			"revision": host.revision += 1
			"jam": host.jam = true
			"brake":
				host.failed_brake = true
				port.stop()
				_need(port.is_faulted() and not port.recover() and port.begin(WALK, 3, 20) == null, "brake latch")
				host.failed_brake = false
				_need(port.recover() and not port.step(r, 4) and r.reason == "halt_unverified", "explicit recovery")
			"halt_reenter":
				host.on_halt = port.stop
				_need(port.begin(WALK, 3, 30) == null and host.brakes == 1, "stop during supersession")
			"verify_stop", "unverified":
				_need(port.step(r, 3) and port.step(r, 4), "reach gate")
				host.bad_readback = label == "unverified"
				if not host.bad_readback:
					host.on_verify = port.stop
				_need(not port.finish(r, 5) and not port.finish(r, 5) and host.verifications == 1, "reject false success")
				_need(r.phase == ("failed" if host.bad_readback else "interrupted"), "distinct outcome")
				continue
		_need(not port.step(r, 3), "blocked step " + label)
		_need(host.cell == 1 and host.auto_direction == 0 and not port.step(r, 4) and not port.finish(r, 4) and
				not host.previous.call(), "no drift " + label)
		if label == "jam":
			_need(r.phase == "failed", "explicit failure")
		if label in ["deny", "replace"]:
			_need(r.phase == "interrupted", "revocation " + label)
		if label == "manual":
			_need(port.is_manual(), "takeover latched")


func _at_write() -> void:
	var host := Probe.new()
	var port := host.connect_actor(_model, _world())
	var blocked := port.begin(WALK, 1, 20)
	host.on_guard = port.take_over
	_need(not port.confirm(blocked, 2) and port.is_manual() and blocked.reason == "manual", "take over inside guard")
	_need(port.return_control() and host.writes == 0, "no guard write")
	var r := _start(port, 3)
	host.after_write = host.set.bind("generation", 2)
	_need(port.step(r, 4) and host.cell == 1 and r.steps == 1 and r.halted and
			r.phase == "interrupted" and not port.step(r, 5), "post-write replacement")
	host.after_write = Callable()
	var arrival := _start(port, 6)
	_need(port.step(arrival, 7), "approach")
	host.failed_brake = true
	_need(port.step(arrival, 8) and host.cell == 3 and port.is_faulted() and arrival.phase == "failed" and
			arrival.reason == "halt_unverified" and not port.finish(arrival, 8), "arrival without a proven stop")
	host.failed_brake = false
	_need(port.recover() and host.verifications == 0, "repair leaves arrival dead")
	host.cell = 0
	var notify := _start(port, 9)
	host.after_write = port.take_over
	_need(port.step(notify, 10) and notify.phase == "interrupted" and notify.reason == "manual" and
			notify.started_at == 10 and notify.steps == 1 and notify.halted and host.auto_direction == 0 and
			host.cell == 1 and not port.step(notify, 11), "takeover reported immediately after the write")


func _contention() -> void:
	var world := _world()
	var actor := Courier.new()
	var partner := Courier.new("other")
	var one := actor.connect_actor(_model, world)
	var two := partner.connect_actor(_model, world)
	var r := _start(one)
	_need(one.step(r, 2), "held in motion")
	var competitor := two.begin(WALK, 2, 30)
	_need(not two.confirm(competitor, 2), "claim unavailable")
	one.stop()
	_need(two.confirm(two.begin(WALK, 3, 30), 3), "claim returned")
	two.stop()


func _replay(mode: String, order: String) -> String:
	var world := _world()
	var host := Courier.new()
	var port := host.connect_actor(_model, world)
	var cold := mode == "cold"
	var r := port.begin(WALK, 1, 9, cold)
	if not cold and (not port.confirm(r, 1) or not port.step(r, 2)):
		push_error("setup")
		return ""
	var before := -1
	var moving := -1
	var residual := -1
	for i in order.length():
		var tick := i + (2 if cold else 3)
		match order[i]:
			"r": port.review(r, "walk", "gate", tick)
			"c": port.confirm(r, tick)
			"a", "b", "s": port.step(r, tick)
			"l": port.review(r, "walk", "gate", tick)
			"f": port.finish(r, tick)
			"x":
				before = host.writes
				moving = host.auto_direction
				match mode:
					"cold", "stop": port.stop()
					"takeover": port.take_over()
					"input": port.begin(CHINESE, tick, 15)
					"hidden":
						host.visible = false
						port.step(r, tick)
					"replaced":
						host.generation += 1
						port.step(r, tick)
					"reset":
						world.reset(2)
						port.step(r, tick)
					"revoked":
						host.permitted = false
						port.step(r, tick)
					"deadline": port.step(r, 9)
					_: push_error(mode)
				residual = host.auto_direction
	for tick in range(10, 13):
		port.step(r, tick)
		host.cell += host.auto_direction
	var row := " ".join([mode, order, r.phase, r.started_at, r.steps, before, host.writes,
			host.cell, moving, residual, host.brakes, host.verifications, int(r.halted)])
	port.stop()
	return row


func _initialize() -> void:
	if not _model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		quit(1)
		return
	_boundaries()
	_callbacks()
	_at_write()
	_contention()
	if _failed:
		quit(1)
		return
	var output := FileAccess.open("res://traces.txt", FileAccess.WRITE)
	for line: String in FileAccess.get_file_as_string("res://orders.txt").split("\n", false):
		var parts := line.strip_edges().split(" ")
		output.store_line(_replay(parts[0], parts[1]))
	output.close()
	print("GAMECUE_MOTION checks=", _checks)
	quit()
