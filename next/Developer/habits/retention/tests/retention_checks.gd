extends SceneTree

const Actor := preload("gesture_retention.gd")
const Worker := Actor.Direction.Worker
const Ticket := Actor.Advisor.Ticket
var _f := Actor.Frame.new("keeper", "hall", "harbor", "grant", "soft", 3, true, true)
var _profile := FileAccess.get_file_as_string("res://profile.gch")
var _reply := ""
var _worker := Worker.new()


func _actor(weeks := true) -> Actor:
	return Actor.new("fen", "leaf", "keeper", ["nod", "flash"],
		["grant/soft"] if weeks else [], _profile, true)


func _provider(_ins: String, _prompt: String, n: int, _ms: int, _stop: Callable) -> String:
	return _reply if n == 1 else "invalid"


func _check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)


func _emit(tag: String, snapshot: String) -> void:
	print(tag + "=" + snapshot.replace("\n", "^"))


func _history_checks() -> void:
	var good := 0
	var bad := 0
	for line in FileAccess.get_file_as_string("res://history.tsv").split("\n", false):
		var fields := line.split("\t")
		var valid := fields[1] == "1"
		var moments := [] if fields[2].is_empty() else Array(fields[2].split(","))
		var a := Actor.new("fen", "leaf", "keeper", ["nod", "flash"], moments, _profile, true)
		if not moments.is_empty():
			moments[0] = "changed/soft"
		var text := fields[3].replace("^", "\n")
		_check(a.is_ready() and a.restore(text, 17, 27) == valid and a.is_ready() == valid and
			a.capture(17, 27) == (text if valid else ""), "history: " + fields[0])
		if valid:
			good += 1
		else:
			bad += 1
	print("history=", good, "/", bad)


func _tick(a: Actor, t: Ticket, now: int, still := false) -> float:
	return a.tick(t, now, _f, 0.8, 0.4, 0.1, 0.6, 0.7, 1, still)


func _act(a: Actor, now: int, id: String, witness := true) -> Ticket:
	_reply = '{"choice":0}' if id == "none" else '{"choice":1}'
	var t := a.begin(_worker, now, _f)
	_check(t != null and not a.confirm_visible(t, now, _f), "start")
	var deadline := Time.get_ticks_msec() + 3000
	while a.status == "waiting" and Time.get_ticks_msec() < deadline:
		_tick(a, t, now, id == "none" and witness)
		OS.delay_msec(1)
	if id == "none":
		_check(a.status == "still" and _tick(a, t, now, true) == 0, "still")
		return t
	_check(a.gesture == id and _tick(a, t, now + 80) > 0, "actual proposal " + id)
	_check(not a.confirm_visible(t, now + 81, _f), "wrong time")
	if witness:
		_check(a.confirm_visible(t, now + 80, _f) and
			not a.confirm_visible(t, now + 80, _f), "visible once")
	return t


func _initialize() -> void:
	_history_checks()
	_check(_worker.start_provider(_provider), "provider")
	var deadline := Time.get_ticks_msec() + 3000
	while not _worker.ready and Time.get_ticks_msec() < deadline:
		OS.delay_msec(1)
	var quiet := _actor()
	var idle := Actor.Frame.new("keeper", "hall", "harbor", "nothing", "soft", 2, true, true)
	_check(quiet.begin(_worker, 0, idle) == null and quiet.status == "no_candidate" and _worker.ready,
		"a local abstention must not ask the worker")
	var cue := _act(quiet, 100, "nod")
	_check(quiet.end(cue), "first request after abstention")
	var a := _actor()
	var first := _act(a, 0, "nod")
	var saved := a.capture(80, 27)
	_emit("first", saved)
	a.played[0] = "tampered"
	_check(a.played[0] == "nod" and a.capture(81, 27) == "" and a.end(first), "copy, tick, end")

	var b := _actor()
	_check(b.restore(saved, 100, 27) and b.capture(100, 27) == saved and
		b.begin(_worker, 100, _f) == null, "reload and cooldown")
	var next := _act(b, 2000, "flash", false)
	_check(not b.confirm_visible(first, 2080, _f) and not b.end(first) and
		b.confirm_visible(next, 2080, _f), "foreign callback")
	_emit("next", b.capture(2080, 28))
	_check(not b.restore(saved, 2080, 28) and not b.is_ready() and
		not b.confirm_visible(next, 2080, _f) and b.restore(saved, 0, 27), "checkpoint retry")

	var missed := _act(b, 2000, "flash", false)
	_check(b.end(missed) and not b.confirm_visible(missed, 2080, _f) and
		b.played.size() == 1, "unseen")
	var zero := _act(b, 4000, "none", false)
	_check(b.played.size() == 1 and _tick(b, zero, 4000, true) == 0, "unwitnessed")
	_act(b, 6000, "none")
	_emit("quiet", b.capture(6000, 29))
	_check(b.played.size() == 2 and b.played[1] == "none", "witnessed once")

	var queued := b.begin(_worker, 8000, _f)
	_check(queued != null and b.restore(saved, 0, 27) and _tick(b, queued, 8000, true) == 0 and
		b.capture(0, 27) == saved, "cancel on reload")
	deadline = Time.get_ticks_msec() + 3000
	while not _worker.ready and Time.get_ticks_msec() < deadline:
		OS.delay_msec(1)
	var pending := _act(b, 8000, "flash", false)
	var i := 0
	for line in FileAccess.get_file_as_string("res://bad.txt").split("\n", false):
		_check(not b.restore(line.replace("^", "\n"), 8080, 27) and not b.is_ready() and
			not b.confirm_visible(pending, 8080, _f) and b.capture(8080, 27) == "" and
			b.begin(_worker, 8080, _f) == null and b.restore(saved, 0, 27) and
			b.capture(0, 27) == saved, "malformed case " + str(i))
		i += 1
	print("bad=" + str(i))
	_emit("week", b.capture(604800000, 27))
	_check(b.played.size() == 1 and b.restore(b.capture(604800000, 27), 0, 27), "week reload")
	var boundary := b.capture(7 * 604800000 - 1, 27)
	_check(b.restore(boundary, 17, 27) and b.played.size() == 1, "64-bit age")
	_emit("expired", b.capture(18, 27))
	_check(b.played.is_empty() and b.capture(0, 27) == "" and not b.is_ready() and
		b.clear(0), "rollback")
	var late := _act(b, 0, "nod", false)
	_check(_tick(b, late, 2000) == 0 and not b.confirm_visible(late, 2000, _f) and
		b.status == "late" and b.played.is_empty(), "receipt deadline")

	var c := _actor(false)
	for j in 66:
		_act(c, j * 3000, "nod" if j % 2 == 0 else "flash")
	var ring := c.capture(195080, 30)
	_check(c.played.size() == 64 and c.restore(ring, 0, 30) and c.capture(0, 30) == ring and
		not b.restore(ring, 0, 30), "ring, no trends")
	_emit("ring", ring)
	_worker.close()
	quit()
