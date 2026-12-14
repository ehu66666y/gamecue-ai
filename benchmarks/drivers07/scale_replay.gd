extends SceneTree
## All eight previews precede all eight confirmations, on one host thread.

const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const TTL := 12
const VERBS := {"scan": ["scan", "扫描"], "paint": ["paint", "涂色"]}

var grid: int
var cells: Array = []
var objects: Array = []
var streams: Array = []
var marks: Dictionary = {}
var output: FileAccess


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	grid = args[2].to_int()
	var actors := args[3].to_int()
	var width := args[4].to_int()
	output = FileAccess.open(args[1], FileAccess.WRITE)
	var start := Time.get_ticks_usec()
	var props: Array = []
	var world := FileAccess.get_file_as_string(args[0].path_join("world.tsv"))
	for line in world.split("\n", false):
		var f := line.split("\t")
		props.append({"ordinal": f[0].to_int(), "id": "o" + f[0], "x": f[1].to_int(), "y": f[2].to_int(),
			"visible": f[3] == "1", "allowed": f[4] == "1", "english": f[5], "chinese": f[6]})
	var loaded := Time.get_ticks_usec()
	objects.resize(props.size())
	for i in range(grid * grid):
		cells.append([])
	for p in props:
		# Each tile has one fixed viewing point. Moving it would require a new sort.
		var dx: int = p.x % 32 - 16
		var dy: int = p.y % 32 - 16
		var square := dx * dx + dy * dy
		p.rank = square * 256 + p.ordinal % 256
		p.sample = {"id": p.id, "generation": 1, "label": p.english, "verbs": ["scan", "paint"],
			"tags": [], "names": [p.chinese], "distance": sqrt(square), "alignment": 0.0}
		p.sample.names.make_read_only()
		p.sample.verbs.make_read_only()
		p.sample.tags.make_read_only()
		p.sample.make_read_only()
		objects[p.ordinal] = p
		cells[(p.y >> 5) * grid + (p.x >> 5)].append(p)
	for cell in cells:
		cell.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.rank < b.rank)
	var indexed := Time.get_ticks_usec()
	var ledger := Ledger.new()
	ledger.reset(1)
	for i in range(actors):
		var stream := Commands.new()
		if not stream.configure(VERBS, [], TTL, ledger):
			push_error("Scale vocabulary rejected")
			quit(1)
			return
		streams.append(stream)
	_write(["head", objects.size(), cells.size(), loaded - start, indexed - loaded, Time.get_ticks_usec() - indexed])
	var plan := FileAccess.get_file_as_string(args[0].path_join("turns.tsv")).split("\n", false)
	var tick := 1
	for offset in range(0, plan.size(), width):
		var group: Array = []
		for i in range(width):
			group.append(_trial(plan[offset + i]))
		_batch(group, tick)
		tick += 32
	var text := FileAccess.get_file_as_string(args[0].path_join("overflow.txt"))
	for size in [128, 129]:
		marks.clear()
		_boundary(_trial("0\tboundary\t%d\t0\t0\t-1\t-\t-\t%s\t-" % [size, text]), tick)
		tick += 32
	output.close()
	print("GAMECUE_SCALE_COMPLETE")
	quit()


func _trial(line: String) -> Dictionary:
	var f := line.split("\t")
	return {"id": f[0].to_int(), "kind": f[1], "width": f[2].to_int(), "actor": "a" + f[3],
		"stream": streams[f[3].to_int()], "cell": f[4].to_int(), "edit": f[5].to_int(),
		"rename": f[6], "alias": f[7], "text": f[8], "stop": f[9], "after": false,
		"effects": "", "calls": 0, "cancellation": "", "cancel_us": 0}


func _write(values: Array) -> void:
	output.store_line(JSON.stringify(values))


func _visible(t: Dictionary, p: Dictionary) -> bool:
	return p.visible and p.allowed and not (t.after and t.kind == "conceal" and t.edit == p.ordinal)


func _generation(t: Dictionary, p: Dictionary) -> int:
	return 2 if t.after and t.kind == "generation" and t.edit == p.ordinal else 1


func _perceive(t: Dictionary, revision: int, phase: String) -> Dictionary:
	var x: int = (t.cell % grid) * 32 + 16
	var y: int = floori(float(t.cell) / grid) * 32 + 16
	var nearby: Array = cells[(y >> 5) * grid + (x >> 5)]
	var signature := 0
	var eligible := 0
	var items: Array = []
	for p in nearby:
		if not _visible(t, p):
			continue
		eligible += 1
		if eligible > t.width:
			continue
		var changed: bool = t.edit == p.ordinal and t.rename != "-"
		var gen := _generation(t, p)
		if changed or gen != 1:
			items.append({"id": p.id, "generation": gen, "label": t.rename if changed else p.english,
				"verbs": ["scan", "paint"], "tags": [], "names": [t.alias if changed else p.chinese],
				"distance": p.sample.distance, "alignment": 0.0})
		else:
			items.append(p.sample)
		signature = (signature * 257 + p.ordinal * 2 + gen) % 2147483647
	if phase == "initial":
		t.candidates = nearby.size()
		t.eligible = eligible
	t[phase] = signature
	return {"actor": t.actor, "revision": revision, "items": items}


func _guard(item: Dictionary, t: Dictionary) -> String:
	t.calls += 1
	var p: Dictionary = objects[item.target.substr(1).to_int()]
	if item.actor != t.actor or not _visible(t, p) or (p.ordinal >> 8) != t.cell or \
			item.generation != _generation(t, p) or not VERBS.has(item.verb):
		return "invalid"
	return "forbidden" if t.after and t.kind == "veto" else ""


func _apply(item: Dictionary, t: Dictionary) -> bool:
	# Count every invocation, including repeated writes. No host-side deduplication.
	var before: int = marks.get(item.target, 0)
	marks[item.target] = before + 1
	if not t.effects.is_empty():
		t.effects += ","
	t.effects += "%s/%s/%s/%d" % [item.actor, item.verb, item.target, item.generation]
	return marks[item.target] == before + 1


func _ask(t: Dictionary, tick: int) -> void:
	t.start = Time.get_ticks_usec()
	t.view = _perceive(t, tick, "initial")
	t.select_us = Time.get_ticks_usec() - t.start
	var start := Time.get_ticks_usec()
	t.ticket = t.stream.ask(t.text, t.view, tick)
	t.ask_us = Time.get_ticks_usec() - start


func _cancel(t: Dictionary, tick: int) -> void:
	var start := Time.get_ticks_usec()
	t.cancellation = t.stream.ask(t.stop, t.view, tick).route
	t.cancel_us = Time.get_ticks_usec() - start


func _confirm(t: Dictionary, tick: int, revision: int) -> void:
	var start := Time.get_ticks_usec()
	t.view = _perceive(t, revision, "confirm_frame")
	t.refresh_us = Time.get_ticks_usec() - start
	start = Time.get_ticks_usec()
	t.confirmed = t.stream.confirm(t.ticket.token, t.view, tick, _guard.bind(t))
	t.confirm_us = Time.get_ticks_usec() - start


func _settle(t: Dictionary, tick: int, revision: int) -> void:
	t.after = true
	var start := Time.get_ticks_usec()
	t.view = _perceive(t, revision, "settle_frame")
	t.refresh_us += Time.get_ticks_usec() - start
	start = Time.get_ticks_usec()
	t.settled = t.stream.settle(t.ticket.token, t.view, tick, _guard.bind(t), _apply.bind(t))
	t.settle_us = Time.get_ticks_usec() - start


func _retry(t: Dictionary, tick: int) -> void:
	var start := Time.get_ticks_usec()
	t.replayed = t.stream.settle(t.ticket.token, t.view, tick, _guard.bind(t), _apply.bind(t))
	t.replay_us = Time.get_ticks_usec() - start
	t.wall_us = Time.get_ticks_usec() - t.start



func _batch(group: Array, tick: int) -> void:
	var kind: String = group[0].kind
	var confirm := tick + (TTL if kind == "expiry" else 2)
	var revision := tick + (1 if kind == "revision" else 0)
	marks.clear()
	var start := Time.get_ticks_usec()
	for t in group:
		_ask(t, tick)
	if kind == "cancel_preview":
		for t in group:
			_cancel(t, tick + 1)
	for t in group:
		_confirm(t, confirm, revision)
	if kind == "cancel_running":
		for t in group:
			_cancel(t, confirm + 1)
	for t in group:
		_settle(t, confirm + 2, revision)
	for t in group:
		_retry(t, confirm + 3)
	var elapsed := Time.get_ticks_usec() - start
	var writes := 0
	var peak := 0
	for count in marks.values():
		writes += count
		peak = maxi(peak, count)
	_write(["batch", group[0].id, group.size(), elapsed, writes, marks.size(), peak])
	for t in group:
		_write(["row", t.id, t.candidates, t.eligible, t.view.items.size(), t.initial, t.confirm_frame,
			t.settle_frame, t.ticket.route, t.ticket.verb, t.ticket.target, t.ticket.can_confirm,
			t.cancellation, t.confirmed, t.settled, t.replayed, t.calls, t.effects, t.select_us,
			t.ask_us, t.refresh_us, t.cancel_us, t.confirm_us, t.settle_us, t.replay_us, t.wall_us])


func _boundary(t: Dictionary, tick: int) -> void:
	_ask(t, tick)
	var accepted: bool = t.stream.confirm(t.ticket.token, t.view, tick + 1, _guard.bind(t))
	var settled: bool = t.stream.settle(t.ticket.token, t.view, tick + 2, _guard.bind(t), _apply.bind(t))
	_write(["boundary", t.view.items.size(), t.ticket.route, t.ticket.can_confirm, accepted, settled, t.effects])
