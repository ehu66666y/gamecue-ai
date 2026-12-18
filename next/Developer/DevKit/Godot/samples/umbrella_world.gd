extends RefCounted
## Screen positions and distance checks use the same horizontal axis.

const Port := preload("res://addons/gamecue_reader/reference_port.gd")
const LIFETIME := 30000
const ENGLISH := "Hand me the one nearest to it."
const CHINESE := "递给我离它近的那一把"
const RED_X := 294
const BLUE_X := 666

var a := true
var b := true
var hand := ""
var state := "ready"
var writes := 0
var _rack := {"red": true, "blue": true}
var _retired := {}
var _was_reserved := false
var _swapped := false
var _centered := false
var _revision := 1
var _generation := 1
var _observed := 0
var _port: Port


func configure(model: Port.Reader.Head) -> bool:
	var reader := Port.Reader.new(model)
	var glossary := Port.Reader.Glossary.new()
	if not reader.configure({"give": ["递给我", "递", "give", "bring", "hand"]}, [], LIFETIME):
		return false
	if not glossary.load_nouns(["umbrella", "red umbrella", "blue umbrella", "红伞", "蓝伞"]):
		return false
	reader.set_glossary(glossary)
	_port = Port.new(reader, observe, _guard, _deliver)
	return true


func ax() -> int:
	return 480 if _centered and a else (848 if _swapped else 112)


func bx() -> int:
	return 480 if _centered and b else (112 if _swapped else 848)


func pending() -> Dictionary:
	return _port.pending() if _port != null else {}


func running() -> bool:
	return _port != null and _port.is_running()


func can_replay() -> bool:
	return not _retired.is_empty() and pending().is_empty()


func on_rack(id: String) -> bool:
	return _rack.has(id)


func choice_index(side: int) -> int:
	var x := {"a": ax(), "b": bx(), "red": RED_X, "blue": BLUE_X}
	var options: Array = pending().get("options", [])
	return 1 - side if options.size() == 2 and x[options[0]] > x[options[1]] else side


func deadline() -> int:
	return _observed + LIFETIME


func observe() -> Dictionary:
	var rows := []
	if hand.is_empty():
		rows.append(["red", "red umbrella", "红伞", RED_X, false])
		rows.append(["blue", "blue umbrella", "蓝伞", BLUE_X, false])
	if a:
		rows.append(["a", "lantern", "灯笼", ax(), true])
	if b:
		rows.append(["b", "tree", "盆栽", bx(), true])
	var items := []
	var points := []
	var refs := []
	for row: Array in rows:
		items.append({"id": row[0], "label": row[1], "names": [row[2]], "generation": _generation,
				"verbs": ["inspect" if row[4] else "give"], "alignment": 0, "distance": 0, "tags": []})
		points.append([row[0], _generation, row[3], 0, 0])
		if row[4]:
			refs.append(row[0])
	return {"frame": {"actor": "attendant", "revision": _revision, "items": items},
			"observed_at": _observed, "expires": deadline(), "points": points, "references": refs}


func _guard(action: Dictionary) -> String:
	if action.actor == "attendant" and action.verb == "give" and action.generation == _generation and \
			hand.is_empty() and on_rack(action.target):
		return ""
	return "denied"


func _deliver(action: Dictionary) -> bool:
	if action.state != "running" or _guard(action) != "" or not _rack.erase(action.target):
		return false
	hand = action.target
	_revision += 1
	writes += 1
	return hand == action.target and not on_rack(hand) and _rack.size() == 1


func _show(view: Dictionary) -> void:
	state = view.route
	if not view.options.is_empty() or view.reason in ["missing_reference", "too_long"]:
		state = view.reason


func ask(line: String, tick: int) -> void:
	if not hand.is_empty():
		return
	_retired = {}
	_observed = tick
	_show(_port.ask(line, tick))


func choose(question: Dictionary, index: int, tick: int) -> void:
	if not is_same(question, pending()) or index < 0 or index >= question.get("options", []).size():
		return
	_show(_port.select(question, question.options[index], tick))


func reserve(displayed: Dictionary, tick: int) -> void:
	if is_same(displayed, pending()) and displayed.get("route") == "preview" and not running():
		state = "reserved" if _port.confirm(displayed, tick) else "stale"


func hand_over(displayed: Dictionary, tick: int) -> void:
	if is_same(displayed, pending()) and running():
		state = "verified" if _port.settle(displayed, tick) else "stale"


func stop(reason := "cancel") -> void:
	if _port != null:
		_port.stop()
	_retired = {}
	if hand.is_empty():
		state = reason


func expire(tick: int) -> void:
	if not pending().is_empty() and tick >= deadline():
		stop("expired")


func change(mode: String) -> void:
	if mode != "reset" and not hand.is_empty():
		return
	if not pending().is_empty():
		_retired = pending()
		_was_reserved = running()
	_port.stop()
	_revision += 1
	_centered = false
	state = "changed"
	match mode:
		"a": a = not a
		"b": b = not b
		"swap": _swapped = not _swapped
		"tie":
			if not b:
				a = true
			b = not a
			_centered = true
		"reset":
			_retired = {}
			if not hand.is_empty():
				_rack[hand] = true
			hand = ""
			a = true
			b = true
			_swapped = false
			_generation += 1
			state = "ready"
		_: push_error("Unknown counter change")


## Explicitly replay a retired press after a change. Never look up a replacement.
func replay(tick: int) -> void:
	if not can_replay():
		return
	var old := _retired
	_retired = {}
	var rejected: bool
	if not old.options.is_empty():
		rejected = _port.select(old, old.options[0], tick).route == "stale"
	elif _was_reserved:
		rejected = not _port.settle(old, tick)
	else:
		rejected = not _port.confirm(old, tick)
	_port.stop()
	state = "rejected" if rejected else "error"
