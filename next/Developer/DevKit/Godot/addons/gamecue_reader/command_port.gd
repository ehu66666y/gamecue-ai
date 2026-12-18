extends RefCounted
## Game-thread adapter for one actor. Owns its configured reader exclusively.
## Call stop on takeover, input edits, loss of control and unload.
## Share a world ledger and a monotonic tick source across actors.

const Reader := preload("speech_reader.gd")
const UNAVAILABLE := {"route":"stale", "reason":"unavailable", "verb":"", "target":""}
const TOO_LONG := {"route":"stale", "reason":"too_long", "verb":"", "target":""}

var _reader: Reader
var _observe: Callable
var _check: Callable
var _effect: Callable
var _token := ""
var _pending := {}
var _running := false
var _busy := false
var _stopped := false


## Observe a fresh frame. Check live authority ("" allows, reason ID denies).
## Apply and verify synchronously, returning true only on verified success.
func _init(reader: Reader, observe: Callable, check: Callable, apply_and_verify: Callable) -> void:
	_reader = reader
	_observe = observe
	_check = check
	_effect = apply_and_verify
	stop()


## An empty dictionary means there is no outstanding preview or reservation.
func pending() -> Dictionary:
	return _pending


func is_running() -> bool:
	return _running


func stop() -> void:
	_stopped = true
	_running = false
	_token = ""
	_pending = {}
	_pending.make_read_only()
	if _reader != null:
		_reader.invalidate()


func _frame() -> Dictionary:
	if _reader != null and _observe.is_valid() and _check.is_valid() and _effect.is_valid():
		var value: Variant = _observe.call()
		if not _stopped and value is Dictionary:
			return value
	return {}


## Keep the exact returned view for both button presses. Never reconstruct it.
## Every input revokes older work, even if observation fails.
func ask(text: String, tick: int, offered_verb := "") -> Dictionary:
	return _reply(text,tick,offered_verb,"")


func _reply(text: String, tick: int, offered_verb: String, subject: String) -> Dictionary:
	stop()
	if _busy:
		return UNAVAILABLE
	# Reject the whole line. A clipped prefix could omit a withdrawal.
	if text.length() > 256 or (text.length() > 128 and text.to_utf16_buffer().size() > 512):
		return TOO_LONG
	_busy = true
	_stopped = false
	var frame := _frame()
	var view := UNAVAILABLE
	if not frame.is_empty():
		var reply := _reader._answer(text, frame, tick, offered_verb,subject)
		view = {"route":reply.route, "reason":reply.reason, "verb":reply.verb, "target":reply.target}
		view.make_read_only()
		if view.route == "preview":
			if reply.get("can_confirm", false) and not reply.token.is_empty():
				_token = reply.token
				_pending = view
			else:
				view = UNAVAILABLE
	_busy = false
	if _pending.is_empty():
		stop()
	return view


## Reserve the target only. No game effect.
func confirm(displayed: Dictionary, tick: int) -> bool:
	return _advance(displayed, tick, false)


## Make one attempt. Never retry an unverified effect automatically.
func settle(displayed: Dictionary, tick: int) -> bool:
	return _advance(displayed, tick, true)


func _advance(displayed: Dictionary, tick: int, settling: bool) -> bool:
	if _busy:
		stop()
		return false
	if _token == "" or not is_same(displayed, _pending) or _running != settling:
		return false
	_busy = true
	var frame := _frame()
	var ok := false
	if not frame.is_empty():
		if settling:
			ok = _reader.settle(_token, frame, tick, _check, _effect)
		else:
			ok = _reader.confirm(_token, frame, tick, _check)
	_busy = false
	ok = ok and not _stopped
	if ok and not settling:
		_running = true
	else:
		stop()
	return ok
