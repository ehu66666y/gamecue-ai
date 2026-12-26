extends SceneTree

const Actor := preload("gesture_performance.gd")
const Frame := Actor.Frame
const Ticket := Actor.Advisor.Ticket
const LIFT := "index_raise"
const NOD := "small_nod"
const HANDS := {LIFT: 1, NOD: 1000}
var _profile := FileAccess.get_file_as_string("res://studio.gch")
var _worker := Actor.Worker.new()
var _failed := false


func _make(local := false, gap := 0, allow_repeat := true) -> Actor:
	var settings := Actor.Settings.new()
	settings.local_only = local
	settings.cooldown_ms = gap
	return Actor.new("port", "slot", "lin", [NOD, LIFT], ["explain/clear"], _profile, allow_repeat, ["alert"], settings)


func _line(revision: int, plot := "bell", speaking := true, who := "lin", allowed := true) -> Frame:
	return Frame.new(who, "lock", plot, "explain", "clear", revision, allowed, speaking)


func _check(ok: bool, label: String) -> void:
	if not ok:
		_failed = true
		push_error(label)


func _ready_worker() -> void:
	var limit := Time.get_ticks_msec() + 3000
	while not _worker.ready and Time.get_ticks_msec() < limit:
		OS.delay_msec(1)
	_check(_worker.ready, "worker still busy")


static func _decide(instructions: String, prompt: String, count: int, budget: int, stop: Callable) -> String:
	var expected := NOD if prompt.contains('"plot":"other_pose"') else LIFT
	if (count != 1 or budget <= 0 or instructions != Actor.Advisor.INSTRUCTIONS
			or not prompt.contains('"choices":["%s"]' % expected)):
		return ""
	if prompt.contains('"plot":"wait"'):
		while not stop.call():
			OS.delay_msec(1)
	if prompt.contains('"plot":"bell"') and not prompt.contains('"id":"two_beats"'):
		return ""
	if prompt.contains('"plot":"again"') and not prompt.contains(
			'"weeks_same_beat_tone_weight":{"none":0,"index_raise":8}'):
		return ""
	if prompt.contains('"plot":"bad"'):
		return '{"choice":2}'
	return Actor.ZERO if prompt.contains('"plot":"quiet"') else Actor.ONE


func _tick(a: Actor, t: Ticket, ms: int, f: Frame, allowed := true, witness := false) -> float:
	return a.tick(t, ms, f, allowed, 0.89, 0.55, 0.14, 0.42, 0.85, 1, witness)


func _settle(a: Actor, t: Ticket, ms: int, f: Frame, witness := false) -> void:
	var limit := Time.get_ticks_msec() + 3000
	while a.status == "waiting" and Time.get_ticks_msec() < limit:
		_tick(a, t, ms, f, true, witness)
		OS.delay_msec(1)
	_check(t != null and a.status != "waiting", "no vote")


func _gates() -> void:
	var a := _make()
	var tests := [
		[null, HANDS, "invalid"], ["", HANDS, "invalid"], ["none", HANDS, "invalid"],
		["still", HANDS, "invalid"], ["INDEX_RAISE", HANDS, "invalid"], ["unknown", HANDS, "invalid"],
		[true, HANDS, "invalid"], [1, HANDS, "invalid"], [&"index_raise", HANDS, "invalid"],
		[LIFT, {LIFT: 1, "unknown": 2}, "invalid"], [LIFT, {NOD: 1000}, "blocked"],
		[LIFT, {LIFT: 0, NOD: 1000}, "blocked"], [LIFT, {LIFT: 1001}, "invalid"],
		[LIFT, {LIFT: true}, "invalid"], [LIFT, {"INDEX_RAISE": 9}, "invalid"], [LIFT, HANDS, "budget"]]
	for i in tests.size():
		var row: Array = tests[i]
		var f := _line(i + 1)
		var ms := 769 if row[2] == "budget" else 4000
		_check(a.begin_cue(_worker, 0, f, row[0], row[1], ms) == null and a.status == row[2]
			and a.begin_cue(_worker, 0, f, LIFT, HANDS, 4000) == null and a.candidate.is_empty()
			and a.review_choice == -1 and _worker.ready, "skip or replay %d" % i)
	_check(a.begin_cue(_worker, 0, _line(30, "bell", true, "lin", false), LIFT, HANDS, 4000) == null
		and a.status == "guarded", "host disallowed")
	_check(a.begin_cue(null, 0, _line(31), LIFT, HANDS, 4000) == null and a.status == "unavailable", "missing reviewer")
	var local := _make(true)
	_check(local.begin_cue(_worker, 0, _line(1), LIFT, HANDS, 4000) == null and local.status == "unavailable"
		and local.begin(null, 0, _line(1), HANDS, 4000, "", "", [], HANDS) == null and _worker.ready, "local fallback")
	_check(local.begin(null, 0, _line(2), HANDS, 4000, "", "", [], HANDS) != null
		and local.status == "prepared" and local.candidate == NOD, "ordinary local behavior")


func _observations() -> void:
	var a := _make()
	_check(a.witness(0, _line(0, "pier", false), "fog_lifts") and a.status == "observed"
			and a.played.is_empty() and a.weight == 0 and _worker.ready, "silent witness")
	_check(not a.witness(9000, _line(0), "duplicate") and not a.witness(9000, _line(1, "x", true, "other"), "foreign")
			and not a.witness(1, _line(1, "x", true, "lin", false), "forbidden") and not a.witness(1, _line(1), "retry")
			and not a.witness(2, _line(2), "not a marker") and not a.witness(3, _line(3), 3), "invalid witness")
	var save := a.capture(4, 17)
	_check(save.contains("|fog_lifts") and not save.contains("foreign") and not save.contains("forbidden")
			and not save.contains("duplicate") and not save.contains("retry"), "only observed")
	var b := _make()
	_check(b.restore(save, 4, 17) and b.capture(4, 17) == save, "observation round trip")
	var f := _line(4, "wait")
	var t := b.begin_cue(_worker, 2000, f, LIFT, HANDS, 3000)
	_check(t != null and t.prompt.contains("fog_lifts") and not b.witness(9000, _line(3), "old")
			and b.status == "waiting", "stale witness")
	_check(b.witness(2010, _line(5), "gull") and b.status == "observed" and b.candidate.is_empty()
			and _tick(b, t, 2011, f) == 0 and b.played.is_empty(), "new witness revokes prior")
	_ready_worker()
	_check(b.begin_cue(_worker, 2020, _line(5), LIFT, HANDS, 3000) == null, "retired witness")
	_check(b.clear(2021) and not b.capture(2021, 18).contains("fog_lifts"), "forget witness")
	_check(not b.witness(1, _line(7), "time") and not b.is_ready(), "witness clock reversal")


func _interruptions() -> void:
	var f := _line(3, "wait")
	var score := {LIFT: 1000}
	for i in 10:
		_ready_worker()
		var a := _make()
		var t := (a.begin(_worker, 0, f, HANDS, 1000, "", "", [], score) if i == 0
			else a.begin_cue(_worker, 0, f, LIFT, HANDS, 1000))
		_check(t != null and a.candidate == LIFT and _worker.busy and a.status == "waiting", "submission")
		var b := _make()
		_check(b.begin_cue(_worker, 0, f, LIFT, HANDS, 1000) == null and b.status == "unavailable", "busy")
		_check(a.begin_cue(_worker, 9000, _line(2), null, null, 0) == null
			and a.begin_cue(_worker, 9000, _line(4, "bell", true, "other"), "", null, 0) == null
			and a.status == "waiting" and _worker.busy, "stale onset")
		if i != 0:
			_check(a.begin_cue(_worker, 9000, f, LIFT, HANDS, 4000) == null
				and a.status == "waiting" and _worker.busy, "duplicate")
		match i:
			0: a.begin_cue(_worker, 1, f, LIFT, HANDS, 1000)
			1: a.begin(_worker, 1, f, HANDS, 1000, "", "", [], score)
			2: a.begin_cue(_worker, 1, f, NOD, HANDS, 1000)
			3: a.begin_cue(_worker, 1, f, null, HANDS, 1000)
			4: a.begin_cue(_worker, 1, f, LIFT, {LIFT: 0}, 1000)
			5: a.begin_cue(_worker, 1, f, LIFT, {LIFT: 1, "other": 1}, 1000)
			6: a.begin_cue(_worker, 1, _line(3, "new"), LIFT, HANDS, 1000)
			7: _tick(a, t, 1, f, false)
			8: _tick(a, t, 350, f)
			9: a.begin_cue(_worker, 1, _line(4), "bad", HANDS, 1000)
		var expected := "late" if i == 8 else ("invalid" if i == 9 else "interrupted")
		_check(a.status == expected and not _worker.busy and a.candidate == "" and a.weight == 0
			and a.played.is_empty() and not a.end(t)
			and a.begin_cue(_worker, 1, f, LIFT, HANDS, 1000) == null, "retired %d" % i)
	_ready_worker()


func _visible() -> String:
	var a := _make()
	var f := _line(1, "bell", false)
	var t := a.begin_cue(_worker, 0, f, LIFT, HANDS, 4000, "two_beats")
	_settle(a, t, 0, f)
	_check(a.status == "prepared" and a.review_choice == 1 and a.weight == 0 and a.played.is_empty(),
		"no early movement")
	f = _line(1)
	_check(_tick(a, t, 0, f) == 0 and _tick(a, t, 80, f) > 0 and a.gesture == LIFT
		and not a.confirm_visible(t, 79, f, true) and a.played.is_empty(), "pose requires render")
	_check(a.confirm_visible(t, 80, f, true) and not a.confirm_visible(t, 80, f, true)
		and a.played == [LIFT], "one visible receipt")
	var save := a.capture(80, 4)
	_check(a.begin_cue(_worker, 80, f, NOD, HANDS, 4000) == null and a.status == "interrupted"
		and a.weight == 0 and a.played == [LIFT], "stop visible pose")
	var b := _make(false, 5000)
	_check(b.restore(save, 0, 4) and b.begin_cue(_worker, 4999, f, LIFT, HANDS, 4000) == null
		and b.status == "cooldown", "restored cooldown")
	f = _line(2, "again")
	var strict := _make(false, 0, false)
	_check(strict.restore(save, 0, 4) and strict.begin_cue(_worker, 2500, f, LIFT, HANDS, 4000) == null
		and strict.status == "cooldown" and _worker.ready, "actor excludes the pose despite permission")
	t = b.begin_cue(_worker, 5000, f, LIFT, HANDS, 4000)
	_settle(b, t, 5000, f)
	_check(b.gesture == LIFT and _tick(b, t, 5080, f) > 0 and not b.confirm_visible(t, 5080, f, false)
		and b.status == "interrupted" and b.played == [LIFT], "weekly context and revoked draw")
	var hidden := _make()
	f = _line(1, "other_pose")
	t = hidden.begin_cue(_worker, 0, f, NOD, {LIFT: 1000, NOD: 1}, 4000)
	_settle(hidden, t, 0, f)
	_check(hidden.gesture == NOD and _tick(hidden, t, 80, f) > 0 and _tick(hidden, t, 1500, f) == 0
		and hidden.status == "unseen" and hidden.played.is_empty(), "first catalog pose, no draw")
	return save.right(64)


func _initialize() -> void:
	_check(_worker.start_provider(_decide), "startup")
	_ready_worker()
	_gates()
	_observations()
	_interruptions()
	for i in 3:
		var a := _make()
		var f := _line(1, "bad" if i == 0 else "quiet")
		var t := a.begin_cue(_worker, 0, f, LIFT, HANDS, 4000)
		_settle(a, t, 0, f, i == 2)
		_check(a.weight == 0 and a.gesture.is_empty() and a.played == (["none"] if i == 2 else [])
			and a.status == ("invalid" if i == 0 else "still") and a.review_choice == (-1 if i == 0 else 0), "veto")
	var digest := _visible()
	_worker.close()
	if not _failed:
		print("CUE PASS ", digest)
	quit(1 if _failed else 0)
