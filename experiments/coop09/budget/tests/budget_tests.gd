extends SceneTree

const Budget := preload("res://observation_budget.gd")
var _failed := false
var _jobs := ""


func _require(ok: bool, message: String) -> void:
	if not ok and not _failed:
		push_error(message)
		_failed = true


func _none(_job: RefCounted) -> void:
	_require(false, "unexpected observation")


func _contexts() -> void:
	var bad := Budget.new(1, 1, 4097, 1)
	_require(bad.epoch == 0 and not bad.reset(2) and bad.step(0, _none).status == "invalid", "invalid size")
	var b := Budget.new(7, 2, 3, 2)
	_require(not b.bind(7, 0, 1, 0) and not b.bind(7, 3, 1, 0), "actor range")
	_require(b.stop(7, 1, 2, 4) and not b.bind(7, 1, 2, 4) and not b.bind(7, 1, 1, 99), "early stop")
	_require(b.bind(7, 1, 2, 5) and b.bind(7, 2, 1, 0), "advance")
	_require(b.offer(7, 1, 2, 6, 1, 999, 1000) == "stale", "unbound revision advanced clock")
	b.offer(7, 1, 2, 5, 1, 0, 20)
	b.offer(7, 2, 1, 0, 1, 0, 20)
	b.offer(7, 1, 2, 5, 2, 0, 20)
	_require(b.bind(7, 1, 2, 5) and b.count == 3, "distinct actors and scopes")
	_require(b.bind(7, 1, 3, 0) and b.count == 1 and b.cancelled_count == 2, "replace actor")
	_require(not b.stop(7, 1, 2, 88) and b.offer(7, 1, 2, 5, 3, 0, 20) == "stale", "late context")
	var report := b.step(1, func(j): _require(j.actor == 2, "cross-actor cancellation"))
	_require(report.dispatched == 1 and not b.reset(6) and b.reset(8) and not b.reset(8), "reload")
	_require(not b.bind(7, 1, 4, 1) and b.offer(8, 1, 3, 0, 0, 0, 1) == "stale", "old world")
	_require(b.step(0, _none).status == "drained", "new clock")


func _fairness() -> void:
	var b := Budget.new(1, 2, 8, 3)
	b.bind(1, 1, 1, 0)
	b.bind(1, 2, 1, 0)
	var order := []
	for t in 4:
		var state := b.offer(1, 1, 1, 0, 0, t, t + 8, 3)
		_require(state == ("queued" if t == 0 else "coalesced"), "coalescing")
		b.offer(1, 2, 1, 0, t, t, 20, 1, true)
		var s := b.step(t, func(j):
			order.append(j.actor)
			if j.actor == 1:
				_require(j.queued_at == 0 and j.expires == 8, "deadline extension")
		)
		_require(s.dispatched == 1 and s.status == "budget" and s.pending == 1, "reserved head")
		_require(s.units == (3 if t == 3 else 1) and s.oldest_delay == (3 if t == 3 else 0), "cost and wait")
	_require(order == [2, 2, 2, 1], "priority starvation")
	_require(b.stop(1, 2, 1, 0) and b.count == 0, "stop")
	b = Budget.new(1, 257, 257, 1)
	for a in range(1, 258):
		b.bind(1, a, 1, 0)
		if a <= 256:
			_require(b.offer(1, a, 1, 0, 0, 0, 2048) == "queued", "routine admission")
	for t in 1024:
		b.offer(1, 257, 1, 0, 0, t, 2048, 1, true)
		var expected_actor := 1 + (t >> 2) if t % 4 == 3 else 257
		var s := b.step(t, func(j): _require(j.actor == expected_actor, "persistent urgent stream"))
		_require(s.dispatched == 1 and (expected_actor == 257 or s.oldest_delay == t), "routine delay")
	_require(b.count == 1 and b.expired_count == 0 and b.full_count == 0, "continuous pressure")


func _pressure() -> void:
	var b := Budget.new(1, 1, 3, 2)
	b.bind(1, 1, 1, 0)
	for i in 3:
		b.offer(1, 1, 1, 0, i, 0, 90)
	b.offer(1, 1, 1, 0, 2, 0, 2)
	_require(b.offer(1, 1, 1, 0, 3, 1, 90, 2, true) == "full", "no priority eviction")
	_require(b.offer(1, 1, 1, 0, 3, 2, 90) == "queued" and b.expired_count == 1, "buried expiry")
	_require(b.offer(1, 1, 1, 0, 1, 2, 90, 3) == "too_costly" and b.cancelled_count == 1, "underpricing")
	var order := []
	var s := b.step(2, func(j): order.append(j.scope))
	_require(s.units == 2 and order == [0, 3], "FIFO")
	b = Budget.new(1, 1, 4096, 3)
	b.bind(1, 1, 1, 0)
	for i in 4096:
		b.offer(1, 1, 1, 0, i, 0, 1)
	s = b.step(1, _none)
	_require(s.status == "budget" and s.expired == 3 and s.pending == 4093 and s.units == 0, "expiry burst")
	_require(b.stop(1, 1, 1, 0) and b.count == 0 and b.cancelled_count == 4093, "immediate stop")
	b = Budget.new(1, 4096, 4096, 4096)
	var limit := 9223372036854775807
	for i in range(1, 4097):
		b.bind(1, i, limit, limit)
		b.offer(1, i, limit, limit, 2147483647, limit - 1, limit)
	s = b.step(limit - 1, func(j): _require(j.scope == 2147483647, "key"))
	_require(s.dispatched == 4096, "maximum configuration")


func _interrupts() -> void:
	var b := Budget.new(1, 3, 4, 4)
	for actor in range(1, 4):
		b.bind(1, actor, 1, 0)
		b.offer(1, actor, 1, 0, 0, 0, 9)
	var s := b.step(1, func(j):
		_require(j.actor == 1 and b.step(2, _none).status == "busy", "recursive step")
		_require(b.offer(1, 1, 1, 0, 0, 1, 9) == "busy", "recursive offer")
		_require(b.stop(1, 2, 1, 0) and b.bind(1, 3, 1, 1) and b.count == 0, "live invalidation")
	)
	_require(s.dispatched == 1 and s.pending == 0 and b.cancelled_count == 2, "stale callbacks")
	for i in 2:
		b.offer(1, 1, 1, 0, i, 2, 9)
	s = b.step(2, func(_j): b.reset(2))
	_require(s.status == "reset" and s.dispatched == 1 and b.cancelled_count == 3, "inline reload")
	b.bind(2, 1, 1, 0)
	for i in 3:
		b.offer(2, 1, 1, 0, i, 0, 9)
	s = b.step(0, func(_j): OS.delay_usec(1000), 1)
	_require(s.status == "elapsed" and s.dispatched == 1 and s.pending == 2, "soft cap")
	_require(Budget.interested(0, 0, 1, 1, 1) and not Budget.interested(0, 0, 1, 2, 1), "dirty cells")
	_require(Budget.interested(0, 0, -1, 999, 999), "unknown radius")
	_require(not Budget.interested(-2147483648, 0, 2147483647, 2147483647, 0), "coordinate overflow")


func _record(j: RefCounted) -> void:
	_jobs += ":%d/%d/%d/%d/%d/%d/%d/%d/%d" % [
		j.epoch, j.actor, j.generation, j.revision, j.scope, j.queued_at, j.expires, j.cost, int(j.urgent)]


func _compare() -> int:
	var b := Budget.new(10, 16, 19, 6)
	var cases := FileAccess.open("res://cases.txt", FileAccess.READ)
	var n := 0
	if cases == null:
		_require(false, "missing comparison inputs")
		return n
	while cases.get_position() < cases.get_length() and not _failed:
		n += 1
		var p := cases.get_line().split(" ")
		var actual := ""
		match p[0]:
			"b":
				actual = str(int(b.bind(int(p[1]), int(p[2]), int(p[3]), int(p[4]))))
			"x":
				actual = str(int(b.stop(int(p[1]), int(p[2]), int(p[3]), int(p[4]))))
			"r":
				actual = str(int(b.reset(int(p[1]))))
			"o":
				actual = b.offer(int(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5]),
					int(p[6]), int(p[7]), int(p[8]), int(p[9]) == 1)
			"s":
				_jobs = ""
				var s := b.step(int(p[1]), _record)
				actual = "%s/%d/%d/%d/%d/%d" % [
					s.status, s.dispatched, s.units, s.expired, s.oldest_delay, s.pending] + _jobs
			_:
				_require(false, "unexpected comparison command")
		actual += "|%d/%d/%d/%d/%d/%d/%d/%d/%d" % [b.epoch, b.count, b.queued_count, b.coalesced_count,
			b.rejected_count, b.full_count, b.expired_count, b.cancelled_count, b.dispatched_count]
		if actual != p[-1]:
			_require(false, "operation %d: %s vs %s" % [n, actual, p[-1]])
	cases.close()
	return n


func _init() -> void:
	_contexts()
	_fairness()
	_pressure()
	_interrupts()
	var n := _compare()
	_require(n == 11963, "incomplete trace")
	if not _failed:
		print("BUDGET_GD_OK operations=", n)
	quit(1 if _failed else 0)
