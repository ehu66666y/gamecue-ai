extends SceneTree
## Discrete gallery model only. No physics world or renderer is queried.
const P := preload("res://addons/gamecue_ai/perception.gd")
const GROUP := 8
const STEPS := 24
var grid := []
var requests := []
var catalog: P.Catalog


func _describe(id: String, generation: int) -> Dictionary:
	return {"id": id, "generation": generation, "label": id, "verbs": ["inspect"],
		"tags": ["station"], "names": [], "distance": 0, "alignment": 0}


func _load_inputs() -> void:
	for i in 256:
		var stations := []
		stations.resize(256)
		grid.append(stations)
	for line in FileAccess.get_file_as_string("res://world.tsv").split("\n", false):
		var v := line.split("\t")
		var id := int(v[0])
		grid[id >> 8][id & 255] = [int(v[1]), _describe("s" + str(id), int(v[2]))]
	for line in FileAccess.get_file_as_string("res://requests.tsv").split("\n", false):
		var v := line.split("\t")
		requests.append({"step": int(v[0]), "actor": int(v[1]), "ring": int(v[2]),
			"start": int(v[3]), "width": int(v[4]), "shutter": int(v[5]), "denied": int(v[6]),
			"epoch": int(v[7]), "revision": int(v[8]), "tick": int(v[9]), "seq": int(v[10]),
			"id": "a" + v[1], "side": "right" if int(v[11]) else "left",
			"other": "left" if int(v[11]) else "right"})


func _prepare_world() -> void:
	# Keep sources alive only for the accounting pass. Remove the holder's own
	# bytes from the incremental cost, then report the replace-in-place delta.
	var base := OS.get_static_memory_usage()
	var originals := []
	originals.resize(65536)
	var index := 0
	for ring in grid:
		for station in ring:
			originals[index] = station[1]
			index += 1
	var holding := OS.get_static_memory_usage()
	var start := Time.get_ticks_usec()
	catalog = P.Catalog.new(index)
	for ring in grid:
		for station in ring:
			var row := catalog.prepare(station[1])
			if row.is_empty():
				push_error("Register failed")
				return
			station[1] = row
	var spent := Time.get_ticks_usec() - start
	var added := OS.get_static_memory_usage() - holding
	var drop := Time.get_ticks_usec()
	originals.clear()
	var release := Time.get_ticks_usec() - drop
	var retained := OS.get_static_memory_usage() - base
	print("CATALOG_SETUP ", JSON.stringify({"objects": index, "prepare_us": spent,
		"drop_sources_us": release, "extra_with_raw_bytes": added, "extra_without_raw_bytes": retained,
		"before_prepare_bytes": base, "peak_since_launch_bytes": OS.get_static_memory_peak_usage()}))


func _select(q: Dictionary) -> Dictionary:
	var arc := []
	var live := []
	var ring: Array = grid[q.ring]
	for slot in 256:
		var station: Array = ring[slot]
		var offset: int = (station[0] - q.start) & 255
		if offset >= q.width:
			continue
		arc.append(station[1])
		if (q.shutter & (1 << (offset >> 3))) == 0 and (q.denied & (1 << (slot & 7))) == 0:
			live.append(station[1])
	return {"q": q, "arc": arc, "live": live}


func _encode(j: Dictionary) -> void:
	var q: Dictionary = j.q
	var events := []
	# Include formerly visible sightings as adversarial input after a permission change.
	for item in j.arc:
		events.append(P.sight(item, 69 if q.step == 4 else 90, q.side, catalog))
	match q.step:
		1: events.append(P.sound(q.side, 34))
		2: events.append(P.sound(q.side, 74))
		3:
			events.append(P.sound(q.side, 80))
			events.append(P.proximity(q.other, 68))
		11:
			events.append(P.sound(q.side, 91))
			for i in 31:
				events.append(P.proximity(q.other, 60))
		13: events.append(P.proximity(q.side, 60))
		14: j.live[0] = _describe(j.live[0].id, j.live[0].generation + 1)
		15: events.append(P.sight(j.arc[0], 90, q.other, catalog))
		18: j.live.append(j.live[0])
	j.evidence = events


func _sense(j: Dictionary, states: Array, history: Array) -> void:
	var q: Dictionary = j.q
	var state: P = states[q.actor]
	if q.step == 21 and not state.reset(q.epoch):
		push_error("Epoch reset failed")
	var f := state.sample(q.id, q.epoch, q.revision, q.tick, q.seq, j.evidence, j.live, catalog)
	j.frame = f
	j.answer = P.for_signal(f)
	j.current = state.is_current(f, q.id, q.epoch, q.revision, q.tick, q.seq)
	var prior = history[q.actor]
	j.prior = prior != null and state.is_current(prior, prior.actor, prior.epoch,
		prior.revision, prior.tick, prior.sequence)
	if f.valid:
		history[q.actor] = f


func _record(j: Dictionary) -> String:
	var f: Dictionary = j.frame
	var answer: Dictionary = j.answer
	var bits := PackedByteArray()
	bits.resize(32)
	var wrong := 0
	for item in f.items:
		var slot := int(item.id.substr(1)) & 255
		var bit := 1 << (slot & 7)
		var expected: Dictionary = grid[j.q.ring][slot][1]
		if item.id != expected.id or item.generation != expected.generation or (bits[slot >> 3] & bit):
			wrong += 1
		bits[slot >> 3] |= bit
	var leaks: int = answer.items.size() + answer.memory_count
	for cue in f.cues + answer.cues:
		if cue.size() != 3 or cue.has("item") or cue.kind == "sight":
			leaks += 1
	var mask := "-" if f.items.is_empty() else bits.hex_encode()
	return "\t".join([j.q.step, j.q.actor, j.arc.size(), j.live.size(), j.evidence.size(),
		int(f.valid), int(j.current), int(j.prior), f.items.size(), mask, wrong, f.next, f.reason,
		f.direction, f.confidence, f.age, f.memory_count, f.cues.size(), int(answer.valid),
		answer.next, answer.direction, answer.confidence, leaks])


func _pass(groups: int, actors: FileAccess, batches: FileAccess) -> void:
	var states := []
	var history := []
	for actor in groups * GROUP:
		states.append(P.new("a" + str(actor), 1, 12, 8))
		history.append(null)
	var jobs := []
	jobs.resize(GROUP)
	for start in range(0, groups * GROUP * STEPS, GROUP):
		var t0 := Time.get_ticks_usec()
		for i in GROUP:
			jobs[i] = _select(requests[start + i])
		var t1 := Time.get_ticks_usec()
		for j in jobs:
			_encode(j)
		var t2 := Time.get_ticks_usec()
		for j in jobs:
			_sense(j, states, history)
		var t3 := Time.get_ticks_usec()
		for j in jobs:
			var line := _record(j)
			if actors:
				actors.store_line(line)
		if batches:
			batches.store_line("\t".join([jobs[0].q.step, jobs[0].q.actor, GROUP,
				t1 - t0, t2 - t1, t3 - t2, t3 - t0]))


func _initialize() -> void:
	var start := Time.get_ticks_usec()
	_load_inputs()
	print("INDEX_US ", Time.get_ticks_usec() - start)
	if "--catalog" in OS.get_cmdline_user_args():
		_prepare_world()
	_pass(int(OS.get_cmdline_user_args()[0]), null, null)
	var actors := FileAccess.open("res://actors.tsv", FileAccess.WRITE)
	var batches := FileAccess.open("res://batches.tsv", FileAccess.WRITE)
	_pass(requests.size() / (GROUP * STEPS), actors, batches)
	actors.close()
	batches.close()
	var v := Engine.get_version_info()
	print("SENSES08_OK %d 1000000 %d.%d.%d" % [64 if OS.has_feature("64") else 32,
		v.major, v.minor, v.patch])
	quit(0)
