extends SceneTree
## Local host rows and fresh sight evidence. No scene renderer or physics queries.

const Budget := preload("res://observation_budget.gd")
const Perception := preload("res://addons/gamecue_ai/perception.gd")
const ARMS := ["all", "dirty", "bounded"]
var _index := PackedInt32Array()
var _actors: int
var _arm: String
var _budget: Budget
var _names: Array[String] = []
var _observers: Array[Perception] = []
var _frames: Array[Dictionary] = []
var _versions := PackedInt32Array()
var _edited := PackedByteArray()
var _revisions := PackedInt32Array()
var _active := PackedByteArray()
var _last := PackedInt32Array()
var _order := PackedInt32Array()
var _queued_at := PackedInt32Array()
var _look_micros := PackedInt64Array()
var _tick: int
var _count: int
var _bad: int


static func _cell(actor: int) -> int:
	return 37 + 127 * ((actor - 1) >> 2)


static func _mix(value: int, part: int) -> int:
	return (value * 65537 + part + 1) % 2147483647


func _setup(n: int, mode: String) -> void:
	_actors = n
	_arm = mode
	_budget = Budget.new(1, n, 64, 8)
	_names.resize(n + 1)
	_observers.resize(n + 1)
	_frames.resize(n + 1)
	_versions.resize(n >> 2)
	_versions.fill(0)
	_edited.resize(n >> 2)
	_revisions.resize(n + 1)
	_active.resize(n + 1)
	_last.resize(n + 1)
	_order.resize(n)
	_queued_at.resize(n + 1)
	_look_micros.resize(n + 1)
	for a in range(1, n + 1):
		_names[a] = "a" + str(a)
		_observers[a] = Perception.new(_names[a], 1)
		_frames[a] = {}
		_active[a] = 1
		_last[a] = -1
		_revisions[a] = 1
		if _arm == "bounded" and not _budget.bind(1, a, 1, 1):
			push_error("initial context")


func _dispatch(job: RefCounted) -> void:
	var a: int = job.actor
	if job.epoch != 1 or not _active[a] or job.generation != 1 or job.revision != _revisions[a] \
			or job.scope != _cell(a) or job.expires <= _tick or job.expires != job.queued_at + 6 or job.cost != 1:
		_bad += 1
	_observe(a, job.queued_at)


func _observe(a: int, queued: int) -> void:
	var start := Time.get_ticks_usec()
	var cell := _cell(a)
	var v := _versions[(a - 1) >> 2]
	var allowed := []
	var pulses := []
	for j in 8:
		var id := _index[cell * 8 + j]
		if ((j - a - 3 * v) & 7) >= 6 or ((j + a + v) & 3) == 0 or (j + 2 * a + v) % 5 == 0:
			continue
		var item := {"id": "s" + str(id), "generation": v, "label": "crate", "verbs": ["inspect"],
			"tags": ["station"], "names": [], "distance": 0, "alignment": 0}
		allowed.append(item)
		pulses.append(Perception.sight(item, 90, "front"))
	_frames[a] = _observers[a].sample(_names[a], 1, _revisions[a], _tick, _tick + 1, pulses, allowed)
	_look_micros[a] = Time.get_ticks_usec() - start
	_queued_at[a] = queued
	_last[a] = _tick
	_order[_count] = a
	_count += 1


func _run(ticks: int, output: FileAccess) -> void:
	for t in ticks:
		_tick = t
		_bad = 0
		_count = 0
		var cycle := t >> 5
		var phase := t & 31
		var report := {"units": 0, "expired": 0}
		var start := Time.get_ticks_usec()
		for g in _versions.size():
			_edited[g] = int(phase == 0 or phase == 8 + ((5 * g + 3 * cycle) & 15))
			if _edited[g]:
				_versions[g] += 1
		var offset := (cycle * (_actors >> 2) + 11 * phase) % _actors
		for i in _actors:
			var a := 1 + (offset + i) % _actors
			var dirty := _edited[(a - 1) >> 2]
			if phase == 1 and ((a - 1 + 5 * cycle) & 15) == 7:
				_active[a] = 0
				_last[a] = -1
				if _arm == "bounded" and not _budget.stop(1, a, 1, _revisions[a]):
					_bad += 1
			if dirty and not _active[a]:
				_active[a] = 1
				_revisions[a] += 1
				if _arm == "bounded" and not _budget.bind(1, a, 1, _revisions[a]):
					_bad += 1
			if not _active[a] or (_arm != "all" and not dirty):
				continue
			if _arm != "bounded":
				_observe(a, t)
			else:
				var result := _budget.offer(1, a, 1, _revisions[a], _cell(a), t, t + 6)
				if result == "full":
					continue
				var urgent := ((a - 1 + cycle) & 3) == 0
				if result != "queued" or _budget.offer(1, a, 1, _revisions[a], _cell(a), t, t + 6, 1, urgent) != "coalesced":
					_bad += 1
		if _arm == "bounded":
			report = _budget.step(t, _dispatch)
		var elapsed := Time.get_ticks_usec() - start
		if _arm == "bounded" and (report.dispatched != _count or report.pending != _budget.count \
				or report.units + report.expired > 8 or report.status != ("budget" if _budget.count else "drained")):
			_bad += 1
		_record(output, report, elapsed)


func _record(output: FileAccess, step: Dictionary, elapsed: int) -> void:
	var events := _mix(17, _tick)
	var state := _mix(23, _tick)
	var views := _mix(31, _tick)
	for a in range(1, _actors + 1):
		var g := (a - 1) >> 2
		events = _mix(_mix(_mix(_mix(events, _active[a]), _revisions[a]), _versions[g]), _edited[g])
		state = _mix(state, _last[a])
	var served := PackedStringArray()
	var costs := PackedStringArray()
	for i in _count:
		var a := _order[i]
		var f := _frames[a]
		var items: Array = f.items
		if not f.valid or not _observers[a].is_current(f, _names[a], 1, _revisions[a], _tick, _tick + 1) \
				or not _active[a] or items.size() < 2 or f.next != "ask":
			_bad += 1
		views = _mix(_mix(_mix(_mix(views, a), _queued_at[a]), f.revision), items.size())
		for item in items:
			views = _mix(_mix(views, int(item.id.substr(1))), item.generation)
		served.append("%d:%d" % [a, _queued_at[a]])
		costs.append(str(_look_micros[a]))
	if _bad:
		push_error("invalid tick %d/%s/%d" % [_actors, _arm, _tick])
	if output != null:
		output.store_line("\t".join([_actors, _arm, _tick, elapsed, step.units, step.expired, _budget.count,
			_budget.queued_count, _budget.coalesced_count, _budget.full_count, _budget.cancelled_count,
			_budget.expired_count, _budget.dispatched_count, _bad, events, views, state,
			",".join(served) if _count else "-", ",".join(costs) if _count else "-"]))


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var ticks := int(args[0])
	var warm := int(args[1])
	var output := FileAccess.open(args[2], FileAccess.WRITE)
	_index.resize(65536)
	for i in 65536:
		_index[i] = 1 + ((271 * i + 53) & 65535)
	var rotation := 0
	for n in [8, 64, 256]:
		for i in ARMS.size():
			var mode: String = ARMS[(i + rotation) % ARMS.size()]
			_setup(n, mode)
			_run(warm, null)
			_setup(n, mode)
			_run(ticks, output)
		rotation += 1
	output.close()
	var info := Engine.get_version_info()
	print("STUDY_OK %d.%d.%d.%s.%s 1000000" % [info.major, info.minor, info.patch, info.status, info.hash])
	quit()
