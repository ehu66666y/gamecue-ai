extends RefCounted
## A host-owned board for a single simulation thread. Never hand it to a model.
## A lease is an opaque reference, valid only for this board and epoch.

const MAX_INT := 2147483647
var _epoch := 0
var _now := 0
var _resolved := false
var _states := PackedInt32Array()
var _turns := PackedInt32Array()
var _last_winner := PackedInt32Array()
var _bids: Array = []
var _holders := {}
var _winners := {}

var epoch: int:
	get: return _epoch
var now: int:
	get: return _now
var held: int:
	get: return _holders.size()
var actor_limit: int:
	get: return _bids.size() - 1
var slot_limit: int:
	get: return _states.size() - 1


static func _bounded(value: Variant, low: int, high := MAX_INT) -> bool:
	return value is int and value >= low and value <= high


func _init(initial_epoch: Variant, actors: Variant = 256, slots: Variant = 1024) -> void:
	if not _bounded(initial_epoch, 1) or not _bounded(actors, 1, 256) or not _bounded(slots, 1, 65536):
		return
	_epoch = initial_epoch
	_bids.resize(actors + 1)
	_turns.resize(actors + 1)
	_states.resize(slots + 1)
	_last_winner.resize(slots + 1)


func reset(next_epoch: Variant) -> bool:
	if _epoch == 0 or not _bounded(next_epoch, _epoch + 1):
		return false
	_bids.fill(null)
	_turns.fill(0)
	_states.fill(0)
	_last_winner.fill(0)
	_holders.clear()
	_winners.clear()
	_now = 0
	_epoch = next_epoch
	_resolved = false
	return true


func _drop(actor: int) -> void:
	if _bids[actor] != null:
		if _bids[actor].key != null:
			_holders.erase(_bids[actor].slot)
		_bids[actor] = null


## Expiry is exclusive. A missed barrier discards the entire pending round.
func advance(world: Variant, tick: Variant) -> bool:
	if _epoch == 0 or not is_same(world, _epoch) or not _bounded(tick, _now):
		return false
	if tick == _now:
		return true
	for actor in range(1, _bids.size()):
		var old: Variant = _bids[actor]
		if old != null and (old.key == null or tick >= old.until_tick):
			_drop(actor)
	_now = tick
	_resolved = false
	return true


## A value of +generation opens a slot. -generation blocks it until a
## newer, authoritative version, even if acknowledgement of the write was lost.
func publish(world: Variant, slot: Variant, generation: Variant, available: Variant, tick: Variant) -> bool:
	if not _bounded(slot, 1, slot_limit) or not _bounded(generation, 1) or not available is bool or not advance(world, tick):
		return false
	var old: int = _states[slot]
	if generation < absi(old) or (available and old == -generation):
		return false
	var next: int = generation if available else -generation
	if old == next:
		return true
	if _holders.has(slot):
		_drop(_holders[slot].actor)
	_states[slot] = next
	return true


## Host turn IDs increase per actor. Replacement revokes the old turn even if
## the new item is unavailable. Occupancy is checked only at resolve().
func offer(world: Variant, actor: Variant, turn: Variant, slot: Variant, generation: Variant,
		priority: Variant, tick: Variant, ttl: Variant) -> String:
	if not _bounded(actor, 1, actor_limit) or not _bounded(turn, 1) or not _bounded(tick, 0):
		return "invalid"
	if not is_same(world, _epoch) or turn <= _turns[actor] or not advance(world, tick):
		return "stale"
	_drop(actor)
	_turns[actor] = turn
	if not _bounded(slot, 1, slot_limit) or not _bounded(generation, 1) or not _bounded(priority, 0, 3) or \
			not _bounded(ttl, 1, 3600) or tick > MAX_INT - ttl:
		return "invalid"
	if _resolved:
		return "closed"
	if _states[slot] != generation:
		return "unavailable"
	_bids[actor] = {"actor": actor, "turn": turn, "slot": slot, "generation": generation,
			"priority": priority, "until_tick": tick + ttl, "key": null}
	return "queued"


func _rank(bid: Dictionary) -> int:
	return (bid.actor - _last_winner[bid.slot] + actor_limit - 1) % actor_limit


## Higher host priority wins. For equal priority, start after this slot's last winner.
func resolve(world: Variant, tick: Variant) -> int:
	if not advance(world, tick) or _resolved:
		return -1
	_resolved = true
	for actor in range(1, _bids.size()):
		var bid: Variant = _bids[actor]
		if bid == null or bid.key != null or _states[bid.slot] != bid.generation or _holders.has(bid.slot):
			continue
		var best: Variant = _winners.get(bid.slot)
		if best == null or bid.priority > best.priority or (bid.priority == best.priority and _rank(bid) < _rank(best)):
			_winners[bid.slot] = bid
	var count := _winners.size()
	for actor in range(1, _bids.size()):
		var bid: Variant = _bids[actor]
		if bid == null or bid.key != null:
			continue
		if not is_same(_winners.get(bid.slot), bid):
			_bids[actor] = null
			continue
		_last_winner[bid.slot] = actor
		bid.key = RefCounted.new()
		_holders[bid.slot] = bid
	_winners.clear()
	return count


## Stop needs no clock, active offer or queue space. Reject late older turns.
func withdraw(world: Variant, actor: Variant, through_turn: Variant) -> bool:
	if not is_same(world, _epoch) or not _bounded(actor, 1, actor_limit) or \
			not _bounded(through_turn, 1) or through_turn < _turns[actor]:
		return false
	_drop(actor)
	_turns[actor] = through_turn
	return true


func lease_for(world: Variant, actor: Variant, turn: Variant, tick: Variant) -> RefCounted:
	if not _bounded(actor, 1, actor_limit) or not _bounded(turn, 1) or \
			turn != _turns[actor] or not advance(world, tick):
		return null
	return null if _bids[actor] == null else _bids[actor].key


func matches(lease: Variant, actor: Variant, turn: Variant, slot: Variant, generation: Variant, tick: Variant) -> bool:
	if not lease is RefCounted or not _bounded(actor, 1, actor_limit):
		return false
	var bid: Variant = _bids[actor]
	return bid != null and is_same(bid.key, lease) and is_same(bid.turn, turn) and is_same(bid.slot, slot) and \
			is_same(bid.generation, generation) and advance(_epoch, tick) and tick < bid.until_tick


## Call inside the host's checked settlement, immediately before one mutation.
func spend(lease: Variant, actor: Variant, turn: Variant, slot: Variant, generation: Variant, tick: Variant) -> bool:
	if not matches(lease, actor, turn, slot, generation, tick):
		return false
	_states[slot] = -generation
	_drop(actor)
	return true
