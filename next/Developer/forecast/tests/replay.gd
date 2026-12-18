extends SceneTree
const Gate := preload("res://observation_forecast.gd")
const Desk := preload("res://beacon_desk.gd")
var gates := {}
var tickets := {}
var hints := {}


func _yes(ok: bool) -> String:
	return "yes" if ok else "no"


func _vectors(text: String) -> Variant:
	if text == "null":
		return null
	var result := PackedFloat32Array()
	if text != "-":
		for part in text.split(","):
			match part:
				"NaN": result.append(NAN)
				"Infinity": result.append(INF)
				"-Infinity": result.append(-INF)
				_: result.append(part.to_float())
	return result


func _step(line: String) -> String:
	var p := line.split(" ")
	if p[0] == "desk":
		return Desk.example()
	if p[0] == "gate":
		gates[p[1]] = Gate.new(int(p[2]), int(p[3]), int(p[4]), int(p[5]),
				int(p[6]), int(p[7]), int(p[8]), int(p[9]))
		return _yes(gates[p[1]].is_ready())
	var gate: Gate = gates[p[1]]
	match p[0]:
		"begin":
			var t := gate.begin(int(p[3]), int(p[4]), int(p[5]), int(p[6]))
			tickets[p[2]] = t
			return "none" if t.is_empty() else "%d,%d,%d,%d" % [t.source, t.due, t.expires, t.visible]
		"predict":
			var v: Variant = _vectors(p[7])
			var ok := gate.predict(tickets[p[2]], int(p[3]), int(p[4]), int(p[5]), int(p[6]), v)
			if v != null:
				v.fill(0.0)
			return _yes(ok)
		"observe":
			var h := gate.observe(tickets[p[2]], int(p[4]), int(p[5]), int(p[6]), int(p[7]),
					int(p[8]), int(p[9]), _vectors(p[10]))
			hints[p[3]] = h
			return "none" if h.is_empty() else "%s,%s,%d,%d,%d,%d" % [
					h.response, h.reason, h.direction, h.deviation, h.observed_at, h.expires]
		"current":
			return _yes(gate.current(hints[p[2]], int(p[3]), int(p[4]), int(p[5]), int(p[6])))
		"revoke":
			return _yes(gate.revoke(tickets[p[2]], int(p[3]), int(p[4])))
		"close":
			gate.close()
			return _yes(gate.is_ready())
		_: return "bad opcode"


func _variant_checks() -> bool:
	var g := Gate.new(7, 2, 18, 2)
	var x := PackedFloat32Array([1, 0])
	if Gate.new(7.0, 2, 18, 2).is_ready() or not g.begin(7, 2, 1, true).is_empty():
		return false
	var t := g.begin(7, 2, 2, 1)
	if t.is_empty() or not t.is_read_only() or g.predict(t.duplicate(), 7, 2, 18, 2, x) \
			or g.predict(t, 7, 2, 18.0, 2, x) or not g.predict(t, 7, 2, 18, 2, x):
		return false
	var h := g.observe(t, 7, 2, 18, 3, 3, 1, x)
	var copy := h.duplicate()
	copy.make_read_only()
	if h.is_empty() or not h.is_read_only() or g.current(copy, 7, 2, 3, 1) \
			or g.current(h, 7.0, 2, 3, 1) or not g.current(h, 7, 2, 3, 1):
		return false
	t = g.begin(7, 2, 4, 1)
	if g.predict(t, 7, 2, 18, 4, [1, 0]):
		return false
	t = g.begin(7, 2, 5, 1)
	if not g.predict(t, 7, 2, 18, 5, x) or not g.observe(t, 7, 2, 18, 6.0, 6, 1, x).is_empty():
		return false
	return g.begin(7, 2, 0x80000000, 1).is_empty()


func _initialize() -> void:
	if not _variant_checks():
		push_error("Variant or identity guard failed")
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var input := FileAccess.open(args[0], FileAccess.READ)
	var trace := FileAccess.open(args[1], FileAccess.WRITE)
	while input.get_position() < input.get_length():
		trace.store_line(_step(input.get_line()))
	input.close()
	trace.close()
	print("FORECAST_OK")
	quit(0)
