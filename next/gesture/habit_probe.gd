extends SceneTree
## Instrumented test only. Gameplay never runs this polling loop.

const Gate := preload("gesture_tendency.gd")
const Direction := Gate.Direction
const GESTURES := ["raise_finger", "touch_cuff", "tilt_head"]
const MOMENTS := ["corrects_record/firm", "notices_child/quiet", "explains_plan/calm",
	"enters_library/quiet", "warns_crowd/urgent"]
var worker := Direction.Worker.new()
var rows := PackedStringArray()
var traits := []


func _actor() -> Direction:
	return Direction.new("coast", "saveA", "curator", GESTURES, MOMENTS, true, traits)


func _line(i: int, speaking := false) -> Direction.Frame:
	var fields := str(MOMENTS[i % MOMENTS.size()]).split("/")
	return Direction.Frame.new("curator", "museum", "map_found", fields[0], fields[1], i, true, speaking)


func _run() -> String:
	var args := OS.get_cmdline_user_args()
	var start := Time.get_ticks_msec()
	if args.size() != 3 or not worker.start(args[0], args[1]):
		return "local start"
	while not worker.ready and worker.error.is_empty() and Time.get_ticks_msec() - start < 45000:
		OS.delay_msec(2)
	if not worker.ready:
		return "load"
	rows.append("load\t%d" % (Time.get_ticks_msec() - start))
	if args[2] == "habit":
		traits = ["expressive", "raises_finger_to_explain"]
	var actor := _actor()
	var played := []
	var allowed := {"raise_finger": 5, "touch_cuff": 5}
	for n in 7:
		var scores := {"raise_finger": 600, "touch_cuff": 700 if n == 3 else 500, "tilt_head": 1000}
		var plan := Gate.choose(GESTURES, scores, allowed, played, 6000, 500, 300)
		if plan.candidate != GESTURES[1 if n == 3 else 0]:
			return "permission"
		var at := n * 30000
		start = Time.get_ticks_msec()
		var ticket := plan.begin(actor, worker, at, _line(n))
		if ticket == null:
			return "ticket"
		while actor.status == "waiting" and Time.get_ticks_msec() - start < plan.ttl_ms:
			actor.tick(ticket, at + Time.get_ticks_msec() - start, _line(n), 0.7,0.4,0.2,0.6,0.8)
			if actor.status == "waiting":
				OS.delay_msec(1)
		if actor.status != "prepared":
			return "no timely reply: " + actor.status
		var ms := Time.get_ticks_msec() - start
		var now := at + ms
		if n == 6:
			var before := actor.export_memory()
			if actor.tick(ticket, now, _line(n + 1, true), 0.7,0.4,0.2,0.6,0.8) != 0.0 \
					or actor.confirm_visible(ticket, now, _line(n,true)) or before != actor.export_memory():
				return "stale"
			rows.append(plan.candidate + "\tinterrupted\t%d\t0" % ms)
			break
		actor.tick(ticket, now, _line(n,true), 0.7,0.4,0.2,0.6,0.8,1,true)
		var peak := 0
		if actor.status == "playing":
			if actor.gesture != plan.candidate:
				return "wrong pose"
			for dt in range(16, 257, 16):
				var pose := actor.tick(ticket, now + dt, _line(n,true), 0.7,0.4,0.2,0.6,0.8)
				if not (pose >= 0.0 and pose <= 1.0):
					return "pose range"
				peak = maxi(peak, roundi(pose * 10000))
				if pose > 0.0 and actor.status == "playing" and not actor.confirm_visible(ticket, now + dt, _line(n,true)):
					return "synthetic receipt"
			if peak < 1:
				return "empty gesture"
		elif actor.status != "still":
			return "invalid answer"
		played.append(plan.candidate if peak > 0 else "none")
		rows.append("%s\t%s\t%d\t%d" % [plan.candidate, played[n], ms, peak])
		if n == 3:
			var recent := actor.export_memory()
			var trends := actor.export_trends()
			actor = _actor()
			if not actor.import_memory(recent, trends, now + 500):
				return "reload"
			if actor.export_memory() != recent or actor.export_trends() != trends:
				return "changed memory"
	return ""


func _initialize() -> void:
	var failure := _run()
	worker.close()
	if not failure.is_empty():
		push_error(failure)
		quit(1)
		return
	var file := FileAccess.open("res://probe.tsv", FileAccess.WRITE)
	file.store_string("\n".join(rows) + "\n")
	file.close()
	print("HABIT_PROBE_OK")
	quit(0)
