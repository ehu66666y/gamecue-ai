extends "res://main.gd"
## Functional stress run, not a product benchmark. Rotate array order on every read.
const EVENTS := ["stable", "stop", "obstructed", "revoked", "replaced", "expired", "retake", "stable"]
const SIZES := [1, 8, 32, 64, 96, 128]
const REPEATS := 6
var catalogued := false
var rooms := {}
var rows := {}
var faults := 0


func rebuild(index: int) -> void:
	for actor in SEATS:
		var info: Dictionary = chimes[index].info.duplicate(true)
		# Each static station owns a distinct stable distance band.
		info.distance = 8 if actor == "io" else 9
		if catalogued:
			info = rooms[actor].prepare(info)
		if info.is_empty():
			faults += 1
		rows[actor][index] = info


func reset_station(count: int) -> void:
	layout(count)
	if not start_world(false):
		push_error("Failed to start station")
		quit(2)
	rooms.clear()
	rows.clear()
	for actor in SEATS:
		rooms[actor] = P.Catalog.new(count) if catalogued else null
		rows[actor] = []
		rows[actor].resize(count)
	for i in count:
		if i > 0 and i < count - 1:
			chimes[i].info.names = ["chime", "音铃"]
		rebuild(i)


func read_station(actor: String) -> Dictionary:
	clock += 1
	var station: Dictionary = listeners[actor]
	station.seq += 1
	var sensed := []
	var live := []
	var count := chimes.size()
	for i in count:
		var index := (i + clock * 17) % count
		var item: Dictionary = rows[actor][index]
		if clear_line(actor, chimes[index]):
			sensed.append(P.sight(item, 91, "front", rooms[actor]))
	for j in count:
		var index := (j + clock * 13) % count
		if permitted(actor, chimes[index]):
			live.append(rows[actor][index])
	var frame: Dictionary = station.eyes.sample(actor, 1, revision, clock, station.seq, sensed, live, rooms[actor])
	if not frame.get("valid", false):
		faults += 1
		return {}
	return {"actor": frame.actor, "revision": frame.revision, "items": frame.items}


func trial(index: int) -> void:
	var count := chimes.size()
	var kind: String = EVENTS[index % EVENTS.size()]
	var actor := "io" if kind == "obstructed" or index % 3 == 0 else "sol"
	var slot := 0 if count == 1 or kind == "obstructed" or index % 3 == 1 else count - 1
	var target := W if slot == 0 else E
	var utterance := local("Annotate willow", "记谱柳叶") if slot == 0 else local("Annotate iris", "记谱鸢尾")
	var stream = listeners[actor].stream
	var start := Time.get_ticks_usec()
	var frame := read_station(actor)
	var offer: Dictionary = stream.ask(utterance, frame, clock)
	var elapsed := Time.get_ticks_usec() - start
	var original_generation: int = chimes[slot].info.generation
	var initial := journal.size()
	var now := read_station(actor)
	var accepted: bool = stream.confirm(offer.get("token", ""), now, clock, guard.bind(actor))
	var recognized := true
	match kind:
		"stop":
			now = read_station(actor)
			var stopped: Dictionary = stream.ask(local("stop", "停"), now, clock)
			recognized = stopped.get("route") == "cancel"
		"obstructed":
			screen_down = true
			revision += 1
		"revoked":
			denied[actor] = target
			revision += 1
		"replaced":
			chimes[slot].info.generation += 1
			revision += 1
			rebuild(slot)
		"expired":
			clock += 13
		"retake":
			stream.invalidate()
	now = read_station(actor)
	var committed: bool = stream.settle(offer.get("token", ""), now, clock, guard.bind(actor), record.bind(actor))
	if screen_down or not denied.is_empty():
		screen_down = false
		denied.clear()
		revision += 1
	now = read_station(actor)
	var replayed: bool = stream.settle(offer.get("token", ""), now, clock, guard.bind(actor), record.bind(actor))
	var positive := kind == "stable"
	var delta := journal.size() - initial
	var verified: bool = delta == 0 if not positive else delta == 1 and journal.back() == [actor, target, original_generation]
	check("stress", faults == 0 and frame.get("items", []).size() == count and preview(offer, target) \
			and recognized and accepted and committed == positive and not replayed and verified,
			{"n": count, "cached": catalogued, "i": index, "event": kind, "actor": actor,
			"target": target, "generation": original_generation, "us": elapsed, "delta": delta,
			"accepted": accepted, "committed": committed, "replayed": replayed})


func run() -> void:
	for language in ["en", "zh-Hans"]:
		lang = language
		for count in SIZES:
			for cache in [false, true]:
				catalogued = cache
				reset_station(count)
				for i in EVENTS.size() * REPEATS:
					trial(i)
				await process_frame
	print("CHIME_TOTAL ", JSON.stringify({"checked": checked, "failed": failed, "sample_faults": faults}))
	quit(1 if failed else 0)
