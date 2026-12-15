extends RefCounted
## Opt-in, game-thread movement for one actor. The host owns every write.

const Port := preload("command_port.gd")
const Reader := Port.Reader
const Ledger := Reader.Live.Ledger
enum Progress { FAILED, MOVED, ARRIVED }

## Display data only. Authorization uses private state and request identity.
class Request:
	extends RefCounted
	var view := {}
	var phase := "reading"
	var reason := ""
	var started_at := -1
	var steps := 0
	var halted := false


var _observe_host: Callable
var _allowed: Callable
var _move: Callable
var _halt_host: Callable
var _verify_host: Callable
var _world: Ledger
var _reader: Reader
var _port: Port
var _actor: String
var _ttl: int
var _current: Request
var _phase := ""
var _display := {}
var _goal := {}
var _token := ""
var _deadline := 0
var _last_step := -1
var _busy := false
var _revoked := false
var _needs_halt := false
var _manual := false
var _faulted := false
var _open_write := false
var _granted := false


func _init(host: Object, model: Reader.Head, world: Ledger, actor: String, aliases: Array,
		glossary: Reader.Glossary = null, addresses: Array = [], ttl := 300) -> void:
	if not is_instance_valid(host) or world == null:
		return
	_observe_host = Callable(host, &"observe")
	_allowed = Callable(host, &"allowed")
	_move = Callable(host, &"move")
	_halt_host = Callable(host, &"halt")
	_verify_host = Callable(host, &"verify")
	_world = world
	_actor = actor
	_ttl = ttl
	_reader = Reader.new(model)
	if not _reader.configure({"walk": aliases}, addresses, ttl, world):
		return
	if glossary != null:
		_reader.set_glossary(glossary)
	_port = Port.new(_reader, _observe, _guard, _verify)


func is_manual() -> bool:
	return _manual


func is_faulted() -> bool:
	return _faulted


func _live(r: Request) -> bool:
	return r != null and r == _current and not _revoked and not _manual and not _faulted


func _mark(phase: String) -> void:
	_phase = phase
	_current.phase = phase


func _observe() -> Dictionary:
	if not _observe_host.is_valid() or not _allowed.is_valid() or not _move.is_valid() or \
			not _halt_host.is_valid() or not _verify_host.is_valid():
		return {}
	var frame: Variant = _observe_host.call()
	if _current == null or not frame is Dictionary or not is_same(frame.get("actor"), _actor):
		return {}
	return frame


func _guard(command: Dictionary) -> String:
	var r := _current
	if not _live(r) or command.actor != _actor or command.verb != _goal.verb or \
			command.target != _goal.target or command.generation != _goal.generation or \
			command.epoch != _goal.epoch or command.token != _token or \
			not is_same(_allowed.call(_goal), true) or not _live(r):
		return "denied"
	return ""


func _verify(command: Dictionary) -> bool:
	var r := _current
	return _live(r) and command.token == _token and _phase == "arrived" and \
			is_same(_verify_host.call(_goal), true) and _live(r) and _matches(r)


func _matches(r: Request) -> bool:
	var frame := _observe()
	if not _live(r) or frame.is_empty() or not _reader._live._matches(frame) or \
			not is_same(_allowed.call(_goal), true) or not _live(r):
		return false
	var expected := "preview" if _phase in ["review", "preview"] else "running"
	return _world._epoch == _goal.epoch and _world._now < _deadline and \
			_world._get_row(_actor, _token).get("state") == expected


func _halt(r: Request) -> bool:
	if not _needs_halt:
		return true
	_needs_halt = false
	_faulted = true
	var ok := _halt_host.is_valid() and is_same(_halt_host.call(), true)
	_faulted = not ok
	r.halted = ok
	if not ok:
		r.phase = "failed"
		r.reason = "halt_unverified"
	return ok


func _end(reason: String, failed := false) -> void:
	var r := _current
	var was_moving := _phase in ["moving", "arrived"]
	_current = null
	_phase = ""
	_display = {}
	_goal = {}
	_token = ""
	_open_write = false
	if _port != null:
		_port.stop()
	if r != null:
		r.phase = "failed" if failed else ("interrupted" if was_moving else "cancelled")
		r.reason = reason
		_halt(r)


func _revoke(reason: String) -> void:
	var nested := _busy
	_busy = true
	_revoked = true
	_end(reason)
	_busy = nested


## Cancel synchronously, even inside another host callback.
func stop() -> void:
	_revoke("stopped")


func take_over() -> void:
	_manual = true
	_revoke("manual")


func return_control() -> bool:
	if _busy:
		_revoke("reentrant")
		return false
	if _faulted:
		return false
	_manual = false
	return true


## After a host repair, explicitly recheck idle. Never resumes a request.
func recover() -> bool:
	if not _enter():
		return false
	if _faulted:
		_faulted = not (_halt_host.is_valid() and is_same(_halt_host.call(), true) and not _revoked)
	_busy = false
	return not _faulted


func _enter() -> bool:
	if _busy:
		_revoke("reentrant")
		return false
	_busy = true
	_revoked = false
	return true


## Submit original player input. The earlier of deadline and reader expiry wins.
func begin(text: String, tick: int, exclusive_deadline: int, require_review := false) -> Request:
	if not _enter():
		return null
	_end("superseded")
	if _port == null or _revoked or _manual or _faulted or tick < _world._now or \
			tick > 0x7fffffffffffffff - _ttl or exclusive_deadline <= tick:
		_busy = false
		return null
	_deadline = mini(exclusive_deadline, tick + _ttl)
	var r := Request.new()
	_current = r
	_mark("reading")
	var epoch := _world._epoch
	r.view = _port.ask(text, tick)
	if not _live(r):
		_busy = false
		return null
	if r.view.route != "preview":
		_end(r.view.reason)
	else:
		_display = r.view
		_token = _reader.current().token
		var row := _world._get_row(_actor, _token)
		if row.get("state") != "preview" or _display.verb != "walk" or epoch != _world._epoch:
			_end("context_changed")
		else:
			_goal = {"actor": _actor, "verb": "walk", "target": _display.target, "epoch": epoch,
					"generation": row.frame.objects[_display.target].generation}
			_goal.make_read_only()
			_mark("review" if require_review else "preview")
	_busy = false
	return r


func _check(r: Request, tick: int) -> bool:
	if not _live(r):
		return false
	if _world._epoch != _goal.epoch or tick < _world._now:
		_end("context_changed")
	else:
		_world.advance(tick)
		if tick >= _deadline:
			_end("expired")
			return false
		if _matches(r) and _world._now == tick:
			return true
		_end("revoked")
	return false


## Consume one optional agreement. No model result can authorize execution.
func review(r: Request, verb: String, target: String, tick: int) -> bool:
	if not _enter():
		return false
	var ok := false
	if _live(r) and _phase == "review" and _check(r, tick):
		if verb == _goal.verb and target == _goal.target:
			_mark("preview")
			ok = true
		else:
			_end("disagreed")
	_busy = false
	return ok


## Reserve the exact preview shown to the player. No movement here.
func confirm(r: Request, tick: int) -> bool:
	if not _enter():
		return false
	var ok := false
	if _live(r) and _phase == "preview" and _check(r, tick):
		if is_same(r.view, _display) and _port.confirm(_display, tick) and _live(r):
			_mark("reserved")
			_last_step = tick
			ok = true
		else:
			_end("not_reserved")
	_busy = false
	return ok


func _can_write(r: Request, tick: int) -> bool:
	if not _open_write or not _live(r) or tick != _last_step:
		return false
	_open_write = false
	if not _matches(r) or _world._now != tick:
		_end("revoked")
		return false
	_granted = true
	return true


## Call once per simulation tick, including while waiting. True means one observed move.
func step(r: Request, tick: int) -> bool:
	if not _enter():
		return false
	var moved := false
	if _check(r, tick) and _phase in ["reserved", "moving"] and tick != _last_step:
		_last_step = tick
		_open_write = true
		_granted = false
		_needs_halt = true
		var first := _phase == "reserved"
		var result: Variant = _move.call(_goal, _can_write.bind(r, tick))
		_open_write = false
		if not _granted or not result is int or result not in [Progress.MOVED, Progress.ARRIVED]:
			if _live(r):
				_end("move_failed", true)
		else:
			if first:
				r.started_at = tick
			r.steps += 1
			moved = true
			# A post-write notification may already have stopped this request.
			if not _live(r):
				if r.phase == "cancelled":
					r.phase = "interrupted"
			else:
				_mark("moving")
				if not _matches(r) or _world._now != tick:
					_end("revoked")
				elif result == Progress.ARRIVED and _halt(r) and _live(r):
					_mark("arrived")
				if _faulted:
					_end("halt_unverified", true)
	_busy = false
	return moved


## Accept only this arrival and freshly verified world state, once.
func finish(r: Request, tick: int) -> bool:
	if not _enter():
		return false
	var ok := false
	if _live(r) and _phase == "arrived" and _check(r, tick):
		if _port.settle(_display, tick) and _live(r):
			_end("verified")
			r.phase = "verified"
			ok = true
		else:
			_end("unverified", true)
	_busy = false
	return ok
