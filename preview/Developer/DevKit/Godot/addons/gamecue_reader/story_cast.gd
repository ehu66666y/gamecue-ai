extends RefCounted
## One game-thread owner, one background story worker, independent actors and additive poses.
## Share this instance across speakers. Close it once when the host exits.

const Advisor := preload("story_advisor.gd")
const Worker := preload("story_worker.gd")
const Gesture := preload("gesture_player.gd")
const WORKER_SHA256 := "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
const CAPACITY := 8
const VISIBLE_WEIGHT := 0.024


class Actor:
	extends RefCounted
	var speaker: String:
		get: return _speaker
	var status: String:
		get: return _status
	var error: String:
		get: return _error
	var weight: float:
		get: return _weight
	var reply_ms: int:
		get: return _reply_ms
	var handle: RefCounted:
		get: return _handle

	var _speaker := ""
	var _scope := ""
	var _status := "idle"
	var _error := ""
	var _weight := 0.0
	var _reply_ms := -1
	var _handle: RefCounted
	var _advisor: Advisor
	var _finger: Gesture
	var _ticket: Advisor.Ticket
	var _answer: Worker.Reply
	var _seed := 17
	var _sequence := 0
	var _scene := ""
	var _plot := ""
	var _beat := ""
	var _tone := ""
	var _delivery: Array
	var _start := 0
	var _sample_at := 0
	var _duration := 0
	var _accent := 0

	func _reset_pose_clock() -> void:
		_finger = Gesture.new(1, null, _seed)
		_sequence = 0

	func _refresh(now_ms: int) -> bool:
		return _advisor.update(now_ms, _scene, _plot, _beat, _tone)


class Entry:
	extends RefCounted
	var actor: Actor
	var ticket: Advisor.Ticket
	var deadline: int
	var job := 0


var _worker := Worker.new()
var _actors := {}
var _queue: Array[Entry] = []
var _started := false
var _closed := false
var _failure := ""

var ready: bool:
	get: return _started and not _closed and _worker.ready
var error: String:
	get: return _failure if not _failure.is_empty() else _worker.error
var count: int:
	get: return _queue.size()
var closed: bool:
	get: return _closed


## Start once. A second model needs a separate cast.
func start(directory := "", expected_sha256 := WORKER_SHA256) -> bool:
	if _started or _closed or not _failure.is_empty():
		return false
	_started = expected_sha256.length() == 64 and _worker.start(directory, expected_sha256)
	if not _started:
		_failure = "launch"
	return _started


## The callback must be stateless across tickets and respect cancellation and I/O deadlines.
func start_provider(provider: Callable) -> bool:
	if _started or _closed or not _failure.is_empty():
		return false
	_started = _worker.start_provider(provider)
	if not _started:
		_failure = "launch"
	return _started


func add_actor(world: String, save: String, speaker: String, traits: Array = [], seed := 17) -> Actor:
	if _closed:
		return null
	var actor := Actor.new()
	actor._advisor = Advisor.new(world, save, speaker, ["index_raise"], false, traits)
	actor._scope = actor._advisor.export_memory()
	if actor._scope.is_empty() or _actors.has(actor._scope):
		return null
	actor._speaker = speaker
	actor._seed = seed
	actor._reset_pose_clock()
	if not actor._finger.is_ready():
		return null
	_actors[actor._scope] = actor
	return actor


func _owns(actor: Actor) -> bool:
	return actor != null and not _closed and is_same(_actors.get(actor._scope), actor)


func position(actor: Actor) -> int:
	if _owns(actor):
		for i in _queue.size():
			if is_same(_queue[i].actor, actor) and is_same(_queue[i].ticket, actor._ticket):
				return i + 1
	return 0


func _cut(actor: Actor, status: String, reason := "") -> void:
	var slot := position(actor)
	if slot > 0:
		if _queue[slot - 1].job != 0:
			_worker.cancel()
		_queue.remove_at(slot - 1)
	actor._advisor.interrupt()
	actor._finger.stop()
	actor._ticket = null
	actor._handle = null
	actor._answer = null
	actor._weight = 0.0
	actor._status = status
	actor._error = reason


func interrupt(actor: Actor) -> void:
	if _owns(actor):
		_cut(actor, "interrupted")


func end_line(actor: Actor, handle: RefCounted) -> bool:
	if not _owns(actor) or handle == null or not is_same(handle, actor._handle):
		return false
	interrupt(actor)
	return true


func remove_actor(actor: Actor) -> bool:
	if not _owns(actor):
		return false
	_cut(actor, "removed")
	_actors.erase(actor._scope)
	return true


func _expire(wall: int) -> void:
	# Unattended actors cannot retain the head indefinitely.
	for i in range(_queue.size() - 1, -1, -1):
		if wall >= _queue[i].deadline:
			_cut(_queue[i].actor, "late", "timeout")


static func _valid_delivery(values: Array) -> bool:
	if values.size() != 5:
		return false
	for value in values:
		if not ((value is float or value is int) and value >= 0 and value <= 1):
			return false
	return true


## Delivery is [emphasis, pace, fatigue, familiarity, energy]. Retain this exact handle for callbacks.
func speak(actor: Actor, now_ms: int, speaker: String, scene: String, plot: String, beat: String,
		tone: String, delivery: Array, allowed := true, duration_ms := 4100, accent_ms := 910,
		expiry_ms := 2350, observation := "") -> RefCounted:
	if not _owns(actor):
		return null
	interrupt(actor)
	actor._reply_ms = -1
	if not allowed or actor.speaker != speaker:
		return null
	if not _valid_delivery(delivery) or accent_ms < 0 or accent_ms >= expiry_ms or \
			expiry_ms > 15000 or expiry_ms > duration_ms or actor._sequence >= Gesture.MAX_ID or \
			not actor._advisor.update(now_ms, scene, plot, beat, tone) or \
			(not observation.is_empty() and not actor._advisor.observe(now_ms, observation)):
		_cut(actor, "invalid")
		return null
	if not _started or not error.is_empty():
		_cut(actor, "unavailable", error if not error.is_empty() else "disabled")
		return null
	actor._ticket = actor._advisor.request(now_ms, expiry_ms)
	if actor._ticket == null:
		_cut(actor, "guarded")
		return null
	var wall := Time.get_ticks_msec()
	_expire(wall)
	if count >= CAPACITY:
		_cut(actor, "guarded", "queue_full")
		return null
	actor._scene = scene
	actor._plot = plot
	actor._beat = beat
	actor._tone = tone
	actor._delivery = delivery.duplicate()
	actor._start = now_ms
	actor._duration = duration_ms
	actor._accent = accent_ms
	actor._sequence += 1
	actor._handle = RefCounted.new()
	actor._status = "waiting"
	var entry := Entry.new()
	entry.actor = actor
	entry.ticket = actor._ticket
	entry.deadline = wall + expiry_ms
	_queue.append(entry)
	tick(actor, now_ms, allowed)
	return actor._handle


func _poll(actor: Actor, now_ms: int, age: int) -> void:
	if not actor._advisor.pending(actor._ticket, now_ms):
		_cut(actor, "late")
		return
	if not error.is_empty():
		_cut(actor, "unavailable", error)
		return
	if actor._answer == null:
		var wall := Time.get_ticks_msec()
		_expire(wall)
		if position(actor) != 1:
			return
		# Only the head actor can submit, after checking its own clock and live permission.
		var head := _queue[0]
		if head.job == 0:
			if ready:
				var budget := mini(head.deadline - wall, head.ticket.expires_ms - now_ms)
				head.job = _worker.submit(Advisor.INSTRUCTIONS, head.ticket.prompt, head.ticket.choices.size(), budget)
				if head.job == 0:
					_cut(actor, "unavailable", "submit")
			return
		var reply := _worker.poll()
		if reply == null:
			return
		_queue.pop_front()
		if reply.job != head.job or not reply.error.is_empty():
			_cut(actor, "late" if reply.error == "timeout" else "invalid",
				"job" if reply.job != head.job else reply.error)
			return
		actor._reply_ms = reply.elapsed_ms
		actor._answer = reply
		actor._status = "queued"
	if age < actor._accent:
		return
	var wire := actor._answer.wire
	actor._answer = null
	var id := actor._advisor.resolve(actor._ticket, now_ms, wire, true)
	if id != "index_raise":
		_cut(actor, "still" if wire == '{"choice":0}' else "invalid")
		return
	var v := actor._delivery
	if not actor._finger.try_start(1, actor._sequence, now_ms, v[0], v[1], v[2], v[3], v[4]):
		actor._advisor.report(actor._ticket, now_ms, false)
		_cut(actor, "invalid")
		return
	actor._status = "lifting"


## Supply fresh host permission every frame, including pause, speaker and rig changes.
func tick(actor: Actor, now_ms: int, allowed: bool) -> float:
	if not _owns(actor) or actor._handle == null:
		return 0.0
	if not allowed:
		interrupt(actor)
		return 0.0
	if not actor._refresh(now_ms):
		_cut(actor, "invalid")
		return 0.0
	var age := now_ms - actor._start
	if age >= actor._duration or (actor.status == "lifting" and now_ms >= actor._ticket.expires_ms):
		_cut(actor, "raised" if actor.status == "raised" else "late")
		return 0.0
	if actor.status == "waiting" or actor.status == "queued":
		_poll(actor, now_ms, age)
	if actor.status != "lifting" and actor.status != "raised":
		return 0.0
	actor._sample_at = now_ms
	actor._weight = actor._finger.sample(1, now_ms)
	if not actor._finger.is_active():
		if actor.status == "lifting":
			actor._advisor.report(actor._ticket, now_ms, false)
		_cut(actor, "raised" if actor.status == "raised" else "unseen")
	return actor.weight


## Call only from the host's visible contribution callback, once the pose is really applied.
func confirm_visible(actor: Actor, handle: RefCounted, now_ms: int, allowed: bool) -> bool:
	if not _owns(actor) or handle == null or not is_same(handle, actor._handle):
		return false
	if not allowed:
		interrupt(actor)
		return false
	if actor.status != "lifting" or actor._sample_at != now_ms or actor.weight <= VISIBLE_WEIGHT:
		return false
	if not actor._advisor.report(actor._ticket, now_ms, true):
		_cut(actor, "invalid")
		return false
	actor._status = "raised"
	return true


func memory_summary(actor: Actor) -> String:
	return actor._advisor.memory_summary() if _owns(actor) else ""


func export_memory(actor: Actor, now_ms: int) -> String:
	if not _owns(actor):
		return ""
	_cut(actor, "idle")
	if not actor._advisor.update(now_ms, "idle", "idle", "idle", "idle", false):
		actor._status = "invalid"
		return ""
	return actor._advisor.export_memory()


func import_memory(actor: Actor, snapshot: String, now_ms: int) -> bool:
	if not _owns(actor):
		return false
	_cut(actor, "idle")
	if not actor._advisor.import_memory(snapshot, now_ms):
		actor._status = "invalid"
		return false
	actor._reset_pose_clock()
	return true


func clear_memory(actor: Actor, now_ms: int) -> bool:
	return _owns(actor) and import_memory(actor, actor._scope, now_ms)


## Terminal owner teardown. Removing one speaker never joins the shared worker.
func close() -> void:
	if _closed:
		return
	for actor: Actor in _actors.values():
		_cut(actor, "closed")
	_actors.clear()
	_closed = true
	_failure = "closed"
	_worker.close()
