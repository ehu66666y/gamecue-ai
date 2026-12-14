extends SceneTree

const J := preload("res://evidence/clue_journal.gd")
const LIMIT := 0x7fffffff
var _failed := false


func _actor(number: int, room: Variant) -> J:
	return J.new(42, number, 7, room)


func _fresh() -> J:
	return _actor(2, J.Session.new(17))


func _check(result: bool, label: String) -> void:
	if not result and not _failed:
		_failed = true
		push_error(label)


func _fold(data: PackedByteArray, value := 2166136261) -> int:
	for octet in data:
		value = ((value ^ octet) * 16777619) & 0xffffffff
	return value


func _scope() -> void:
	var room := J.Session.new(17)
	var a := _actor(1, room)
	var b := _actor(2, room)
	for bad in [J.new(0, 1, 7, room), J.new(42, 1, -1, room), _actor(0, room),
			_actor(257, room), _actor(1, null), _actor(1, J.Session.new(0))]:
		_check(not bad.valid and bad.observe(1, 2, J.SIGHT, J.EAST) == 0 and bad.save(1).is_empty(), "scope")
	for bad in [null, true, false, 1.0, "1", {"id": 1}, [], PackedByteArray(), INF, NAN, LIMIT + 1]:
		_check(not J.new(bad, 1, 7, room).valid and not J.new(42, bad, 7, room).valid \
			and not J.new(42, 1, bad, room).valid and not _actor(1, J.Session.new(bad)).valid \
			and a.observe(bad, 1, J.SIGHT, J.EAST) == 0 and a.observe(1, bad, J.SIGHT, J.EAST) == 0 \
			and a.observe(1, 1, bad, J.EAST) == 0 and a.observe(1, 1, J.SIGHT, bad) == 0 \
			and a.observe(1, 1, J.SIGHT, J.EAST, bad) == 0 and b.hear_from(bad, 1, 1) == 0 \
			and b.hear_from(a, bad, 1) == 0 and b.hear_from(a, 1, bad) == 0, "strict values")
	_check(a.observe(-1, 1, J.SIGHT, J.NORTH) == 0 and a.observe(0, 0, J.SIGHT, J.EAST) == 0 \
		and a.observe(0, 3601, J.SIGHT, J.SOUTH) == 0 and a.observe(LIMIT, 1, J.SIGHT, J.WEST) == 0 \
		and a.observe(0, 1, J.HINT, J.EAST) == 0 and a.observe(0, 1, 0, J.EAST) == 0 \
		and a.observe(0, 1, J.SIGHT, 0) == 0 and a.observe(0, 1, J.SIGHT, 5) == 0 \
		and a.observe(0, 1, J.SOUND, J.NORTH, -1) == 0 and a.observe(0, 1, J.SOUND, J.NORTH, 16) == 0,
		"invalid observation")
	_check(a.observe(10, 4, J.SIGHT, J.SOUTH, 11) == 1 and b.read(9).is_empty(), "private sight")
	for peer in [a, _actor(1, room), J.new(43, 2, 7, room), J.new(42, 2, 8, room),
			_actor(2, J.Session.new(18)), _fresh()]:
		_check(peer.hear_from(a, 1, 10) == 0, "foreign live peer")
	_check(b.hear_from(RefCounted.new(), 1, 9) == 0 and b.hear_from(a, 1, 9) == 0 \
		and b.observe(9, 7, J.SOUND, J.WEST) == 1 and a.hear_from(b, 1, 10) == 0, "sound and future")
	_check(b.hear_from(a, 1, 11) == 2 and b.hear_from(a, 1, 12) == 0, "only once")
	var c := _actor(3, room)
	_check(c.hear_from(b, 2, 12) == 0 and c.read(12).is_empty(), "no second hop")
	var rows := b.read(13)
	var clue: Dictionary = rows[1]
	_check(rows.size() == 2 and rows[0].origin == J.SOUND and rows[0].category == 0 \
		and clue.sequence == 2 and clue.origin == J.HINT and clue.direction == J.SOUTH and clue.category == 11 \
		and clue.source_actor == 1 and clue.source_sequence == 1 and clue.observed_tick == 10 \
		and clue.received_tick == 11 and clue.expires_tick == 14 and clue.age == 3, "provenance and age")
	clue.category = 0
	clue["id"] = "forged"
	rows.clear()
	_check(b.read(13)[1].category == 11 and b.read(13)[1].size() == 10 and b.read(14).size() == 1 \
		and b.read(13).is_empty() and b.save(13).is_empty() and b.observe(13, 5, J.SOUND, J.EAST) == 0,
		"copies and rollback")
	_check(c.hear_from(a, 1, 14) == 0 and c.hear_from(a, 1, 13) == 0, "no revival")


func _eviction() -> void:
	var room := J.Session.new(17)
	var a := _actor(1, room)
	var b := _actor(2, room)
	for i in 3:
		a.observe(0, 100, J.SIGHT, J.NORTH)
	_check(b.hear_from(a, 2, 0) == 1 and b.hear_from(a, 1, 0) == 0, "out of order")
	for i in J.CAPACITY:
		b.observe(1, 2, J.SOUND, J.WEST)
	_check(b.read(1).size() == J.CAPACITY and b.read(1)[0].sequence == 2 \
		and b.hear_from(a, 2, 1) == 0 and b.read(3).is_empty(), "evicted hint")
	var left := a.save(3)
	var right := b.save(3)
	room = J.Session.new(17)
	var source := _actor(1, room)
	var listener := _actor(2, room)
	_check(source.restore(left, 4) and listener.restore(right, 4) and listener.hear_from(a, 3, 4) == 0 \
		and listener.hear_from(source, 2, 4) == 0 and listener.hear_from(source, 1, 4) == 0 \
		and listener.hear_from(source, 3, 4) == 18, "old session and loaded high water")
	for i in J.CAPACITY:
		source.observe(4, 100, J.SIGHT, J.EAST)
	_check(_actor(3, room).hear_from(source, 3, 4) == 0, "evicted sight")


# Live sequences 1, 2, 5, 6. A newer hint from actor 1 has already expired.
func _fixture() -> J:
	var room := J.Session.new(17)
	var a := _actor(1, room)
	var b := _actor(2, room)
	var c := _actor(3, room)
	a.observe(3, 30, J.SIGHT, J.NORTH, 5)
	b.observe(4, 20, J.SOUND, J.WEST)
	c.observe(4, 17, J.SIGHT, J.EAST, 15)
	b.hear_from(a, 1, 5)
	b.observe(6, 1, J.SIGHT, J.SOUTH)
	a.observe(6, 2, J.SIGHT, J.EAST, 7)
	b.hear_from(a, 2, 6)
	b.hear_from(c, 1, 8)
	b.observe(9, 50, J.SIGHT, J.SOUTH, 2)
	return b


func _replay(uninterrupted: J, data: PackedByteArray) -> void:
	var loaded := _fresh()
	_check(loaded.restore(data, 9) and data == loaded.save(9), "canonical replay")
	var rows := loaded.read(9)
	_check(rows.size() == 4 and rows[1].age == 6 and rows[2].sequence == 5 \
		and rows[2].source_actor == 3 and rows[2].age == 5, "restored age and holes")
	for tick in range(10, 27):
		var expected := uninterrupted.observe(tick, 50, J.SOUND, J.SOUTH)
		_check(loaded.observe(tick, 50, J.SOUND, J.SOUTH) == expected \
			and loaded.save(tick) == uninterrupted.save(tick), "same eviction after replay")
	var late := _fresh()
	_check(late.restore(data, 33) and late.read(33).size() == 1 and late.read(33)[0].age == 24 \
		and late.read(59).is_empty(), "aged through load")


# Recompute the checksum to exercise semantic validation independently.
func _change(data: PackedByteArray, offset: int, value: int) -> PackedByteArray:
	var copy := data.duplicate()
	copy.encode_s32(offset, value)
	copy.encode_u32(copy.size() - 4, _fold(copy.slice(0, copy.size() - 4)))
	return copy


func _reject_bad_saves(data: PackedByteArray) -> void:
	var room := J.Session.new(17)
	for foreign in [J.new(43, 2, 7, room), _actor(3, room), J.new(42, 2, 8, room),
			_actor(2, J.Session.new(19))]:
		_check(not foreign.restore(data, 9), "foreign save")
	var probe := _fresh()
	var oversized := PackedByteArray()
	oversized.resize(J.MAX_SAVED_BYTES + 1)
	_check(not probe.restore(null, 9) and not probe.restore([], 9) and not probe.restore(data, 8) \
		and not probe.restore(data, 9.0) and not probe.restore(oversized, 9), "bounds")
	for i in data.size():
		_check(not probe.restore(data.slice(0, i), 9), "truncation")
		for bit in 8:
			var copy := data.duplicate()
			copy[i] ^= 1 << bit
			_check(not probe.restore(copy, 9), "bit flip")
	for pair in [[0, 0], [4, 2], [24, -1], [28, 4], [32, 256], [36, LIMIT],
			[40, 2], [44, 0], [48, 1], [52, 2], [56, 0], [60, 3], [64, 2],
			[68, J.HINT], [72, 0], [76, 16], [80, -1], [84, 5], [88, 9],
			[92, 1], [96, 2], [100, 3], [104, J.SIGHT], [108, 5], [112, -1],
			[116, 6], [120, 3], [124, LIMIT], [128, 6], [132, 1], [140, 0],
			[156, 10], [168, 257], [176, 4], [188, -2147483648]]:
		_check(not probe.restore(_change(data, pair[0], pair[1]), 9), "invalid field at %s" % pair[0])
	var trailing := data.duplicate()
	trailing.resize(trailing.size() + 4)
	_check(not probe.restore(_change(trailing, 4, 1), 9), "trailing word")
	_check(probe.restore(data, 9) and not probe.restore(data, 10) and probe.save(9) == data,
		"atomic, single-use restore")


func _boundaries() -> void:
	var tick := LIMIT - J.MAX_TTL
	var room := J.Session.new(LIMIT)
	var b := J.new(LIMIT, 256, LIMIT, room)
	for i in range(1, 256):
		var a := J.new(LIMIT, i, LIMIT, room)
		var seq := a.observe(tick, J.MAX_TTL, J.SIGHT, J.EAST, 15)
		_check(b.hear_from(a, seq, tick) == i, "all senders")
	var data := b.save(tick)
	var loaded := J.new(LIMIT, 256, LIMIT, J.Session.new(LIMIT))
	_check(data.size() == J.MAX_SAVED_BYTES and data.size() == 2660 and loaded.restore(data, tick) \
		and loaded.read(LIMIT - 1)[0].age == 3599 and loaded.read(LIMIT).is_empty(), "maximum save and clock")
	var last := _fresh()
	_check(last.restore(_change(_fresh().save(1), 28, LIMIT - 1), 1) \
		and last.observe(1, 1, J.SIGHT, J.WEST) == LIMIT and last.observe(1, 1, J.SOUND, J.EAST) == 0 \
		and last.read(1)[0].sequence == LIMIT, "sequence never wraps")


func _group() -> Array:
	var room := J.Session.new(17)
	var group := []
	for i in 8:
		group.append(_actor(i + 1, room))
	return group


func _trace(reload: bool) -> int:
	var actors := _group()
	var value := 2166136261
	var deliveries := 0
	for t in 192:
		for i in 8:
			var kind := J.SOUND if (t + 3 * i) % 5 == 0 else J.SIGHT
			var seq: int = actors[i].observe(t, 1 + (t * 7 + i * 5) % 29, kind, 1 + (i + t) % 4, (3 * t + i) % 16)
			var receiver: J = actors[(i + 1 + t % 7) % 8]
			var delivered := receiver.hear_from(actors[i], seq, t) > 0
			_check(delivered == (kind == J.SIGHT) and receiver.hear_from(actors[i], seq, t) == 0, "delivery")
			if delivered:
				deliveries += 1
		if t % 9 != 0 and t != 191:
			continue
		var next := _group() if reload else actors
		for i in 8:
			var bytes: PackedByteArray = actors[i].save(t)
			value = _fold(bytes, value)
			if reload:
				_check(next[i].restore(bytes, t) and bytes == next[i].save(t), "checkpoint")
		actors = next
	_check(deliveries == 1229, "delivery count")
	return value


func _initialize() -> void:
	quit(1)
	_scope()
	_eviction()
	var b := _fixture()
	var data := b.save(9)
	_check(data.size() == 204 and _fold(data) == 2954588311, "fixture")
	var args := OS.get_cmdline_user_args()
	if args.size() > 1 or (args.size() == 1 and args[0].length() != data.size() * 2):
		push_error("peer hex")
		return
	var peer := data if args.is_empty() else args[0].hex_decode()
	_check(data == peer, "different peer bytes")
	_replay(b, peer)
	_reject_bad_saves(data)
	_boundaries()
	var trace := _trace(false)
	_check(trace == 3322346320 and _trace(true) == trace, "divergent replay")
	if _failed:
		return
	print("CLUE_SAVE ", data.hex_encode())
	print("CLUE_TRACE ", trace)
	print("CLUE_OK")
	quit(0)
