extends RefCounted
## Optional local reactions. Never use the direction as a target or permission.
const Journal := preload("res://addons/gamecue_reader/coop/evidence/clue_journal.gd")
const MAX_TICK := 0x7fffffff
var _journal: Journal
var _clock := -1
var _owner := RefCounted.new()
var _versions := []
var _sources := []
var _withdrawn := PackedInt32Array()


func _init(world: Variant, actor: Variant, revision: Variant, session: Variant) -> void:
	_journal = Journal.new(world,actor,revision,session)
	_versions.resize(16)
	_sources.resize(Journal.CAPACITY)
	_withdrawn.resize(Journal.CAPACITY)


func _advance(tick: Variant) -> bool:
	if not _journal.valid or not tick is int or tick < 0 or tick > MAX_TICK or tick < _clock:
		return false
	_clock = tick
	return true


func _record(seq: int, tick: int, source: RefCounted) -> int:
	if not seq:
		return 0
	var clues := _journal.read(tick)
	_versions[clues[-1].category] = RefCounted.new()
	_sources[(seq - 1) % Journal.CAPACITY] = source
	return seq


func observe(tick: Variant, ttl: Variant, origin: Variant, direction: Variant, category: Variant) -> int:
	if not _advance(tick):
		return 0
	return _record(_journal.observe(tick,ttl,origin,direction,category),tick,_owner)


func _peer(source: Variant) -> bool:
	if not source is RefCounted or not is_same(source.get_script(), get_script()):
		return false
	var peer: Journal = source._journal
	return peer.valid and is_same(_journal._session, peer._session) and _journal._world == peer._world \
			and _journal._actor != peer._actor and _journal._revision == peer._revision


func tell(source: Variant, seq: Variant, tick: Variant) -> int:
	# A misrouted or withdrawn report must not advance the receiver's clock.
	if not _peer(source) or not seq is int or seq <= 0 or seq > MAX_TICK or \
			not tick is int or tick < source._clock or \
			source._withdrawn[(seq-1)%Journal.CAPACITY] == seq or not _advance(tick):
		return 0
	return _record(_journal.hear_from(source._journal,seq,tick),tick,source._owner)


func retract(seq: Variant, tick: Variant) -> Dictionary:
	if not seq is int or seq <= 0 or seq > MAX_TICK or not _advance(tick):
		return {}
	var slot: int = (seq-1)%Journal.CAPACITY
	if _withdrawn[slot] == seq:
		return {}
	for row: Dictionary in _journal.read(tick):
		if row.sequence != seq:
			continue
		_withdrawn[slot] = seq
		_versions[row.category] = RefCounted.new()
		var message := {"source": _owner, "sequence": seq, "issued": tick}
		message.make_read_only()
		return message
	return {}


func notify_retraction(message: Variant, tick: Variant) -> bool:
	if not message is Dictionary or not message.is_read_only() or not message.get("source") is RefCounted or \
			not message.get("sequence") is int or not message.get("issued") is int or \
			not tick is int or tick < message.issued or not _advance(tick):
		return false
	for row: Dictionary in _journal.read(tick):
		if row.origin == Journal.HINT and row.source_sequence == message.sequence and \
				is_same(_sources[(row.sequence-1)%Journal.CAPACITY],message.source):
			return not retract(row.sequence,tick).is_empty()
	return false


func read(category: Variant, tick: Variant) -> Dictionary:
	if not category is int or category < 0 or category > 15 or not _advance(tick):
		return {}
	var best := {}
	var tied := false
	for row: Dictionary in _journal.read(tick):
		if row.category != category or _withdrawn[(row.sequence-1)%Journal.CAPACITY] == row.sequence:
			continue
		if best.is_empty() or row.observed_tick > best.observed_tick or \
				(row.observed_tick == best.observed_tick and row.origin < best.origin):
			best = row
			tied = false
		elif row.observed_tick == best.observed_tick and row.origin == best.origin and row.direction != best.direction:
			tied = true
	if best.is_empty():
		return {}
	var response := "listen" if best.origin == Journal.SOUND else "look"
	var suggestion := {"category": category, "owner": _versions[category],
		"evidence": 0 if tied else best.sequence, "response": "ask" if tied else response,
		"direction": 0 if tied else best.direction, "observed_at": 0 if tied else best.observed_tick,
		"received_at": 0 if tied else best.received_tick, "expires": 0 if tied else best.expires_tick}
	suggestion.make_read_only()
	return suggestion


func current(preview: Variant, tick: Variant) -> bool:
	if not preview is Dictionary or not preview.is_read_only() or not preview.get("category") is int or \
			preview.category < 0 or preview.category > 15 or not preview.get("evidence") is int or \
			preview.evidence <= 0 or not is_same(preview.get("owner"),_versions[preview.category]):
		return false
	var latest := read(preview.category,tick)
	return not latest.is_empty() and preview == latest
