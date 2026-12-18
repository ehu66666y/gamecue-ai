extends RefCounted
## One actor per port. Bind one monotonic tick source and a fresh view callback.
## Discard the old draft before decoding input, including asynchronous transcripts.
const Command := preload("command_port.gd")
const Reader := preload("speech_reader.gd")

class Draft extends RefCounted:
	pass

var _reader: Reader
var _actor: String
var _observe: Callable
var _commands: Command
var _window: int
var _topic := {}
var _initial := {}
var _reading := {}
var _draft: Draft
var _remaining := 0
var _verb := ""
var _subject := ""
var _book: RefCounted
var _expires := 0
var _received := 0
var _last := -1
var _epoch := -1
var _busy := false
var _stopped := false


func _init(reader: Reader, actor: String, observe: Callable, check: Callable, apply_and_verify: Callable, window := 180) -> void:
	_reader = reader
	_actor = actor
	_observe = observe
	_window = window
	_epoch = _world()
	_book = _reader._glossary if _reader != null else null
	_commands = Command.new(reader, _current_frame, check, apply_and_verify)


func _world() -> int:
	return _reader._live._ledger._epoch if _reader != null and _reader._live._ledger != null else -1


# Observe once per call, including both boundaries of a delayed draft.
# A supplied read is private to submit(), never valid for confirm/settle.
func _observe_now() -> Dictionary:
	if not _observe.is_valid():
		return {}
	var frame: Variant = _observe.call()
	if _stopped or not frame is Dictionary or frame.get("actor") != _actor or _epoch != _world() or _book != _reader._glossary:
		return {}
	return frame


func _checked(frame: Dictionary) -> Dictionary:
	if frame.is_empty():
		return {}
	var live := _reader._live
	var view := Reader.Live._view(frame,live._prepared,live._scene,live._known_words)
	if view.is_empty() and not live._scene.is_empty():
		# Changed descriptors or item order require ordinary validation.
		view = Reader.Live._view(frame,live._prepared,Reader.Live.EMPTY,live._known_words)
	return view


func _current_frame() -> Dictionary:
	if not _reading.is_empty():
		return _reading if not _stopped and _epoch == _world() and _book == _reader._glossary else {}
	var frame := _observe_now()
	return {} if _checked(frame).is_empty() else frame


func _snapshot() -> Dictionary:
	# Value copy. An engine can reuse the original mutable dictionaries.
	return _checked(_observe_now()).duplicate(true)


func _forget() -> void:
	_verb = ""
	_subject = ""
	_remaining = 0
	_topic = {}


func stop() -> void:
	_stopped = true
	_draft = null
	_initial = {}
	_reading = {}
	_forget()
	_commands.stop()


func pending() -> Dictionary:
	return _commands.pending()


func is_running() -> bool:
	return _commands.is_running()


func _enter(tick: int) -> bool:
	if _busy:
		stop()
		return false
	if _epoch != _world() or (_reader != null and _book != _reader._glossary):
		stop()
		if _epoch != _world():
			_last = -1
		_epoch = _world()
		_book = _reader._glossary if _reader != null else null
	if _window < 1 or _window > 36000 or tick < 0 or tick < _last or tick > 0x7fffffffffffffff - _window or _epoch < 1:
		stop()
		return false
	if tick >= _expires:
		_forget()
	_last = tick
	_stopped = false
	_busy = true
	return true


func offer(action: String, tick: int) -> bool:
	stop()
	if action.is_empty() or not _enter(tick):
		return false
	var frame := _snapshot()
	_busy = false
	if frame.is_empty():
		return false
	var declared := false
	for term: Array in _reader._vocabulary:
		if term[0] == Reader.Language.VERB and term[2] == action:
			declared = true
			break
	if not declared:
		return false
	for item: Dictionary in frame.items.values():
		if item.verbs.has(action):
			_verb = action
			_topic = frame
			_expires = tick + _window
			_remaining = 3
			return true
	return false


func begin(tick: int) -> Draft:
	if not _enter(tick):
		return null
	_commands.stop()
	_draft = null
	_initial = {}
	_initial = _snapshot()
	_busy = false
	if _initial.is_empty():
		stop()
		return null
	if not _topic.is_empty() and _topic != _initial:
		_forget()
	_received = tick
	_draft = Draft.new()
	return _draft


func ask(text: String, tick: int) -> Dictionary:
	return submit(begin(tick), text, tick)


func submit(handle: Draft, text: String, tick: int) -> Dictionary:
	if handle == null or handle != _draft or not _enter(tick):
		return Command.UNAVAILABLE
	var next := _finish_input(handle,text,tick)
	_reading = {}
	_busy = false
	if next.route == "stale":
		stop()
	return next


# Forget an offered verb if a later clarification switches the action.
func _same_operation(text: String, prior: String, reason: String) -> bool:
	if text.is_empty() or text.length() > 256:
		return false
	var turn := _reader._mark(Reader.Language._normalize(text),_reading.items)
	if reason in ["pending_choice","narrow_the_choice"] and (turn.names.size() != 1
			or turn.names[0].ids.size() <= 1 or not turn.actions.is_empty()):
		return false
	return not turn.get("invalid_role", false) and (turn.verbs.is_empty() or (turn.verbs.size() == 1 and turn.verbs.has(prior)))


func _finish_input(handle: Draft, text: String, tick: int) -> Dictionary:
	if handle != _draft or _initial.is_empty() or tick-_received >= _window:
		return Command.UNAVAILABLE
	_draft = null
	_reading = _observe_now()
	if _stopped or _reading.is_empty():
		return Command.UNAVAILABLE
	var live := _reader._live
	# External callbacks and custom components retain the original mutable
	# input. The built-in synchronous path can own a single immutable copy.
	var owned: bool = not live._in_callback and _reading.get("items") is Array and _reading.items.size() > 6 and \
			get_script().get_base_script() == null and is_same(_commands.get_script(), Command) and \
			_commands._observe == _current_frame and _commands._reader == _reader and \
			is_same(_reader.get_script(), Reader) and is_same(live.get_script(), Reader.Live) and \
			live._ledger != null and is_same(live._ledger.get_script(), Reader.Live.Ledger) and \
			(_book == null or is_same(_book.get_script(), Reader.Glossary)) and \
			live._language != null and is_same(live._language.get_script(), Reader.Language) and \
			_reader._head != null and is_same(_reader._head.get_script(), Reader.Head)
	if owned:
		live._dialogue_read = _reading
		if live._dialogue_read.is_empty() or _initial != live._dialogue_read.view:
			live._dialogue_read = Reader.Live.EMPTY
			return Command.UNAVAILABLE
		_reading = live._dialogue_read.frame
	elif _initial != _checked(_reading):
		return Command.UNAVAILABLE
	var prior := _verb if _remaining > 0 and _topic == _initial else ""
	var frame := _initial
	_initial = {}
	var next := _commands._reply(text,tick,prior,_subject if not prior.is_empty() else "")
	if owned:
		live._dialogue_read = Reader.Live.EMPTY
	_subject = ""
	if _stopped or _epoch != _world():
		return Command.UNAVAILABLE
	if next.route == "preview":
		if prior.is_empty():
			_expires = tick+_window
			_remaining = 2
		else:
			_remaining -= 1
		_topic = frame
		_verb = next.verb
		_subject = next.target
	elif not prior.is_empty() and next.route == "clarify" and next.reason in ["ambiguous","which_object",
			"shared_name","needs_target","unfinished_edit","no_target","ambiguous_reference","pending_object","multiple_candidates",
			"pending_choice","narrow_the_choice"] and _same_operation(text,prior,next.reason):
		_remaining -= 1
	else:
		_forget()
	if _remaining <= 0:
		_forget()
	return next


func confirm(displayed: Dictionary, tick: int) -> bool:
	return _transition(displayed,tick,false)


func settle(displayed: Dictionary, tick: int) -> bool:
	return _transition(displayed,tick,true)


func _transition(displayed: Dictionary, tick: int, settling: bool) -> bool:
	if displayed.is_empty() or not is_same(displayed, _commands.pending()) or _commands.is_running() != settling:
		return false
	if tick >= _expires:
		stop()
		return false
	if not _enter(tick):
		return false
	var ok := _commands.settle(displayed,tick) if settling else _commands.confirm(displayed,tick)
	_busy = false
	ok = ok and not _stopped
	if not ok or settling:
		stop()
	return ok
