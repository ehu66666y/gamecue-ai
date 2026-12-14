extends SceneTree

const Budget := preload("res://burst_budget.gd")
var _failed := false


func _need(ok: bool, message: String) -> void:
	if not ok and not _failed:
		push_error(message)
		_failed = true


func _make(n: int, target: int, maximum: int) -> Budget:
	var b := Budget.new(1, n, target, maximum, 6)
	for a in range(1, n + 1):
		_need(b.bind(1, a, 1, 0), "initial context")
	return b


func _none(_job: RefCounted) -> void:
	_need(false, "stale callback")


func _burst(n: int, cap: int) -> void:
	var b := _make(n, 8, cap)
	var seen := {}
	for a in range(1, n + 1):
		_need(b.offer(1, a, 1, 0, 5, 0, 6) == "queued", "admission")
		_need(b.offer(1, a, 1, 0, 5, 0, 6, 1, a % 3 == 0) == "coalesced", "promotion")
	for t in 7:
		var s := b.step(t, func(j):
			_need(j.queued_at == 0 and j.expires == 6 and j.expires > t and not seen.has(j.actor) \
				and j.urgent == (j.actor % 3 == 0), "expired or duplicate")
			seen[j.actor] = true
		)
		_need(s.dispatched == s.planned and s.units <= cap and s.overloaded == (s.required_units > cap), "limit")
		if t == 0:
			_need(s.required_units == ceili(n / 6.0), "first prefix")
		_need(b.queued_count == b.count + b.dispatched_count + b.expired_count + b.cancelled_count, "accounting")
	_need(b.count == 0 and b.expired_count == maxi(0, n - cap * 6) and seen.size() == mini(cap * 6, n), "capacity")


func _context() -> void:
	var b := _make(3, 3, 3)
	_need(b.stop(1, 2, 2, 3) and not b.bind(1, 2, 2, 3) and not b.bind(1, 2, 1, 99), "early stop")
	_need(b.bind(1, 2, 2, 4) and not b.stop(1, 2, 2, 3), "late stop")
	_need(b.offer(1, 2, 1, 0, 1, 900, 906) == "stale", "retired actor")
	_need(b.offer(1, 2, 2, 4, 1, 0, 7) == "window" and b.offer(1, 2, 2, 4, 1, 0, 6, 2) == "invalid", "shape")
	b.offer(1, 2, 2, 4, 1, 0, 6)
	_need(b.offer(1, 2, 2, 4, 2, 0, 6) == "scope" and b.count == 0 and not b.bind(1, 2, 2, 4), "moved actor")
	_need(b.step(0, _none).status == "drained" and b.step(0, _none).status == "duplicate", "tick")
	_need(b.offer(1, 1, 1, 0, 1, 0, 6) == "closed", "late arrival")
	b.offer(1, 1, 1, 0, 1, 1, 7)
	b.offer(1, 3, 1, 0, 1, 1, 7)
	var s := b.step(1, func(j):
		_need(j.actor == 1 and b.step(2, _none).status == "busy", "nested dispatch")
		_need(b.offer(1, 1, 1, 0, 1, 2, 8) == "busy" and b.stop(1, 3, 1, 0), "immediate stop")
	)
	_need(s.dispatched == 1 and s.pending == 0 and b.cancelled_count == 2, "stop in callback")
	b.offer(1, 1, 1, 0, 1, 2, 8)
	s = b.step(2, func(_j): b.reset(2))
	_need(s.status == "reset" and not b.reset(1) and not b.bind(1, 3, 2, 0), "reload")


func _prefixes() -> void:
	var b := _make(16, 1, 4)
	for a in range(1, 9):
		b.offer(1, a, 1, 0, 5, 0, 6)
	var s := b.step(0, func(_j): pass)
	_need(s.dispatched == 2, "spread load")
	for a in range(9, 17):
		b.offer(1, a, 1, 0, 5, 1, 7, 1, true)
	_need(b.offer(1, 8, 1, 0, 5, 1, 7, 1, true) == "coalesced", "earlier deadline")
	var order := []
	s = b.step(1, func(j):
		_need(j.queued_at == 0 and j.expires == 6, "extended deadline")
		order.append(j.actor)
	)
	_need(s.required_units == 3 and order == [8, 3, 4], "deadline before urgency")
	s = b.step(5, func(_j): pass)
	_need(s.required_units == 6 and s.overloaded and s.units == 4, "skip detected")
	_need(b.step(7, _none).expired == 7, "expired cleanup")
	b = _make(7, 1, 7)
	for a in range(1, 6):
		b.offer(1, a, 1, 0, 1, 0, 6)
	for a in range(6, 8):
		b.offer(1, a, 1, 0, 1, 5, 11, 1, true)
	s = b.step(5, func(j): _need(j.actor <= 5, "priority jumped deadline"))
	_need(s.required_units == 5 and s.dispatched == 5, "tight prefix controls rate")


func _init() -> void:
	for n in [8, 64, 256, 4096]:
		_burst(n, 8)
		_burst(n, maxi(8, ceili(n / 6.0)))
	_burst(256, 42)
	_prefixes()
	_context()
	if not _failed:
		print("BURST_GD_OK")
	quit(1 if _failed else 0)
