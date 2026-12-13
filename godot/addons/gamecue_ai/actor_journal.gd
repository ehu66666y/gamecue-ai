extends RefCounted
## Public, witnessed facts only. Save IDs, never model output, transcripts or live handles.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const LIMIT := 9007199254740991
var _actor := ""
var _world := ""
var _allowed: Array = []
var _capacity := 0
var _events: Array = []
var _last := 0
var _revision := 0


static func _integer(x: Variant) -> bool:
	return (x is int or x is float) and is_finite(x) and x>=0 and x<=LIMIT and int(x)==x


func configure(actor: String, world: String, allowed: Array, capacity := 32) -> bool:
	if not Rules.valid_id(actor,64) or not Rules.valid_id(world,64) or capacity<0 or capacity>32 or allowed.size()>256:
		return false
	for id in allowed:
		if not Rules.valid_id(id,64) or allowed.count(id)!=1:
			return false
	_actor = actor
	_world = world
	_allowed = allowed.duplicate()
	_capacity = capacity
	_events.clear()
	_last = 0
	_revision += 1
	return true


## Host supplies a monotonic event number within the save, and the public fact ID.
func witness(sequence: int, tick: int, fact: String, observable: bool) -> bool:
	if not observable or not _capacity or fact not in _allowed or sequence<=_last or not _integer(sequence) or not _integer(tick):
		return false
	if not _events.is_empty() and tick < _events.back().tick:
		return false
	_last = sequence
	_events.append({"seq":sequence, "tick":tick, "fact":fact})
	if _events.size()>_capacity:
		_events.pop_front()
	_revision += 1
	return true


func snapshot() -> Dictionary:
	return {"version":1,"actor":_actor,"world":_world,"events":_events.duplicate(true)}


func restore(data: Dictionary, now: int) -> bool:
	if not _integer(now) or data.size()!=4 or data.get("version")!=1 or data.get("actor")!=_actor or data.get("world")!=_world:
		return false
	if not data.get("events") is Array or data.events.size()>_capacity:
		return false
	var fresh: RefCounted = get_script().new()
	if not fresh.configure(_actor,_world,_allowed,_capacity):
		return false
	for row in data.events:
		if not row is Dictionary or row.size()!=3 or not _integer(row.get("seq")) or not _integer(row.get("tick")):
			return false
		if not row.get("fact") is String or row.tick>now or not fresh.witness(int(row.seq),int(row.tick),row.fact,true):
			return false
	_events = fresh._events
	_last = fresh._last
	_revision += 1
	return true


func recent(now: int, permitted: Array, max_age := LIMIT) -> Array:
	var result := []
	if not _integer(now) or not _integer(max_age):
		return result
	for i in range(_events.size()-1,-1,-1):
		var row: Dictionary = _events[i]
		if row.fact in permitted and row.tick<=now and now-row.tick<=max_age:
			result.append(row.duplicate())
	return result


## A provider can choose only among filtered, localized facts from the game.
## Pass a fresh permissions callback. Recheck after the worker returns.
func search(text: String, now: int, max_age: int, permitted: Callable, labels: Dictionary, client: Node) -> Dictionary:
	if not Rules.plain(text,256) or not permitted.is_valid() or client == null:
		return {}
	var revision := _revision
	var visible: Variant = permitted.call()
	if not visible is Array:
		return {}
	var recent_rows := recent(now,visible,max_age)
	var choices := []
	var ids := []
	for row in recent_rows:
		if row.fact not in ids and Rules.plain(labels.get(row.fact),128):
			choices.append({"id":row.fact, "label":labels[row.fact]})
			ids.append(row.fact)
	if choices.is_empty():
		return {}
	var answer: Dictionary = await client.search({"id":"memory","entries":choices,"input":text,"limit":1},"intent")
	if revision!=_revision or not permitted.is_valid() or answer.get("source")!="model" or answer.get("reason")!="ok":
		return {}
	var matches: Variant = answer.get("matches")
	if not matches is Array or matches.size()!=1 or matches[0] not in ids:
		return {}
	visible = permitted.call()
	if visible is Array and matches[0] in visible:
		for row in recent_rows:
			if row.fact==matches[0]:
				return row
	return {}
