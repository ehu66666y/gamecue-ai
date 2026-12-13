extends RefCounted
## A deterministic, scene-owned crowd. All changes happen on the game thread.
## World units are pixels. The host calls step once per fixed 60 Hz tick.
enum Stimulus { CHIME, RAIN }
enum Mode { IDLE, LOOK, OPEN, FETCH, WALK, DRY, STOP }
const MAX_ACTORS := 256
const MAX_EVENTS := 256
const CANOPIES := [Vector2(140, 174), Vector2(380, 174), Vector2(620, 174), Vector2(860, 174)]
const REACH := 192.0
const BELL_COOLDOWN := 45


class Cue extends RefCounted:
	var sequence: int
	var kind: int
	var center: Vector2
	var strength: float
	var radius: float
	var born: int
	var lifetime: int
	var recipient: int

	func _init(seq: int, type: int, source: Vector2, power: float, range_px: float,
			when: int, ttl := 8, to := -1) -> void:
		sequence = seq
		kind = type
		center = source
		strength = power
		radius = range_px
		born = when
		lifetime = ttl
		recipient = to


class Walker extends RefCounted:
	var id: int
	var pos: Vector2
	var goal: Vector2
	var speed: float
	var noise: float
	var carries: bool
	var mode := Mode.IDLE
	var direction := 0
	var attention_until := 0
	var next_glance := 0
	var rain_until := 0
	var bell_until := 0
	var pending_side := 0
	var slot := -1
	var stride := 0.0
	var wet := false

	func _init(index: int, start: Vector2) -> void:
		id = index
		pos = start
		goal = start
		speed = 143.0 + float((id * 19) % 48)
		noise = 0.12 + float((id * 7) % 13) * 0.01
		carries = id % 9 == 8


var actors: Array[Walker] = []
var tick := 0
var spare := Vector2(468, 329)
var available := true
var owner := -1
var receipts := 0
var disputes := 0
var released := 0
var rejected := 0
var merged := 0
var expired := 0
var heard := 0
var masked := 0
var cooled := 0
var glances := 0
var acted := 0
var sensed := 0
var deferred := 0
var sense_us := 0
var select_us := 0
var resolve_us := 0
var move_us := 0
var _last_seq := 0
var _cursor := 0
var _slots_per := 0
var _vacant: Array[Array] = []
var _bids: Array[Walker] = []
var _walkers: Array[Walker] = []


func setup(starts: PackedVector2Array) -> bool:
	if not actors.is_empty() or starts.is_empty() or starts.size() > MAX_ACTORS:
		return false
	for point in starts:
		if not point.is_finite() or not Rect2(0, 0, 1000, 550).has_point(point):
			return false
	for point in starts:
		actors.append(Walker.new(actors.size(), point))
	_slots_per = ceili(actors.size() / float(CANOPIES.size()))
	for zone in CANOPIES.size():
		var pool := []
		for n in range(_slots_per - 1, -1, -1):
			pool.append(zone * _slots_per + n)
		_vacant.append(pool)
	return true


func stop(index: int) -> bool:
	if index < 0 or index >= actors.size():
		return false
	var a := actors[index]
	if a.mode == Mode.STOP:
		return false
	if a.slot >= 0:
		_vacant[floori(a.slot / float(_slots_per))].append(a.slot)
		a.slot = -1
	if owner == index and receipts == 0:
		owner = -1
		released += 1
	a.mode = Mode.STOP
	a.goal = a.pos
	a.rain_until = 0
	a.bell_until = 0
	return true


func withdraw() -> void:
	available = false
	if owner >= 0 and receipts == 0:
		var actor := actors[owner]
		owner = -1
		released += 1
		actor.mode = Mode.IDLE
		actor.goal = actor.pos
		actor.rain_until = tick + 8


func _sense(a: Walker, event: Cue) -> void:
	if a.mode == Mode.STOP:
		return
	var distance := a.pos.distance_squared_to(event.center)
	var reach_sq := event.radius * event.radius
	if distance >= reach_sq:
		return
	sensed += 1
	var signal_level := event.strength * (1.0 - distance / reach_sq)
	var until := event.born + event.lifetime
	if event.kind == Stimulus.RAIN:
		# Rain is local exposure, not a message about a hidden world object.
		if signal_level >= 0.25 and not a.wet:
			a.rain_until = maxi(a.rain_until, until)
		return
	# A curtain at x=500 muffles bells. No source position or identity is kept.
	if (a.pos.x - 500.0) * (event.center.x - 500.0) < 0.0:
		signal_level *= 0.22
	var snr := signal_level / (a.noise + (0.15 if a.wet else 0.0))
	if snr < 1.0:
		masked += 1
		return
	heard += 1
	if tick < a.next_glance:
		cooled += 1
		return
	a.pending_side = 1 if event.center.x >= a.pos.x else -1
	a.bell_until = until


func _ingest(events: Array) -> void:
	for n in mini(events.size(), MAX_EVENTS):
		if not events[n] is Cue:
			rejected += 1
			continue
		var e: Cue = events[n]
		if e.sequence <= 0 or e.kind not in [Stimulus.CHIME, Stimulus.RAIN] or not e.center.is_finite() \
				or not (e.radius > 0 and e.radius <= 2048 and e.strength > 0 and e.strength <= 1.0) \
				or e.recipient < -1 or e.recipient >= actors.size() or e.born < 0 or e.born > tick \
				or e.lifetime < 1 or e.lifetime > 120 or tick - e.born >= e.lifetime:
			rejected += 1
			continue
		if e.sequence <= _last_seq:
			merged += 1
			continue
		_last_seq = e.sequence
		if e.recipient >= 0:
			_sense(actors[e.recipient], e)
		else:
			for actor in actors:
				_sense(actor, e)
	rejected += maxi(0, events.size() - MAX_EVENTS)


func _select(limit: int) -> void:
	_bids.clear()
	_walkers.clear()
	acted = 0
	deferred = 0
	var offset := _cursor
	for i in actors.size():
		var a := actors[(i + offset) % actors.size()]
		if a.mode == Mode.LOOK and tick >= a.attention_until:
			a.mode = Mode.IDLE
		if a.rain_until == 0 and a.bell_until == 0:
			continue
		if tick >= maxi(a.rain_until, a.bell_until):
			a.rain_until = 0
			a.bell_until = 0
			expired += 1
			continue
		if acted >= limit:
			if deferred == 0:
				_cursor = a.id
			deferred += 1
			continue
		acted += 1
		# A pending stop is applied synchronously by the host. Rain outranks a bell.
		if a.rain_until > tick and a.mode in [Mode.IDLE, Mode.LOOK]:
			a.wet = true
			if a.carries:
				a.mode = Mode.OPEN
			elif available and owner == -1 and a.pos.distance_squared_to(spare) <= REACH * REACH:
				_bids.append(a)
			else:
				_walkers.append(a)
		elif a.bell_until > tick and a.mode in [Mode.IDLE, Mode.LOOK] and tick >= a.next_glance:
			a.direction = a.pending_side
			a.mode = Mode.LOOK
			a.attention_until = tick + 24
			a.next_glance = tick + BELL_COOLDOWN
			glances += 1
		a.rain_until = 0
		a.bell_until = 0


func _resolve() -> void:
	if not _bids.is_empty():
		var winner := _bids[0]
		var closest := INF
		for a in _bids:
			var d := a.pos.distance_squared_to(spare)
			if d < closest or (d == closest and a.id < winner.id):
				closest = d
				winner = a
		owner = winner.id
		winner.mode = Mode.FETCH
		winner.goal = spare
		disputes += _bids.size() - 1
		for a in _bids:
			if a != winner:
				_walkers.append(a)
	var columns := ceili(sqrt(_slots_per))
	for a in _walkers:
		var best := INF
		var zone := -1
		for k in CANOPIES.size():
			var d := a.pos.distance_squared_to(CANOPIES[k])
			if not _vacant[k].is_empty() and d < best:
				zone = k
				best = d
		if zone < 0:
			# Capacity is provisioned at setup. Never send an actor to a taken slot.
			continue
		a.slot = _vacant[zone].pop_back()
		var within := a.slot % _slots_per
		var column := within % columns
		var row := floori(within / float(columns))
		a.goal = CANOPIES[zone] + Vector2((column + 0.5) / columns - 0.5, 0) * 184.0
		a.goal.y += ((row + 0.5) / columns - 0.5) * 86.0
		a.mode = Mode.WALK


func _move() -> void:
	for a in actors:
		if a.mode != Mode.WALK and a.mode != Mode.FETCH:
			continue
		var from := a.pos
		a.pos = a.pos.move_toward(a.goal, a.speed / 60.0)
		a.stride += from.distance_to(a.pos) * 0.32
		if a.pos != a.goal:
			continue
		if a.mode == Mode.WALK:
			a.mode = Mode.DRY
		elif available and owner == a.id and receipts == 0 and a.pos == spare:
			receipts += 1
			available = false
			a.mode = Mode.OPEN


func step(events: Array, budget := MAX_ACTORS) -> void:
	if actors.is_empty():
		return
	tick += 1
	sensed = 0
	var start := Time.get_ticks_usec()
	_ingest(events)
	var after_sense := Time.get_ticks_usec()
	_select(clampi(budget, 0, MAX_ACTORS))
	var after_select := Time.get_ticks_usec()
	_resolve()
	var after_resolve := Time.get_ticks_usec()
	_move()
	sense_us = after_sense - start
	select_us = after_select - after_sense
	resolve_us = after_resolve - after_select
	move_us = Time.get_ticks_usec() - after_resolve


func outcome() -> Dictionary:
	var dry := 0
	var opened := 0
	var stopped := 0
	var moving := 0
	var seen := {}
	var duplicate := 0
	for a in actors:
		if a.slot >= 0:
			duplicate += int(seen.has(a.slot))
			seen[a.slot] = true
		dry += int(a.mode == Mode.DRY and a.pos == a.goal)
		opened += int(a.mode == Mode.OPEN)
		stopped += int(a.mode == Mode.STOP)
		moving += int(a.mode == Mode.WALK or a.mode == Mode.FETCH)
	return {"sheltered":dry, "open":opened, "stopped":stopped, "moving":moving,
		"unfinished":actors.size() - dry - opened - stopped, "receipts":receipts,
		"duplicateSlots":duplicate, "lostBids":disputes, "owner":owner, "released":released,
		"heard":heard, "masked":masked, "glances":glances, "cooled":cooled,
		"merged":merged, "rejected":rejected, "expired":expired}
