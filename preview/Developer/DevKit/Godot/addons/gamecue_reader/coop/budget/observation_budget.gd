extends RefCounted
## One world on the game thread. The host resolves a fresh view in the callback.


class ObservationRequest extends RefCounted:
	var epoch: int
	var actor: int
	var generation: int
	var revision: int
	var scope: int
	var queued_at: int
	var expires: int
	var cost: int
	var urgent: bool


class ActorContext extends RefCounted:
	var generation: int
	var revision: int
	var active: bool
	var first: int


class Slot extends RefCounted:
	var job: ObservationRequest
	var previous: int
	var next: int
	var actor_previous: int
	var actor_next: int
	var heap_index: int


var _contexts: Array[ActorContext] = []
var _slots: Array[Slot] = []
var _by_scope: Dictionary[int, int] = {}
var _heap := PackedInt32Array()
var _head: Array[int] = [0, 0]
var _tail: Array[int] = [0, 0]
var _free: int
var _burst: int
var _clock: int
var _last_step: int
var _stepping: bool
var _epoch: int
var _units: int

var epoch: int:
	get: return _epoch
var units_per_step: int:
	get: return _units
var count: int:
	get: return _by_scope.size()

## Lifetime counts include reloads. rejected_count includes full_count.
var queued_count: int
var coalesced_count: int
var rejected_count: int
var full_count: int
var expired_count: int
var cancelled_count: int
var dispatched_count: int


func _init(world: int, actors: int, capacity: int, budget: int) -> void:
	if world < 1 or actors < 1 or actors > 4096 or capacity < 1 or capacity > 4096 or budget < 1 or budget > 4096:
		return # Invalid configuration leaves the instance disabled (epoch == 0).
	_units = budget
	_contexts.resize(actors + 1)
	_slots.resize(capacity + 1)
	_heap.resize(capacity + 1)
	for i in range(1, actors + 1):
		_contexts[i] = ActorContext.new()
	for i in range(1, capacity + 1):
		_slots[i] = Slot.new()
	reset(world)


## Conservative square of host cells. Unknown range means refresh.
static func interested(x: int, y: int, radius: int, dirty_x: int, dirty_y: int) -> bool:
	if radius < 0 or mini(mini(x, y), mini(dirty_x, dirty_y)) < -2147483648:
		return true
	if maxi(maxi(x, y), maxi(dirty_x, dirty_y)) > 2147483647:
		return true
	return absi(x - dirty_x) <= radius and absi(y - dirty_y) <= radius


func reset(new_epoch: int) -> bool:
	if _slots.is_empty() or new_epoch <= _epoch:
		return false
	cancelled_count += count
	_epoch = new_epoch
	_by_scope.clear()
	for i in range(1, _contexts.size()):
		var c := _contexts[i]
		c.generation = 0
		c.revision = 0
		c.active = false
		c.first = 0
	for i in range(1, _slots.size()):
		var slot := _slots[i]
		slot.job = null
		slot.next = i + 1 if i + 1 < _slots.size() else 0
		slot.actor_previous = 0
	_free = 1
	_head[0] = 0
	_head[1] = 0
	_tail[0] = 0
	_tail[1] = 0
	_burst = 0
	_clock = -1
	_last_step = -1
	return true


func bind(world: int, actor: int, generation: int, revision: int) -> bool:
	return _set_context(world, actor, generation, revision, true)


func stop(world: int, actor: int, generation: int, revision: int) -> bool:
	return _set_context(world, actor, generation, revision, false)


func _set_context(world: int, actor: int, generation: int, revision: int, active: bool) -> bool:
	if world != _epoch or actor < 1 or actor >= _contexts.size() or generation < 1 or revision < 0:
		return false
	var c := _contexts[actor]
	if generation < c.generation or (generation == c.generation and revision < c.revision):
		return false
	if generation == c.generation and revision == c.revision:
		if active == c.active:
			return true
		if active:
			return false # A delayed bind cannot revive a stopped revision.
	while c.first != 0:
		_remove(c.first)
		cancelled_count += 1
	c.generation = generation
	c.revision = revision
	c.active = active
	return true


func _reject(reason: String) -> String:
	rejected_count += 1
	if reason == "full":
		full_count += 1
	return reason


static func _key(actor: int, scope: int) -> int:
	return (scope << 13) | actor


func offer(world: int, actor: int, generation: int, revision: int, scope: int,
		now: int, expires: int, cost := 1, urgent := false) -> String:
	if _stepping:
		return _reject("busy")
	if actor < 1 or actor >= _contexts.size() or generation < 1 or revision < 0 \
			or scope < 0 or scope > 2147483647 or now < 0 or expires < 0 or cost < 1:
		return _reject("invalid")
	var c := _contexts[actor]
	if world != _epoch or not c.active or generation != c.generation or revision != c.revision or now < _clock:
		return _reject("stale")
	_clock = now
	if expires <= now:
		return _reject("expired")
	var key := _key(actor, scope)
	var id: int = _by_scope.get(key, 0)
	if id != 0 and _slots[id].job.expires <= now:
		_remove(id)
		expired_count += 1
		id = 0
	if cost > _units:
		# A higher estimate must not leave an underpriced duplicate in flight.
		if id != 0:
			_remove(id)
			cancelled_count += 1
		return _reject("too_costly")
	if id != 0:
		var old := _slots[id].job
		if urgent and not old.urgent:
			_unlink(id)
			old.urgent = true
			_append(id)
		if expires < old.expires:
			old.expires = expires
			_sift_up(_slots[id].heap_index, id)
		old.cost = maxi(cost, old.cost)
		coalesced_count += 1
		return "coalesced"
	if _free == 0:
		# Reclaim one due deadline without scanning the queue.
		if _slots[_heap[1]].job.expires > now:
			return _reject("full")
		_remove(_heap[1])
		expired_count += 1
	id = _free
	var slot := _slots[id]
	_free = slot.next
	var job := ObservationRequest.new()
	job.epoch = world
	job.actor = actor
	job.generation = generation
	job.revision = revision
	job.scope = scope
	job.queued_at = now
	job.expires = expires
	job.cost = cost
	job.urgent = urgent
	slot.job = job
	slot.actor_next = c.first
	if c.first != 0:
		_slots[c.first].actor_previous = id
	c.first = id
	_by_scope[key] = id
	_append(id)
	_sift_up(count, id)
	queued_count += 1
	return "queued"


func _report(status: String, dispatched := 0, units := 0, expired := 0, oldest_delay := 0) -> Dictionary:
	return {"status": status, "pending": count, "dispatched": dispatched, "units": units,
		"expired": expired, "oldest_delay": oldest_delay}


## A synchronous observation can stop, rebind or reload. Nested steps and offers are rejected.
func step(now: int, observe: Callable, soft_microseconds := 0) -> Dictionary:
	if _stepping:
		return _report("busy")
	if _epoch == 0 or now < 0 or not observe.is_valid() or soft_microseconds < 0:
		return _report("invalid")
	if now < _clock:
		return _report("stale")
	if now == _last_step:
		return _report("duplicate")
	_clock = now
	_last_step = now
	var started := Time.get_ticks_usec() if soft_microseconds > 0 else 0
	var world := _epoch
	var oldest_delay := 0
	var dispatched := 0
	var units := 0
	var expired := 0
	var status := "drained"
	_stepping = true
	while count != 0:
		var lane := 1 if _head[1] != 0 and (_head[0] == 0 or _burst < 3) else 0
		var id := _head[lane]
		var job := _slots[id].job
		var overdue := job.expires <= now
		# Keep the head in place instead of skipping expensive work forever.
		if units + expired + (1 if overdue else job.cost) > _units:
			status = "budget"
			break
		if not overdue and not observe.is_valid():
			status = "invalid"
			break
		_remove(id)
		_burst = mini(3, _burst + 1) if lane == 1 else 0
		if overdue:
			expired += 1
			expired_count += 1
		else:
			units += job.cost
			dispatched += 1
			dispatched_count += 1
			oldest_delay = maxi(oldest_delay, now - job.queued_at)
			observe.call(job)
			if _epoch != world:
				status = "reset"
				break
		if soft_microseconds > 0 and Time.get_ticks_usec() - started >= soft_microseconds:
			status = "elapsed"
			break
	_stepping = false
	return _report(status, dispatched, units, expired, oldest_delay)


# Zero is the null link. Integer links avoid cycles between RefCounted objects.
func _append(id: int) -> void:
	var slot := _slots[id]
	var lane := int(slot.job.urgent)
	slot.next = 0
	slot.previous = _tail[lane]
	if slot.previous == 0:
		_head[lane] = id
	else:
		_slots[slot.previous].next = id
	_tail[lane] = id


func _unlink(id: int) -> void:
	var slot := _slots[id]
	var lane := int(slot.job.urgent)
	if slot.previous == 0:
		_head[lane] = slot.next
	else:
		_slots[slot.previous].next = slot.next
	if slot.next == 0:
		_tail[lane] = slot.previous
	else:
		_slots[slot.next].previous = slot.previous


func _remove(id: int) -> void:
	var slot := _slots[id]
	_unlink(id)
	if slot.actor_previous == 0:
		_contexts[slot.job.actor].first = slot.actor_next
	else:
		_slots[slot.actor_previous].actor_next = slot.actor_next
	if slot.actor_next != 0:
		_slots[slot.actor_next].actor_previous = slot.actor_previous
	_by_scope.erase(_key(slot.job.actor, slot.job.scope))
	_remove_deadline(slot.heap_index)
	slot.job = null
	slot.actor_previous = 0
	slot.next = _free
	_free = id


# Exactly one heap entry per pending request, including after a deadline changes.
func _earlier(a: int, b: int) -> bool:
	var x := _slots[a].job.expires
	var y := _slots[b].job.expires
	return x < y or (x == y and a < b)


func _place(index: int, id: int) -> void:
	_heap[index] = id
	_slots[id].heap_index = index


func _sift_up(index: int, id: int) -> void:
	while index > 1 and _earlier(id, _heap[index >> 1]):
		_place(index, _heap[index >> 1])
		index >>= 1
	_place(index, id)


func _remove_deadline(index: int) -> void:
	var size := count
	if index > size:
		return
	var id := _heap[size + 1]
	if index > 1 and _earlier(id, _heap[index >> 1]):
		_sift_up(index, id)
		return
	while index * 2 <= size:
		var child := index * 2
		if child < size and _earlier(_heap[child + 1], _heap[child]):
			child += 1
		if not _earlier(_heap[child], id):
			break
		_place(index, _heap[child])
		index = child
	_place(index, id)
