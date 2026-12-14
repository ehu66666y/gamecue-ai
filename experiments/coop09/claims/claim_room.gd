extends RefCounted
## One loaded world. Build a new room on restore. Host-only, synchronous and single-threaded.

const Board := preload("claim_board.gd")
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Sights := preload("res://addons/gamecue_ai/perception.gd")
const Review := preload("res://addons/gamecue_ai/review_coordinator.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")

# The game can request and review a preview; only the room can change a shared item.
class Channel:
	extends RefCounted

	var _owner: WeakRef
	var _seat: int
	var _review: Review
	var _ttl: int
	var _deadline: int
	var _view := {}

	func _init(room: RefCounted, seat: int, review: Review, ttl: int) -> void:
		_owner = weakref(room)
		_seat = seat
		_review = review
		_ttl = ttl

	func _room() -> Variant:
		return null if _owner == null else _owner.get_ref()

	func current() -> Dictionary:
		return {} if _room() == null else _review.current()

	func candidate_ids() -> Array:
		return [] if _room() == null else _review.candidate_ids()

	func awaiting_review() -> bool:
		return _room() != null and _review.awaiting_review()

	func sample(name: String, epoch: int, revision: int, tick: int, sequence: int,
			evidence: Array, allowed: Array, catalog: Sights.Catalog = null) -> Dictionary:
		var room: Variant = _room()
		if room == null or room.closed:
			return {}
		var peer: Dictionary = room._peers[_seat]
		var frame: Dictionary = peer.eyes.sample(name, epoch, revision, tick, sequence, evidence, allowed, catalog)
		if peer.live != null and frame.get("reason") not in ["scope", "stale"] and \
				(frame.get("valid") != true or _remaining(frame, 1) == 0):
			room._drop(_seat, peer, true)
		return frame

	func ask(text: String, frame: Dictionary, offered_verb: String = "") -> Dictionary:
		var room: Variant = _room()
		if room == null or room.closed:
			return {}
		room._drop(_seat, room._peers[_seat], false)
		_view = {}
		var shown := _review.ask(text, frame, offered_verb)
		if _room() == null:
			_review.invalidate()
			return {}
		if shown.get("can_confirm", false) or not _review.candidate_ids().is_empty():
			_view = Review.Live._view(Review._room(frame)).duplicate(true)
			_deadline = frame.tick + _ttl
		return shown

	func begin_review(ticket: Dictionary, frame: Dictionary, public_text: String, lang: String,
			ranked: Array, deadline_ms := 1000, verify_preview := false) -> Dictionary:
		var room: Variant = _room()
		if room == null or room.closed or room._peers[_seat].live != null:
			return {}
		return _review.begin_review(ticket, frame, public_text, lang, ranked, deadline_ms, verify_preview)

	func query(request: Dictionary, client: Review.Client) -> Dictionary:
		if _room() == null:
			return {}
		return await _review.query(request, client)

	func decide(request: Dictionary, votes: Array, client: Review.Client = null, quorum := 2) -> Dictionary:
		if _room() == null:
			return {}
		return await _review.decide(request, votes, client, quorum)

	func finish(request: Dictionary, reply: Dictionary, frame: Dictionary) -> Dictionary:
		return {} if _room() == null else _review.finish(request, reply, frame)

	func expire(tick: int) -> bool:
		return _room() != null and _review.expire(tick)

	func _detach() -> void:
		_owner = null
		_view = {}
		_review.invalidate()

	func _remaining(frame: Dictionary, requested: Variant) -> int:
		if _view.is_empty() or not requested is int or requested < 1 or requested > 3600 or frame.tick >= _deadline:
			return 0
		if _view != Review.Live._view(Review._room(frame)):
			return 0
		return mini(requested, _deadline - frame.tick)


var _serials := {}
var _board: Board
var _peers := {}
var _slots := {}
var _inside := false
var _closed := false

var epoch: int:
	get: return _board.epoch
var held: int:
	get: return _board.held
var now: int:
	get: return _board.now
var closed: bool:
	get: return _closed


func _init(initial_epoch: Variant, actors: Variant = 256, objects: Variant = 1024) -> void:
	_board = Board.new(initial_epoch, actors, objects)
	_closed = _board.epoch == 0


func _lookup(actor: Variant) -> Variant:
	return null if _closed or not actor is int else _peers.get(actor)


## Give each peer a separate perception stream with private preview receipts.
func register(actor: Variant, name: String, verbs: Dictionary, enable_review := false,
		addresses: Array = [], ttl := 300) -> bool:
	if _closed or _inside or not actor is int or actor < 1 or actor > _board.actor_limit or \
			_peers.has(actor) or not Rules.valid_id(name, 64):
		return false
	for peer in _peers.values():
		if peer.name == name:
			return false
	var eyes := Sights.new(name, epoch)
	var ledger := Ledger.new()
	var stream := Review.new()
	if not ledger.reset(epoch) or not stream.configure(ledger, eyes, verbs, enable_review, addresses, ttl):
		return false
	_peers[actor] = {"name": name, "eyes": eyes, "stream": stream, "input": Channel.new(self, actor, stream, ttl), "live": null}
	return true


func senses(actor: Variant) -> Channel:
	var peer: Variant = _lookup(actor)
	return null if peer == null else peer.input


## Use this stream for ask and optional advice only. Route all shared writes through the room.
func commands(actor: Variant) -> Channel:
	var peer: Variant = _lookup(actor)
	return null if peer == null else peer.input


## Reuse an actor slot, never the old preview, turn number or private observations.
func unregister(actor: Variant) -> bool:
	var peer: Variant = _lookup(actor)
	if peer == null:
		return false
	_peers.erase(actor)
	_drop(actor, peer, false)
	peer.input._detach()
	return true


func _live(peer: Dictionary, frame: Dictionary) -> bool:
	return is_same(frame.get("valid"), true) and frame.has_all(["tick", "revision", "sequence"]) and \
			frame.tick is int and frame.tick >= 0 and frame.tick <= Board.MAX_INT and \
			frame.revision is int and frame.sequence is int and \
			peer.eyes.is_current(frame, peer.name, epoch, frame.revision, frame.tick, frame.sequence)


# The 0.8 UI holds a value copy. Never use target, action or metadata from an untrusted copy.
static func _same(left: Dictionary, right: Dictionary) -> bool:
	return not left.is_empty() and is_same(left.get("stream"), right.get("stream")) and \
			is_same(left.get("turn"), right.get("turn")) and is_same(left.get("token"), right.get("token")) and \
			is_same(left.get("verb"), right.get("verb")) and is_same(left.get("target"), right.get("target"))


func _drop(actor: int, peer: Dictionary, invalidate: bool) -> void:
	var r: Variant = peer.live
	if r == null:
		return
	peer.live = null
	_board.withdraw(epoch, actor, r.serial)
	if invalidate and _same(r.display, peer.stream.current()):
		peer.stream.invalidate()


func interrupt(actor: Variant) -> void:
	var peer: Variant = _lookup(actor)
	if peer != null:
		_drop(actor, peer, false)
		peer.stream.invalidate()


func advance(tick: Variant) -> bool:
	if _closed or not _board.advance(epoch, tick):
		return false
	for actor in _peers:
		var peer: Dictionary = _peers[actor]
		var r: Variant = peer.live
		if r == null:
			continue
		var valid: bool = r.tick == now if r.award == null else _board.matches(r.award, actor, r.serial, r.slot, r.generation, now)
		if not valid or not _same(r.display, peer.stream.current()):
			_drop(actor, peer, true)
	return true


func publish(id: Variant, generation: Variant, available: Variant, tick: Variant) -> bool:
	if _closed or not Rules.valid_id(id,64) or not available is bool or \
			not Board._bounded(generation, 1) or not Board._bounded(tick, now):
		return false
	if not _slots.has(id):
		if _slots.size() == _board.slot_limit:
			return false
		_slots[id] = _slots.size() + 1
	var slot: int = _slots[id]
	if tick > now and not advance(tick):
		return false
	if not _board.publish(epoch, slot, generation, available, tick):
		return false
	for actor in _peers:
		var peer: Dictionary = _peers[actor]
		var r: Variant = peer.live
		if r != null and r.slot == slot and (not available or r.generation != generation):
			_drop(actor, peer, true)
	return true


## Confirmed by the player on this exact display, awaiting arbitration.
func offer(actor: Variant, shown: Dictionary, view: Dictionary, priority: Variant = 1, ttl: Variant = 8) -> bool:
	var peer: Variant = _lookup(actor)
	if peer == null or _inside:
		return false
	var display: Dictionary = peer.stream.current()
	if not _same(shown, display) or display.get("can_confirm") != true or display.get("route") != "preview" or \
			not _live(peer, view) or view.tick < now:
		return false
	if peer.live != null and _same(peer.live.display, display):
		return false
	_drop(actor, peer, false)
	ttl = peer.input._remaining(view, ttl)
	var serial: int = _serials.get(actor, 0)
	if ttl == 0 or serial == Board.MAX_INT or not _slots.has(display.target):
		peer.stream.invalidate()
		return false
	serial += 1
	_serials[actor] = serial
	var slot: int = _slots[display.target]
	for item in view.items:
		if item.id != display.target:
			continue
		if not Board._bounded(item.generation, 1):
			break
		if _board.offer(epoch, actor, serial, slot, item.generation, priority, view.tick, ttl) != "queued":
			break
		peer.live = {"display": display, "serial": serial, "slot": slot, "generation": item.generation,
				"tick": view.tick, "award": null, "running": false}
		return true
	peer.stream.invalidate()
	return false


func resolve(tick: Variant) -> int:
	if _inside or not advance(tick):
		return -1
	var count := _board.resolve(epoch, tick)
	if count < 0:
		return count
	for actor in _peers:
		var peer: Dictionary = _peers[actor]
		var r: Variant = peer.live
		if r == null or r.award != null:
			continue
		r.award = _board.lease_for(epoch, actor, r.serial, tick)
		if r.award == null:
			_drop(actor, peer, true)
	return count


func confirm(actor: Variant, shown: Dictionary, view: Dictionary, guard: Callable) -> bool:
	return _step(actor, shown, view, guard, Callable(), false)


func settle(actor: Variant, shown: Dictionary, view: Dictionary, guard: Callable, apply_and_verify: Callable) -> bool:
	return _step(actor, shown, view, guard, apply_and_verify, true)


func _active(actor: int, peer: Dictionary, r: Dictionary, tick: int) -> bool:
	return not _closed and is_same(peer.live, r) and _same(r.display, peer.stream.current()) and \
			_board.matches(r.award, actor, r.serial, r.slot, r.generation, tick)


func _check(cmd: Dictionary, actor: int, peer: Dictionary, r: Dictionary, tick: int, guard: Callable) -> Variant:
	if not _active(actor, peer, r, tick) or cmd.actor != peer.name or cmd.target != r.display.target or \
			cmd.generation != r.generation or cmd.verb != r.display.verb:
		return "stale_claim"
	var answer: Variant = guard.call(cmd)
	if not _active(actor, peer, r, tick):
		return "stale_claim"
	return answer if answer is String and (answer == "" or Rules.valid_id(answer, 64)) else "unavailable"


func _apply(cmd: Dictionary, actor: int, peer: Dictionary, r: Dictionary, tick: int, effect: Callable) -> bool:
	if not _active(actor, peer, r, tick) or not _board.spend(r.award, actor, r.serial, r.slot, r.generation, tick):
		return false
	var verified: Variant = effect.call(cmd)
	return verified is bool and verified


func _step(actor: Variant, shown: Dictionary, view: Dictionary, guard: Callable, effect: Callable, settling: bool) -> bool:
	var peer: Variant = _lookup(actor)
	if _inside or peer == null or peer.live == null:
		return false
	var r: Dictionary = peer.live
	if not _same(shown, r.display) or r.award == null or r.running != settling:
		return false
	if not _same(r.display, peer.stream.current()) or not _live(peer, view) or not guard.is_valid() or \
			(settling and not effect.is_valid()) or not _active(actor, peer, r, view.tick):
		_drop(actor, peer, true)
		return false
	_inside = true
	var check := _check.bind(actor, peer, r, view.tick, guard)
	var ok: bool
	if settling:
		ok = peer.stream.settle(r.display.token, view, check, _apply.bind(actor, peer, r, view.tick, effect))
	else:
		ok = peer.stream.confirm(r.display.token, view, check)
		if ok:
			r.running = true
	_inside = false
	if ok and (_closed or not is_same(peer.live, r)):
		ok = false
	if is_same(peer.live, r) and (settling or not ok):
		_drop(actor, peer, not ok)
	return ok


func dispose() -> void:
	if _closed:
		return
	_closed = true
	for actor in _peers:
		var peer: Dictionary = _peers[actor]
		_drop(actor, peer, false)
		peer.input._detach()
