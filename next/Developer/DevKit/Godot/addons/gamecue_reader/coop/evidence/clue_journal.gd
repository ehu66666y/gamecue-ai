extends RefCounted
## One actor, on the game thread. The host chooses what is safe to record and share.
## Only a fresh, permitted observation in the engine can supply an interaction target.

const SIGHT := 1
const SOUND := 2
const HINT := 3
const NORTH := 1
const EAST := 2
const SOUTH := 3
const WEST := 4
const CAPACITY := 16
const MAX_ACTORS := 256
const MAX_TTL := 3600
const SCHEMA := 1
const _MAX_INT := 0x7fffffff
const _MAGIC := 0x454a4347 # GCJE, little endian
const _HEADER := 40
const _PEER_SIZE := 8
const _ROW_SIZE := 36
const _DIGEST := 4
const MAX_SAVED_BYTES := _HEADER + (MAX_ACTORS - 1) * _PEER_SIZE + CAPACITY * _ROW_SIZE + _DIGEST
const _FIELDS := ["sequence", "source_actor", "source_sequence", "origin", "direction",
	"category", "observed_tick", "received_tick", "expires_tick"]


## Make a new shared instance for each live room, including on reload.
class Session:
	var _slot := 0

	func _init(slot: Variant) -> void:
		if slot is int and slot > 0 and slot <= 0x7fffffff:
			_slot = slot


var _session: Session
var _world := 0
var _actor := 0
var _revision := 0
var _slot := 0
var _clock := -1
var _latest := 0
var _ring := []
# Last accepted sequence per sender survives expiry, eviction and reload.
var _heard := PackedInt32Array()
var valid: bool:
	get:
		return _session != null and _session._slot == _slot


func _init(world: Variant, actor: Variant, revision: Variant, session: Variant) -> void:
	if not session is Session or not _in_bounds(session._slot, 1, _MAX_INT) \
			or not _in_bounds(world, 1, _MAX_INT) or not _in_bounds(actor, 1, MAX_ACTORS) \
			or not _in_bounds(revision, 0, _MAX_INT):
		return
	_session = session
	_slot = session._slot
	_world = world
	_actor = actor
	_revision = revision
	_ring.resize(CAPACITY)
	_heard.resize(MAX_ACTORS + 1)


static func _in_bounds(value: Variant, low: int, high: int) -> bool:
	return value is int and value >= low and value <= high


static func _allowed(direction: Variant, category: Variant) -> bool:
	return _in_bounds(direction, NORTH, WEST) and _in_bounds(category, 0, 15)


func _advance(tick: Variant) -> bool:
	if not valid or not _in_bounds(tick, 0, _MAX_INT) or tick < _clock:
		return false
	_clock = tick
	return true


func _append(peer: int, source_seq: int, origin: int, direction: int, category: int,
		observed: int, expires: int) -> int:
	_latest += 1
	var row := {"sequence": _latest, "source_actor": peer, "source_sequence": source_seq,
		"origin": origin, "direction": direction, "category": category,
		"observed_tick": observed, "received_tick": _clock, "expires_tick": expires}
	row.make_read_only()
	_ring[(_latest - 1) % CAPACITY] = row
	return _latest


## Record a new host observation. Returns its journal sequence, or zero on failure.
func observe(tick: Variant, ttl: Variant, origin: Variant, direction: Variant, category: Variant = 0) -> int:
	if not _in_bounds(origin, SIGHT, SOUND) or not _allowed(direction, category) \
			or not _in_bounds(ttl, 1, MAX_TTL) or not _in_bounds(tick, 0, _MAX_INT - ttl) \
			or _latest == _MAX_INT or not _advance(tick):
		return 0
	return _append(_actor, _latest + 1, origin, direction, category, tick, tick + ttl)


## One host-selected sight only. No forwarding and no new lifetime for a hint.
func hear_from(sender: Variant, source_sequence: Variant, tick: Variant) -> int:
	if not sender is RefCounted or not is_instance_valid(sender) \
			or not is_same(sender.get_script(), get_script()) or not sender.valid \
			or not is_same(_session, sender._session) or _world != sender._world \
			or _revision != sender._revision or _actor == sender._actor \
			or not _in_bounds(source_sequence, 1, _MAX_INT) or _latest == _MAX_INT \
			or not _in_bounds(tick, 0, _MAX_INT) or tick < sender._clock \
			or not _advance(tick) or source_sequence <= _heard[sender._actor]:
		return 0
	var source: Variant = sender._ring[(source_sequence - 1) % CAPACITY]
	if source == null or source.sequence != source_sequence or source.origin != SIGHT \
			or tick >= source.expires_tick:
		return 0
	_heard[sender._actor] = source_sequence
	return _append(sender._actor, source_sequence, HINT, source.direction,
		source.category, source.observed_tick, source.expires_tick)


## Oldest first. Gaps from expired events keep their position in the last 16 sequences.
func read(tick: Variant) -> Array:
	var result := []
	if not _advance(tick):
		return result
	for i in range(maxi(0, _latest - CAPACITY), _latest):
		var row: Variant = _ring[i % CAPACITY]
		if row != null and row.expires_tick > tick:
			var copy: Dictionary = row.duplicate()
			copy["age"] = tick - row.observed_tick
			result.append(copy)
	return result


# FNV-1a detects accidental corruption. Authenticate untrusted saves in the host.
static func _checksum(data: PackedByteArray) -> int:
	var hash_value := 2166136261
	for i in data.size() - _DIGEST:
		hash_value = ((hash_value ^ data[i]) * 16777619) & 0xffffffff
	return hash_value


func save(tick: Variant) -> PackedByteArray:
	var data := PackedByteArray()
	if not _advance(tick):
		return data
	var rows := read(tick)
	var peers := 0
	for mark in _heard:
		if mark > 0:
			peers += 1
	data.resize(_HEADER + peers * _PEER_SIZE + rows.size() * _ROW_SIZE + _DIGEST)
	var p := 0
	for value in [_MAGIC, SCHEMA, _slot, _world, _actor, _revision, tick, _latest, peers, rows.size()]:
		data.encode_s32(p, value)
		p += 4
	for peer in range(1, MAX_ACTORS + 1):
		if _heard[peer] == 0:
			continue
		data.encode_s32(p, peer)
		data.encode_s32(p + 4, _heard[peer])
		p += _PEER_SIZE
	for row in rows:
		for field in _FIELDS:
			data.encode_s32(p, row[field])
			p += 4
	data.encode_u32(p, _checksum(data))
	return data


## Atomic and single use. Restore into a fresh journal at or after the checkpoint tick.
func restore(data: Variant, tick: Variant) -> bool:
	if not valid or _clock >= 0 or not _in_bounds(tick, 0, _MAX_INT) \
			or not data is PackedByteArray or data.size() < _HEADER + _DIGEST \
			or data.size() > MAX_SAVED_BYTES:
		return false
	if data.decode_u32(data.size() - _DIGEST) != _checksum(data):
		return false
	var p := 0
	for value in [_MAGIC, SCHEMA, _slot, _world, _actor, _revision]:
		if data.decode_s32(p) != value:
			return false
		p += 4
	var saved: int = data.decode_s32(24)
	var last: int = data.decode_s32(28)
	var peers: int = data.decode_s32(32)
	var count: int = data.decode_s32(36)
	if saved < 0 or saved > tick or last < 0 or peers < 0 or peers >= MAX_ACTORS or peers > last \
			or count < 0 or count > CAPACITY or count > last \
			or data.size() != _HEADER + peers * _PEER_SIZE + count * _ROW_SIZE + _DIGEST:
		return false

	var marks := PackedInt32Array()
	marks.resize(MAX_ACTORS + 1)
	var previous_peer := 0
	p = _HEADER
	for i in peers:
		var peer: int = data.decode_s32(p)
		var mark: int = data.decode_s32(p + 4)
		if peer <= previous_peer or peer > MAX_ACTORS or peer == _actor or mark <= 0:
			return false
		marks[peer] = mark
		previous_peer = peer
		p += _PEER_SIZE

	var entries := []
	entries.resize(CAPACITY)
	var previous := maxi(0, last - CAPACITY)
	var received := 0
	for i in count:
		var row := {}
		for field in _FIELDS:
			row[field] = data.decode_s32(p)
			p += 4
		if row.sequence <= previous or row.sequence > last or row.received_tick < received \
				or row.received_tick > saved or row.observed_tick < 0 or row.observed_tick > row.received_tick \
				or row.expires_tick <= saved or row.expires_tick - row.observed_tick > MAX_TTL \
				or not _allowed(row.direction, row.category) or not _in_bounds(row.source_actor, 1, MAX_ACTORS) \
				or (received == saved and row.sequence - previous > 1):
			return false
		if row.origin != HINT and ((row.origin != SIGHT and row.origin != SOUND) \
				or row.source_actor != _actor or row.source_sequence != row.sequence \
				or row.received_tick != row.observed_tick):
			return false
		row.make_read_only()
		entries[(row.sequence - 1) % CAPACITY] = row
		previous = row.sequence
		received = row.received_tick
	if (received == saved and previous != last) or not _check_hints(entries, marks, last, peers):
		return false
	_ring = entries
	_heard = marks
	_latest = last
	_clock = tick
	return true


# A mark newer than the last visible hint needs a later, expired sequence.
static func _check_hints(entries: Array, marks: PackedInt32Array, last: int, peers: int) -> bool:
	var next := PackedInt32Array()
	next.resize(MAX_ACTORS + 1)
	var first := maxi(0, last - CAPACITY)
	var gaps := 0
	for i in range(last - 1, first - 1, -1):
		var row: Variant = entries[i % CAPACITY]
		if row == null:
			gaps += 1
			continue
		if row.origin != HINT:
			continue
		var peer: int = row.source_actor
		if row.source_sequence <= 0 or row.source_sequence > marks[peer]:
			return false
		if next[peer] == 0:
			peers -= 1
			if row.source_sequence < marks[peer]:
				gaps -= 1
				if gaps < 0:
					return false
		else:
			var later: Dictionary = entries[(next[peer] - 1) % CAPACITY]
			if row.source_sequence >= later.source_sequence or row.observed_tick > later.observed_tick:
				return false
		next[peer] = row.sequence
	return peers <= first + gaps
