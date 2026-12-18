extends SceneTree

const Direction := preload("res://addons/gamecue_reader/gesture_direction.gd")
const Worker := Direction.Worker
const Frame := Direction.Frame
var _worker := Worker.new()
var _wire := ""
var _prompt := ""
var _entered := Semaphore.new()


func _check(ok: bool) -> void:
	if not ok:
		push_error("Direction check failed")


func _provider(instructions: String, prompt: String, count: int, budget: int, stopped: Callable) -> String:
	if instructions != Direction.Advisor.INSTRUCTIONS or budget <= 0 or count < 1 or count > 8:
		return "bad provider input"
	_prompt = prompt
	_entered.post()
	if _wire == "wait":
		while not stopped.call():
			OS.delay_msec(1)
		return '{"choice":1}'
	return _wire


func _ids(text: String) -> Array:
	return [] if text == "" else Array(text.split(","))


func _wait(ready: Callable) -> void:
	var deadline := Time.get_ticks_msec() + 4000
	while Time.get_ticks_msec() < deadline:
		if ready.call():
			return
		OS.delay_msec(1)
	push_error("Wait failed")


func _shared() -> void:
	_wait(func(): return _worker.ready)
	var a := Direction.new("w", "s", "one", ["nod"], ["key/warm"])
	var b := Direction.new("w", "s", "two", ["nod"], ["key/warm"])
	var frame := Frame.new("one", "room", "plot", "key", "warm", 0, true, false)
	var other := Frame.new("two", "room", "plot", "key", "warm", 0, true, false)
	_wire = '{"choice":1}'
	var old := a.begin(_worker, 0, frame)
	_check(old != null and not a.advance_idle(0))
	_wait(func():
		a.tick(old, 0, frame, 0.8, 0.4, 0.1, 0.6, 0.7)
		return a.status == "prepared")
	_entered = Semaphore.new()
	_wire = "wait"
	var second := b.begin(_worker, 0, other)
	_wait(_entered.try_wait)
	_check(a.end(old) and not b.end(old) and _worker.busy and b.end(second))
	_wait(func(): return _worker.ready)
	_wire = '{"choice":1}'
	var next := a.begin(_worker, 500, frame)
	_check(next != null and not a.end(old) and not a.end(second))
	_wait(func():
		a.tick(next, 500, frame, 0.8, 0.4, 0.1, 0.6, 0.7)
		return a.status == "prepared")
	frame.speaking = true
	a.tick(next, 520, frame, 0.8, 0.4, 0.1, 0.6, 0.7)
	_check(a.tick(next, 600, frame, 0.8, 0.4, 0.1, 0.6, 0.7) > 0 and
		not a.confirm_visible(old, 600, frame) and not a.confirm_visible(second, 600, frame) and
		a.confirm_visible(next, 600, frame) and a.end(next) and a.advance_idle(604800600) and
		not "played" in a.export_memory() and a.export_trends().ends_with("\n1|0|1"))


func _run(p: PackedStringArray) -> String:
	_wait(func(): return _worker.ready)
	var mode := p[12]
	var ids := _ids(p[0])
	var actor := Direction.new("world", "slot", "actor", ids, _ids(p[1]), p[2] == "1", _ids(p[3]))
	ids[0] = "tampered"
	_check(actor.import_memory(p[8].replace("~", "\n"), p[9].replace("~", "\n"), 0))
	var scores: Variant = null
	if p[10] != "-":
		scores = {}
		for s: String in _ids(p[10]):
			var pair := s.split(":")
			scores[pair[0]] = int(pair[1])
	_entered = Semaphore.new()
	_prompt = ""
	_wire = p[11]
	var preview := Frame.new("actor", p[4], p[5], p[6], p[7], 7, mode != "deny", false)
	var turn := actor.begin(_worker, 0, preview, scores, 100 if mode == "wall" else 3500, p[13])
	var original := "" if turn == null else turn.prompt
	if scores != null:
		scores.clear()
	var result := ""
	if turn != null:
		turn.choices.clear()
		turn.prompt = "<tampered>"
		turn.generation = -1
		turn.expires_ms = 0
		if mode == "cancel":
			_wait(_entered.try_wait)
			_check(actor.end(turn) and not actor.end(turn))
			_wait(func(): return _worker.ready)
		elif mode == "wall":
			_wait(_entered.try_wait)
			OS.delay_msec(120)
			actor.tick(turn, 0, preview, 0.8, 0.4, 0.1, 0.6, 0.7)
			_wait(func(): return _worker.ready)
		else:
			_wait(func():
				if actor.status != "waiting":
					return true
				_check(actor.tick(turn, 0, preview, 0.8, 0.4, 0.1, 0.6, 0.7) == 0)
				return actor.status != "waiting")
			_check(not actor.confirm_visible(turn, 0, preview) and actor.weight == 0)
			if mode == "corrupt":
				_check(not actor.import_memory("wrong", actor.export_trends(), 0))
				_check(actor.begin(_worker, 0, preview) == null)
			if mode == "clear":
				_check(actor.clear_memory(0))
			var live := preview
			live.speaking = true
			if mode == "other":
				live.speaker = "other"
			if mode == "plot":
				live.plot = "changed"
			if mode == "revision":
				live.revision = 8
			live.allowed = mode != "veto"
			var now := 3500 if mode == "late" else 10
			_check(actor.tick(turn, now, live, NAN if mode == "pose" else 0.8, 0.4, 0.1, 0.6, 0.7,
				1, mode == "witness") == 0)
			if actor.status == "playing":
				result = actor.gesture
				_check(not actor.confirm_visible(turn, now, live))
				if mode == "rollback":
					actor.tick(turn, 0, live, 0.8, 0.4, 0.1, 0.6, 0.7)
				elif mode == "stopped":
					live.speaking = false
					actor.tick(turn, 80, live, 0.8, 0.4, 0.1, 0.6, 0.7)
				elif mode == "receipt_late":
					actor.tick(turn, 2010, live, 0.8, 0.4, 0.1, 0.6, 0.7)
				elif mode == "unseen":
					actor.tick(turn, 1600, live, 0.8, 0.4, 0.1, 0.6, 0.7)
				else:
					_check(actor.tick(turn, 80, live, 0.8, 0.4, 0.1, 0.6, 0.7) > 0)
					_check(not actor.confirm_visible(turn, 79, live))
					if mode == "hidden":
						live.allowed = false
					_check(actor.confirm_visible(turn, 80, live) == (mode != "hidden"))
					_check(not actor.confirm_visible(turn, 80, live))
	return "\t".join([actor.status, result, original, _prompt, actor.export_memory().replace("\n", "~"),
		actor.export_trends().replace("\n", "~")])


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var output := FileAccess.open(args[1], FileAccess.WRITE)
	_check(_worker.start_provider(_provider))
	_shared()
	output.store_line(Direction.Advisor.INSTRUCTIONS)
	for line in FileAccess.get_file_as_string(args[0]).split("\n", false):
		output.store_line(_run(line.split("\t")))
	output.close()
	_worker.close()
	print("DIRECTION_OK")
	quit()
