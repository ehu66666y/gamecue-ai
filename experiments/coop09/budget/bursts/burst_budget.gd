extends RefCounted
## One complete view per actor, ordered by exclusive deadline.


class BurstRequest extends RefCounted:
	var epoch: int
	var actor: int
	var generation: int
	var revision: int
	var scope: int
	var queued_at: int
	var expires: int
	var urgent: bool
	var cost := 1


class ActorSlot extends RefCounted:
	var generation: int
	var revision: int
	var queued_at: int
	var expires: int
	var active: bool
	var pending: bool
	var urgent: bool
	var scope := -1
	var previous: int
	var next: int


var _slots: Array[ActorSlot] = []
var _order := PackedInt32Array()
var _first: int
var _last: int
var _clock: int
var _last_step: int
var _stepping: bool
var _epoch: int
var _target: int
var _ceiling: int
var _horizon: int
var _count: int
var epoch: int:
	get: return _epoch
var target: int:
	get: return _target
var ceiling: int:
	get: return _ceiling
var horizon: int:
	get: return _horizon
var count: int:
	get: return _count
var queued_count: int
var coalesced_count: int
var rejected_count: int
var dispatched_count: int
var expired_count: int
var cancelled_count: int


func _init(world: int, actors: int, steady: int, maximum: int, window: int) -> void:
	if world < 1 or actors < 1 or actors > 4096 or steady < 1 or maximum < steady \
			or maximum > 4096 or window < 1 or window > 4096:
		return
	_target = steady
	_ceiling = maximum
	_horizon = window
	_slots.resize(actors + 1)
	_order.resize(actors)
	reset(world)


func reset(new_epoch: int) -> bool:
	if _slots.is_empty() or new_epoch <= _epoch:
		return false
	cancelled_count += _count
	_epoch = new_epoch
	_first = 0
	_last = 0
	_count = 0
	_clock = -1
	_last_step = -1
	for a in range(1, _slots.size()):
		_slots[a] = ActorSlot.new()
	return true


func bind(world: int, actor: int, generation: int, revision: int) -> bool:
	return _set_context(world, actor, generation, revision, true)


func stop(world: int, actor: int, generation: int, revision: int) -> bool:
	return _set_context(world, actor, generation, revision, false)


func _set_context(world: int, actor: int, generation: int, revision: int, active: bool) -> bool:
	if world != _epoch or actor < 1 or actor >= _slots.size() or generation < 1 or revision < 0:
		return false
	var s := _slots[actor]
	if generation < s.generation or (generation == s.generation and revision < s.revision):
		return false
	if generation == s.generation and revision == s.revision:
		if active == s.active:
			return true
		if active:
			return false
	if s.pending:
		_remove(actor)
		cancelled_count += 1
	s.generation = generation
	s.revision = revision
	s.scope = -1
	s.active = active
	return true


func _remove(actor: int) -> void:
	var s := _slots[actor]
	if s.previous == 0:
		_first = s.next
	else:
		_slots[s.previous].next = s.next
	if s.next == 0:
		_last = s.previous
	else:
		_slots[s.next].previous = s.previous
	s.pending = false
	_count -= 1


func _reject(reason: String) -> String:
	rejected_count += 1
	return reason


## A fresh offer uses now + horizon. A duplicate keeps the original deadline.
func offer(world: int, actor: int, generation: int, revision: int, scope: int,
		now: int, expires: int, cost := 1, urgent := false) -> String:
	if _stepping:
		return _reject("busy")
	if actor < 1 or actor >= _slots.size() or generation < 1 or revision < 0 \
			or scope < 0 or scope > 2147483647 or now < 0 or expires < 0 or cost != 1:
		return _reject("invalid")
	var s := _slots[actor]
	if world != _epoch or not s.active or generation != s.generation or revision != s.revision or now < _clock:
		return _reject("stale")
	if now == _last_step:
		return _reject("closed")
	if expires <= now:
		return _reject("expired")
	if expires - now != _horizon:
		return _reject("window")
	_clock = now
	if s.scope >= 0 and s.scope != scope:
		stop(world, actor, generation, revision)
		return _reject("scope")
	if s.pending and s.expires <= now:
		_remove(actor)
		expired_count += 1
	if s.pending:
		s.urgent = s.urgent or urgent
		coalesced_count += 1
		return "coalesced"
	s.scope = scope
	s.queued_at = now
	s.expires = expires
	s.urgent = urgent
	s.pending = true
	s.previous = _last
	s.next = 0
	if _last == 0:
		_first = actor
	else:
		_slots[_last].next = actor
	_last = actor
	_count += 1
	queued_count += 1
	return "queued"


# Monotone arrival + fixed horizon keeps this list sorted. Two passes per
# deadline preserve arrival order within each priority. No whole-world sort.
func _plan(now: int) -> int:
	var cursor := _first
	var n := 0
	var required := 0
	while cursor != 0:
		var group := cursor
		var deadline := _slots[group].expires
		while cursor != 0 and _slots[cursor].expires == deadline:
			if _slots[cursor].urgent:
				_order[n] = cursor
				n += 1
			cursor = _slots[cursor].next
		while group != cursor:
			if not _slots[group].urgent:
				_order[n] = group
				n += 1
			group = _slots[group].next
		@warning_ignore("integer_division")
		required = maxi(required, 1 + (n - 1) / (deadline - now))
	return required


func _report(status: String, required := 0, planned := 0, dispatched := 0,
		expired := 0, delay := 0) -> Dictionary:
	return {"status": status, "required_units": required, "planned": planned, "overloaded": required > _ceiling,
		"units": dispatched, "dispatched": dispatched, "expired": expired, "pending": _count, "oldest_delay": delay}


func step(now: int, observe: Callable) -> Dictionary:
	if _stepping:
		return _report("busy")
	if _epoch == 0 or now < 0 or not observe.is_valid():
		return _report("invalid")
	if now < _clock:
		return _report("stale")
	if now == _last_step:
		return _report("duplicate")
	_clock = now
	_last_step = now
	var expired := 0
	while _first != 0 and _slots[_first].expires <= now:
		_remove(_first)
		expired += 1
		expired_count += 1
	var required := _plan(now)
	var planned := mini(_count, mini(_ceiling, maxi(_target, required)))
	var world := _epoch
	var delay := 0
	var dispatched := 0
	var status := ""
	_stepping = true
	for i in _count:
		if dispatched >= planned:
			break
		var a := _order[i]
		var s := _slots[a]
		if not s.pending:
			continue # A prior callback stopped or rebound the actor.
		if not observe.is_valid():
			status = "invalid"
			break
		var job := BurstRequest.new()
		job.epoch = world
		job.actor = a
		job.generation = s.generation
		job.revision = s.revision
		job.scope = s.scope
		job.queued_at = s.queued_at
		job.expires = s.expires
		job.urgent = s.urgent
		_remove(a)
		dispatched_count += 1
		dispatched += 1
		delay = maxi(delay, now - job.queued_at)
		observe.call(job)
		if _epoch != world:
			status = "reset"
			break
	_stepping = false
	if status.is_empty():
		status = "budget" if _count else "drained"
	return _report(status, required, planned, dispatched, expired, delay)
