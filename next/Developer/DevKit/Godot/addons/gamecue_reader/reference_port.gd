extends RefCounted
## A question, preview, reservation and verified effect are separate states.
## Use an exclusive reader per actor. Retain the exact read-only view for UI actions.

const Port := preload("command_port.gd")
const Frame := preload("reference_frame.gd")
const Reader := Port.Reader

var _reader: Reader
var _port: Port
var _observe: Callable
var _check: Callable
var _pending := {}
var _receipt := {}
var _bound := {}
var _sampled := {}
var _verb := ""
var _now := -1
var _world: Reader.Live.Ledger
var _epoch := 0
var _busy := false
var _stopped := false


func _init(reader: Reader, observe: Callable, check: Callable, apply_and_verify: Callable) -> void:
	_reader = reader
	_observe = observe
	_check = check
	_port = Port.new(reader, _read, _guard, apply_and_verify)
	stop()


func pending() -> Dictionary:
	return _pending


func is_running() -> bool:
	return _port.is_running()


func stop() -> void:
	_stopped = true
	_bound = {}
	_sampled = {}
	_pending = {}
	_pending.make_read_only()
	_receipt = {}
	_world = null
	_verb = ""
	_port.stop()


func _read() -> Dictionary:
	if _stopped or not _observe.is_valid() or not _check.is_valid():
		return {}
	_sampled = Frame.capture(_observe.call(),_now)
	if _stopped or _world == null or _world != _reader._live._ledger or _world._epoch != _epoch or _now < _world._now or \
			_sampled.is_empty() or (not _bound.is_empty() and not Frame.matches(_bound,_sampled)):
		return {}
	return _sampled.frame


func _guard(action: Dictionary) -> String:
	if not _check.is_valid():
		return "unavailable"
	var reason: Variant = _check.call(action)
	if _stopped or not reason is String:
		return "cancelled"
	if not reason.is_empty():
		return reason
	return "changed" if _read().is_empty() else ""


static func _view(route: String, reason: String, shown := {}, options := []) -> Dictionary:
	var ids := options.duplicate()
	ids.make_read_only()
	var view := {"route":route,"reason":reason,"verb":shown.get("verb",""),
			"target":shown.get("target",""),"options":ids}
	view.make_read_only()
	return view


func _reject(reason: String, route := "stale") -> Dictionary:
	stop()
	return _view(route, reason)


func _start(tick: int) -> bool:
	if _busy or tick < 0 or tick < _now:
		stop()
		return false
	_busy = true
	_now = tick
	_stopped = false
	return true


## A fresh utterance always retires the previous question and receipt.
func ask(text: String, tick: int, offered_verb := "") -> Dictionary:
	stop()
	if not _start(tick):
		return _view("stale","invalid_tick")
	var result := _ask(text,offered_verb)
	_busy = false
	return result


func _ask(text: String, offered: String) -> Dictionary:
	if _reader == null or _reader._live._ledger == null:
		return _reject("unavailable")
	_world = _reader._live._ledger
	_epoch = _world._epoch
	var shown := _port.ask(text,_now,offered)
	if _stopped or _sampled.is_empty():
		return _reject(shown.reason)
	_bound = _sampled
	if shown.route == "preview":
		_receipt = shown
		_pending = _view("preview",shown.reason,shown)
		return _pending
	if shown.route != "clarify" or shown.reason not in ["missing_reference","missing_axis"]:
		return _reject(shown.reason,shown.route)
	# A missing player-space axis is not ground for guessing. Ask the
	# anchor solver only for a complete relative expression with one verb.
	if _reader._glossary != null and _reader._glossary.missing(text,_bound.frame):
		return _reject(shown.reason,"clarify")
	var u := _reader._mark(Reader.Language._normalize(text),_bound.frame.items)
	if u.collision or u.get("invalid_role",false) or not u.names.is_empty() or u.actions.size() > 1 or \
			not _reader._head.has("EdgeRelative",u.line):
		return _reject(shown.reason,"clarify")
	_verb = offered if u.actions.is_empty() else u.verbs.keys()[0]
	if _verb == "" or (offered != "" and _verb != offered):
		return _reject(shown.reason,"clarify")
	return _resolve("")


func _resolve(anchor: String) -> Dictionary:
	var selection := Frame.resolve(_bound,_verb,anchor)
	if selection.reason == "relative_nearest":
		return _propose(selection.options[0])
	if selection.options.is_empty():
		return _reject(selection.reason,"clarify")
	_pending = _view("clarify",selection.reason,{},selection.options)
	return _pending


func _propose(target: String) -> Dictionary:
	var shown := _port.ask(_bound.items[target].label,_now,_verb)
	if _stopped or shown.route == "stale":
		return _reject("changed")
	if shown.route != "preview" or shown.target != target or shown.verb != _verb:
		return _reject("unconfirmed","clarify")
	_receipt = shown
	_pending = _view("preview","relative_nearest",shown)
	return _pending


## Only accept an explicit selection from the exact question that is still active.
func select(question: Dictionary, id: String, tick: int) -> Dictionary:
	if _busy:
		return _reject("reentrant")
	if not is_same(question,_pending) or question.get("route") != "clarify":
		return _view("stale","old_question")
	if not _start(tick):
		return _view("stale","invalid_tick")
	var result: Dictionary
	if id not in question.options or _read().is_empty():
		result = _reject("changed")
	else:
		_pending = {}
		_pending.make_read_only()
		result = _resolve(id) if question.reason == "which_reference" else _propose(id)
	_busy = false
	return result


func confirm(displayed: Dictionary, tick: int) -> bool:
	return _advance(displayed,tick,false)


func settle(displayed: Dictionary, tick: int) -> bool:
	return _advance(displayed,tick,true)


func _advance(displayed: Dictionary, tick: int, settling: bool) -> bool:
	if _busy:
		stop()
		return false
	if not is_same(displayed,_pending) or displayed.get("route") != "preview" or \
			is_running() != settling or not _start(tick):
		return false
	var ok := _port.settle(_receipt,tick) if settling else _port.confirm(_receipt,tick)
	_busy = false
	ok = ok and not _stopped
	if not ok or settling:
		stop()
	return ok
