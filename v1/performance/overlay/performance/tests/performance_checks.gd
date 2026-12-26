extends SceneTree

const Actor := preload("res://addons/gamecue_reader/gesture_performance.gd")
const Frame := Actor.Frame
const Worker := Actor.Worker
const Ticket := Actor.Advisor.Ticket
const LIFT := "index_raise"
const NOD := "small_nod"
const WEEK := 604800000
const CATALOG := [NOD, LIFT]
const MOMENTS := ["explain/emphatic"]
const HANDS := {LIFT:900, NOD:700}
const SCORE := {LIFT:850}
var _profile := FileAccess.get_file_as_string("res://samples/studio.gch")
var _cases := 0
var _trace := PackedStringArray()
var _worker := Worker.new()


func _check(value: bool, label: String) -> void:
	if not value:
		push_error(label)
	_cases += 1


func _line(version: int, speaking := true, plot := "lost_property", speaker := "ling", allowed := true) -> Frame:
	return Frame.new(speaker, "shop", plot, "explain", "emphatic", version, allowed, speaking)


func _make(local := true, gap := 0, strength := 1000, soften := 120, speaker := "ling") -> Actor:
	var s := Actor.Settings.new()
	s.local_only = local
	s.cooldown_ms = gap
	s.strength = strength
	s.soften = soften
	return Actor.new("fen", "leaf", speaker, CATALOG, MOMENTS, _profile, true, ["expressive"], s)


func _tick(a: Actor, t: Ticket, ms: int, f: Frame, allow := true, still := false) -> float:
	return a.tick(t, ms, f, allow, 0.89, 0.55, 0.14, 0.42, 0.85, 1, still)


func _first(a: Actor, version: int, ms := 0) -> float:
	var f := _line(version)
	var t := a.begin(null, ms, f, HANDS, 4000, "", "", [], SCORE)
	_tick(a, t, ms, f)
	return _tick(a, t, ms + 80, f)


func _local() -> String:
	var f := _line(1)
	var a := _make()
	_check(a.is_ready() and a.status == "idle" and not _make(true, 60001).is_ready()
		and not _make(true, 0, 0).is_ready(), "settings")
	var t := a.begin(null, 0, f, HANDS, 4000, "three_rings")
	_check(t != null and a.status == "prepared" and a.review_choice == -1
		and a.candidate == LIFT and a.gesture == "", "local proposal")
	_check(_tick(a, t, 0, f) == 0 and not a.confirm_visible(t, 0, f, true), "zero is not visible")
	for ms: int in [40, 80, 150, 250, 420, 560, 1000]:
		var weight := _tick(a, t, ms, f)
		_trace.append(str(roundi(weight * 1000000.0)))
		if ms != 80:
			continue
		_check(a.played.is_empty() and weight > 0 and not a.confirm_visible(t, 79, f, true), "no implied receipt")
		_check(a.confirm_visible(t, 80, f, true) and not a.confirm_visible(t, 80, f, true), "single receipt")
		_check(a.capture(81, 7) == "", "save on sampled frame")
		var saved := a.capture(80, 7)
		_check(saved.contains("played|0|") and a.played == [LIFT], "record visible pose")
		var file := FileAccess.open("res://saved.gchs", FileAccess.WRITE)
		file.store_string(saved)
		file.close()
	_check(a.weight == 0 and a.status == "finished", "rest")
	var snapshot := FileAccess.get_file_as_string("res://saved.gchs")
	print("checkpoint=" + snapshot.replace("\n", "^"))
	var old := Actor.Retention.new("fen", "leaf", "ling", CATALOG, MOMENTS, _profile, true)
	_check(old.restore(snapshot, 12, 7) and old.capture(12, 7) == snapshot, "legacy load")
	_check(a.restore(old.capture(12, 7), 0, 7) and a.capture(0, 7) == snapshot, "legacy import")
	_check(a.begin(null, 1799, f, HANDS, 4000, "", "", [], SCORE) == null and a.status == "cooldown",
		"decision gap")
	var cool := _make(true, 5000)
	_check(cool.restore(snapshot, 0, 7) and cool.begin(null, 4900, f, HANDS, 4000, "", "", [], SCORE) == null
		and cool.status == "cooldown", "extra gap survives reload")
	var lower := _first(cool, 2, 5000)
	var regular := _first(_make(), 2)
	_check(lower > 0 and lower < regular and lower > 0.85 * regular, "recent accent attenuation")
	_check(absf(_first(_make(true, 0, 500), 2) * 2 - regular) < 0.000001, "strength")
	_check(absf(_first(_make(), 1) - regular) > 0.0001, "revision changes accent")
	_check(cool.restore(snapshot, 0, 7) and _first(cool, 2, 60000) == regular, "full recovery")
	_check(cool.restore(snapshot, 0, 7) and cool.capture(8 * WEEK, 8) != "" and cool.played.is_empty(), "eight weeks")
	_check(not cool.restore(snapshot, 0, 8) and not cool.is_ready() and cool.capture(0, 8) == "", "wrong checkpoint")
	_check(not cool.restore(FileAccess.get_file_as_string("res://invalid.gchs"), 0, 7), "resealed inconsistent save")
	_check(cool.clear(12) and cool.capture(11, 7) == "" and not cool.is_ready() and cool.clear(1), "clock reversal")
	return snapshot


func _reserve_and_replays() -> void:
	var a := _make()
	var preview := _line(2, false)
	var speaking := _line(2)
	var t := a.begin(null, 0, preview, HANDS, 1000)
	_check(t != null and _tick(a, t, 340, speaking) == 0 and a.status == "playing", "on-time accent")
	var sample := _tick(a, t, 360, speaking)
	_check(sample > 0 and a.status == "playing", "first visible sample inside pose reserve")
	_check(a.begin(null, 0, preview, HANDS, 1000) == null
		and a.begin(null, 0, _line(1, true, "lost_property", "ling", false), HANDS, 1000) == null
		and a.begin(null, 5000, _line(3, true, "lost_property", "mei"), HANDS, 1000) == null
		and a.is_ready() and a.weight == sample and a.status == "playing", "stale onsets leave pose and clock intact")
	_check(a.confirm_visible(t, 360, speaking, true) and a.played.size() == 1, "receipt inside reserve")
	speaking.allowed = false
	_check(a.begin(null, 361, speaking, HANDS, 1000) == null and a.weight == 0
		and a.status == "interrupted" and not a.end(t), "same revision revokes a visible pose")
	t = a.begin(null, 2400, _line(3), HANDS, 1000, "", "", [], SCORE)
	_check(t != null and a.begin(null, 2400, _line(3), {NOD:700}, 1000) == null
		and a.status == "interrupted" and not a.end(t), "same revision removes candidate permission")
	t = a.begin(null, 3000, _line(4), HANDS, 1000, "", "", [], SCORE)
	_check(t != null and a.begin(null, 3000, _line(4, true, "changed"), HANDS, 1000) == null
		and a.status == "interrupted" and not a.end(t), "same revision changes context")
	t = a.begin(null, 3600, _line(5), HANDS, 1000, "", "", [], SCORE)
	_tick(a, t, 3940, _line(5))
	_check(_tick(a, t, 4600, _line(5)) == 0 and a.status == "late" and a.played.size() == 1,
		"pose reserve never extends the actual line")
	t = a.begin(null, 4800, _line(6), HANDS, 4000, "", "", [], SCORE)
	_tick(a, t, 4800, _line(6))
	_check(_tick(a, t, 6800, _line(6)) == 0 and a.status == "late" and a.played.size() == 1,
		"first receipt still expires after 2000 ms")


func _gates() -> void:
	var a := _make()
	var f := _line(1)
	var blocked := {LIFT:0, NOD:1000}
	var equal := {LIFT:650, NOD:650}
	_check(a.begin(null, 0, f, blocked, 4000) == null and a.status == "blocked", "hand occupied")
	_check(a.begin(null, 1, _line(2), HANDS, 769) == null and a.status == "budget", "reserve")
	_check(a.begin(null, 2, _line(3), HANDS, 4000, "", "", [], {}) == null
		and a.status == "no_candidate", "explicit abstention")
	_check(a.begin(null, 3, _line(4), equal, 4000, "", "", [], equal) == null and a.status == "tie", "tie")
	f = _line(5)
	var t := a.begin(null, 4, f, blocked, 4000, "", "", [], equal)
	_check(t != null and a.candidate == NOD, "host score alternative")
	_tick(a, t, 4, f)
	_check(_tick(a, t, 84, f) > 0 and not a.confirm_visible(t, 84, f, false)
		and a.status == "interrupted" and a.weight == 0 and a.played.is_empty(), "revoked before render")
	_check(a.begin(null, 650, f, HANDS, 4000) == null, "once per revision")
	f = _line(6)
	t = a.begin(null, 650, f, HANDS, 4000)
	_tick(a, t, 650, f)
	_check(_tick(a, t, 730, f, false) == 0 and a.status == "interrupted", "revoked during movement")
	f = _line(7)
	t = a.begin(null, 1300, f, HANDS, 4000)
	_tick(a, t, 1300, f)
	_check(_tick(a, t, 2800, f) == 0 and a.status == "unseen" and a.played.is_empty(), "hidden")
	f = _line(8)
	t = a.begin(null, 3000, f, HANDS, 4000)
	f.plot = "other"
	_check(_tick(a, t, 3020, f) == 0 and a.status == "interrupted", "mutable context changed")
	var active := a.begin(null, 3600, _line(9), HANDS, 4000)
	_check(not a.end(t) and _tick(a, t, 5, f) == 0 and a.is_ready() and a.end(active), "stale callbacks")
	var b := _make(false)
	_check(b.begin(null, 0, _line(1), HANDS, 4000) == null and b.status == "unavailable", "no fallback")
	_check(a.begin(null, 4500, _line(10), {LIFT:true}, 4000) == null and a.status == "invalid", "typed priority")
	t = a.begin(null, 5100, _line(11), HANDS, 4000)
	_check(t != null and a.tick(t, 5100, _line(11), 1, 1, 1, 1, 1, 1) == 0
		and a.status == "interrupted", "truthy non-boolean permission")
	var repeated := _make()
	for i in 2:
		f = _line(i + 1)
		var ms := i * 2500
		var line := repeated.begin(null, ms, f, HANDS, 4000)
		_tick(repeated, line, ms, f)
		_check(_tick(repeated, line, ms + 80, f) > 0 and repeated.gesture == LIFT
			and repeated.confirm_visible(line, ms + 80, f, true) and repeated.end(line), "confirmed repetition")
	var continued := _make()
	_check(continued.restore(repeated.capture(5000, 2), 0, 2), "resume after two lifts")
	continued.begin(null, 0, _line(3), HANDS, 4000)
	_check(continued.candidate != LIFT and continued.played.size() == 2, "GCH1 suppresses a third lift")


static func _decide(instruction: String, prompt: String, count: int, budget: int, stop: Callable) -> String:
	if (count != 1 or budget < 1 or instruction != Actor.Advisor.INSTRUCTIONS
			or not prompt.contains('"choices":["index_raise"]') or not prompt.contains('"traits":["expressive"]')
			or prompt.contains("leaf") or prompt.contains("ling") or prompt.contains("private")):
		return ""
	if prompt.contains('"plot":"after_week"') and (not prompt.contains(
			'"weeks_same_beat_tone_weight":{"none":0,"index_raise":7}') or not prompt.contains('"recent":[]')):
		return ""
	if prompt.contains('"plot":"lost_property"') and not prompt.contains('"id":"three_rings"'):
		return ""
	if prompt.contains('"plot":"malformed"'):
		return '{"choice":1,"grant":true}'
	if prompt.contains('"plot":"wait"'):
		while not stop.call():
			OS.delay_msec(1)
	return Actor.ZERO if prompt.contains('"plot":"decline"') else Actor.ONE


func _ready_worker() -> void:
	var end_ms := Time.get_ticks_msec() + 2500
	while not _worker.ready and Time.get_ticks_msec() < end_ms:
		OS.delay_msec(1)
	_check(_worker.ready, "worker timeout")


func _poll(a: Actor, t: Ticket, ms: int, f: Frame, witness := false) -> void:
	var end_ms := Time.get_ticks_msec() + 2500
	while a.status == "waiting" and Time.get_ticks_msec() < end_ms:
		_tick(a, t, ms, f, true, witness)
		OS.delay_msec(1)
	_check(a.status != "waiting", "reply timeout")


func _shared_jobs(snapshot: String) -> void:
	var f := _line(1, true, "next", "mei")
	for i in 3:
		var waiting := _line(1, true, "decline" if i == 2 else "wait")
		var a := _make(false)
		var b := _make(false, 0, 1000, 120, "mei")
		_check(not b.restore(snapshot, 0, 7) and not b.is_ready() and b.clear(0), "reject another actor's save")
		var old := a.begin(_worker, 0, waiting, HANDS, 4000, "", "", [], SCORE)
		_check(old != null and _worker.busy, "first borrower")
		# A host takeover can precede the old component's last callback.
		if i == 2:
			var until := Time.get_ticks_msec() + 2500
			var taken := _worker.poll()
			while taken == null and Time.get_ticks_msec() < until:
				OS.delay_msec(1)
				taken = _worker.poll()
			_check(taken != null and taken.wire == Actor.ZERO, "host collected the old veto")
		else:
			_worker.cancel()
		_ready_worker()
		var current := b.begin(_worker, 0, f, HANDS, 4000, "", "", [], SCORE)
		_check(current != null and _worker.busy, "new borrower")
		if i == 0:
			_check(a.restore(snapshot, 0, 7) and _worker.busy, "old restore cannot cancel new job")
		else:
			_check(_tick(a, old, 1, waiting) == 0 and a.status == "interrupted"
				and a.review_choice == -1 and _worker.busy, "old poll cannot consume new reply")
		_poll(b, current, 3340, f)
		_check(b.status == "playing" and b.review_choice == 1 and _tick(b, current, 3360, f) > 0
			and b.confirm_visible(current, 3360, f, true) and b.played == [LIFT] and b.end(current),
			"new review owns the receipt inside reserve")


func _reload_and_revoke(snapshot: String) -> void:
	var a := _make(false)
	var f := _line(9, true, "wait")
	var old := a.begin(_worker, 0, f, HANDS, 4000, "", "", [], SCORE)
	_check(old != null and a.restore(snapshot, 0, 7) and not _worker.busy, "release pending job on restore")
	_ready_worker()
	var next := _line(9, true, "next")
	var current := a.begin(_worker, 2000, next, HANDS, 4000, "", "", [], SCORE)
	_check(current != null and not a.end(old) and _tick(a, old, 0, f) == 0
		and a.status == "waiting" and _worker.busy, "same revision after reload has a new ticket")
	_poll(a, current, 2000, next)
	_check(a.review_choice == 1 and _tick(a, current, 2080, next) > 0
		and not a.confirm_visible(old, 2080, next, true) and a.confirm_visible(current, 2080, next, true)
		and a.played.size() == 2 and a.end(current), "only the new ticket can add a receipt")
	f = _line(10, true, "wait")
	current = a.begin(_worker, 4000, f, HANDS, 4000, "", "", [], SCORE)
	var blocked := {LIFT:0, NOD:700}
	_check(current != null and a.begin(_worker, 4000, f, blocked, 4000) == null
		and not _worker.busy and a.status == "interrupted" and not a.end(current), "zero priority cancels pending review")
	_ready_worker()
	_check(a.begin(_worker, 4600, f, HANDS, 4000) == null and _worker.ready,
		"a revoked revision cannot submit again")


func _frozen_clock() -> void:
	# Two 120 ms start budgets. Only the background request has a wall-clock deadline.
	var local := _make()
	var remote := _make(false)
	var f := _line(1, true, "wait")
	var pose := local.begin(null, 0, f, HANDS, 770, "", "", [], SCORE)
	var review := remote.begin(_worker, 0, f, HANDS, 770, "", "", [], SCORE)
	_check(pose != null and review != null, "minimum start budget")
	OS.delay_msec(170)
	_check(_tick(remote, review, 0, f) == 0 and remote.status == "late"
		and remote.review_choice == -1 and not _worker.busy, "review wall timeout on a frozen clock")
	_check(_tick(local, pose, 0, f) == 0 and _tick(local, pose, 80, f) > 0 and local.end(pose),
		"a local pose follows simulation time")


func _review(snapshot: String) -> void:
	_check(_worker.start_provider(_decide), "launch")
	_ready_worker()
	var a := _make(false)
	var f := _line(1, false)
	var t := a.begin(_worker, 0, f, HANDS, 4000, "three_rings", "private", ["private"])
	_check(t != null and a.status == "waiting", "one offer")
	if t == null:
		return
	_check(a.begin(_worker, 0, f, HANDS, 4000, "three_rings", "private", ["private"]) == null
		and a.begin(_worker, 0, _line(0), HANDS, 4000) == null
		and a.begin(_worker, 0, _line(8, true, "lost_property", "mei"), HANDS, 4000) == null
		and a.status == "waiting" and _worker.busy, "duplicate, older and foreign onsets while waiting")
	t.choices = ["small_nod"]
	t.prompt = "forged"
	_poll(a, t, 0, f)
	for i in 90:
		_tick(a, t, i, f)
	_check(a.status == "prepared" and a.review_choice == 1 and a.gesture == "" and _worker.ready,
		"release during preview")
	var b := _make(false)
	var wait := _line(1, true, "wait")
	var busy := b.begin(_worker, 0, wait, HANDS, 4000, "", "", [], SCORE)
	_check(busy != null and _worker.busy, "shared reviewer borrowed")
	_check(_make(false).begin(_worker, 0, f, HANDS, 4000) == null and _worker.busy, "busy no steal")
	f = _line(1)
	_check(_tick(a, t, 90, f) == 0 and _tick(a, t, 170, f) > 0 and a.gesture == LIFT
		and a.confirm_visible(t, 170, f, true) and a.end(t) and _worker.busy, "mapped index and release")
	_check(b.restore(snapshot, 0, 7) and not _worker.busy and _tick(b, busy, 100, wait) == 0, "reload cancels")
	_ready_worker()
	f = _line(1, true, "after_week")
	t = b.begin(_worker, WEEK, f, HANDS, 4000, "", "", [], SCORE)
	_poll(b, t, WEEK, f)
	_check(b.gesture == LIFT and b.end(t), "weekly context projection")
	for i in 3:
		var actor := _make(false)
		var witness := i == 1
		f = _line(1, true, "malformed" if i == 2 else "decline")
		t = actor.begin(_worker, 0, f, HANDS, 4000, "", "", [], SCORE)
		_poll(actor, t, 0, f, witness)
		_check(actor.review_choice == (-1 if i == 2 else 0)
			and actor.status == ("invalid" if i == 2 else "still") and actor.played.size() == int(witness)
			and actor.gesture == "" and actor.weight == 0, "only witnessed stillness enters memory")
		_check(actor.played == ["none"] if witness else not actor.capture(0, 9).contains("none|"), "veto history")
	var slow := _make(false)
	t = slow.begin(_worker, 0, wait, HANDS, 1000, "", "", [], SCORE)
	_check(t != null and _tick(slow, t, 350, wait) == 0 and slow.status == "late"
		and slow.played.is_empty() and not _worker.busy, "exact deadline")
	_ready_worker()
	_shared_jobs(snapshot)
	_reload_and_revoke(snapshot)
	_frozen_clock()


func _initialize() -> void:
	var saved := _local()
	_reserve_and_replays()
	_gates()
	_review(saved)
	_worker.close()
	print("PERFORMANCE PASS ", _cases, " ", ",".join(_trace))
	quit()
