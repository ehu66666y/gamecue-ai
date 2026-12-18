extends SceneTree
## End-to-end contract replay, using real addon receipts and simulated writes.

const Room := preload("res://addons/gamecue_reader/coop/claims/claim_room.gd")
const Journal := preload("res://addons/gamecue_reader/coop/evidence/clue_journal.gd")
const Budget := preload("res://addons/gamecue_reader/coop/budget/observation_budget.gd")
const Sight := preload("res://addons/gamecue_ai/perception.gd")
const NAMES := ["", "lei", "ami"]
const VERBS := {"index": ["index", "编目"]}
const CASES := ["commit", "stop", "covered", "replaced", "permission", "lost_ack", "stop_in_guard", "reload",
		"expired", "scene", "peer_view", "topic", "duplicate", "moved", "deny_confirmation", "stop_before_award",
		"withdrawal", "stale_frame", "replace_at_guard", "close_at_guard", "twin", "missed_round", "reobserve", "before_start"]

var mode: int
var reverse: bool
var expected: int
var zh: bool
var room: Room
var journals := []
var budget: Budget
var seq := []
var views := []
var displays := []
var observations: int
var guards: int
var effects: int
var began: bool
var verified: bool
var failures := 0


func _initialize() -> void:
	run.call_deferred()


func require(ok: bool, reason: String) -> void:
	if not ok:
		if failures < 8:
			printerr("case ", CASES[mode], " / ", str([reverse, expected, zh]), " / ", reason)
		failures += 1


func start(epoch: int) -> void:
	room = Room.new(epoch, 2, 2)
	var session := Journal.Session.new(17)
	journals = [null, null, null]
	for i in [1,2]:
		require(room.register(i, NAMES[i], VERBS), "bind")
		require(budget.bind(epoch, i, 1, 1), "budget binding")
		journals[i] = Journal.new(23, i, 1, session)
	require(not room.register(2, "duplicate", VERBS), "seat collision")
	require(room.publish("sheet.blue", 1, true, 0), "publish")


func look(actor: int, tick: int, change := "") -> Dictionary:
	observations += 1
	var sheet := {"id": "sheet.blue", "generation": 2 if change == "swap" else 1,
			"label": "Blue sketch", "verbs": ["index"], "tags": [], "names": ["blue sketch", "蓝色素描"],
			"distance": 4 if change == "moved" else 1, "alignment": 0}
	var rows := [sheet]
	if change == "twin":
		var extra := sheet.duplicate(true)
		extra.id = "sheet.copy"
		rows.append(extra)
	var events := []
	for item in rows:
		events.append(Sight.sound("left", 30) if change == "covered" else Sight.sight(item))
	seq[actor] += 1
	var view := room.senses(actor).sample(NAMES[actor], room.epoch, 2 if change == "scene" else 1,
			tick, seq[actor], events, rows)
	require(view.valid, "malformed view")
	return view


func ask() -> String:
	return "编目蓝色素描。" if zh else "Index the blue sketch."


func service(request) -> void:
	views[request.actor] = look(request.actor, 2)


func gather() -> void:
	var eye := look(1,0)
	require(eye.items.size() == 1, "no sighting")
	var a: int = journals[1].observe(0,20,Journal.SIGHT,Journal.WEST,2)
	var b: int = journals[2].hear_from(journals[1],a,1)
	require(b > 0 and journals[2].hear_from(journals[1],a,1) == 0 and journals[1].hear_from(journals[2],b,1) == 0, "relay")
	var hint: Dictionary = journals[2].read(1)[0]
	var dark := look(2,1,"covered")
	var hidden := room.commands(2).ask(ask(),dark)
	require(hint.origin == Journal.HINT and hint.source_actor == 1 and hint.age == 1 and dark.items.is_empty() and
			not hidden.can_confirm and hidden.target == "" and not room.offer(2,hidden,dark), "hint became a target")
	require(budget.offer(1,2,1,1,hint.direction,1,4,1,true) == "queued", "enqueue")
	require(budget.offer(1,1,1,1,hint.direction,1,4) == "queued", "enqueue peer")
	require(budget.stop(1,1,1,2), "stop")
	var report := budget.step(2,service)
	require(report.dispatched == 1 and views[1] == null and views[2].items.size() == 1, "wrong observer")
	views[1] = look(1,2)
	for i in [1,2]:
		displays[i] = room.commands(i).ask(ask(),views[i])
		require(displays[i].can_confirm and displays[i].target == "sheet.blue", "missing preview")
	require(not room.offer(1,displays[2],views[1]) and not room.offer(1,displays[1],views[2]),"foreign consent")
	var altered: Dictionary = displays[1].duplicate(true)
	altered.target = "sheet.copy"
	require(not room.offer(1,altered,views[1]), "tampered display")
	for j in 2:
		var i := 2-j if reverse else 1+j
		require(room.offer(i,displays[i],views[i],2 if expected == 2 and i == 2 else 1,5), "consent")
		require(not room.offer(i,displays[i],views[i],3,100), "duplicate refreshed lease")


func guard(action: Dictionary) -> String:
	guards += 1
	require(action.actor == NAMES[expected] and action.target == "sheet.blue" and
			action.generation == 1 and action.verb == "index", "wrong command")
	if action.state == "preview" and mode == 14:
		return "denied"
	if action.state == "running":
		match mode:
			4: return "denied"
			6: room.interrupt(expected)
			18: look(expected,4,"swap")
			19: room.dispose()
	return ""


func apply(action: Dictionary) -> bool:
	require(action.actor == NAMES[expected] and action.target == "sheet.blue" and action.generation == 1 and
			action.verb == "index" and room.held == 0, "effect gate")
	effects += 1
	return mode != 5


func restore() -> void:
	var former := room
	var old := journals
	var a: PackedByteArray = old[1].save(4)
	var b: PackedByteArray = old[2].save(4)
	var stale := look(expected,4)
	former.dispose()
	require(former.held == 0 and not former.settle(expected,displays[expected],stale,guard,apply), "old room live")
	require(budget.reset(2), "budget reset")
	start(2)
	require(journals[1].restore(a,4) and journals[2].restore(b,4) and journals[2].read(4)[0].age == 4, "restore clue")
	var late: int = old[1].observe(4,10,Journal.SIGHT,Journal.EAST)
	require(late != 0 and journals[2].hear_from(old[1],late,4) == 0, "old peer leak")
	require(not room.settle(expected,displays[expected],look(expected,4),guard,apply), "saved consent")
	require(not room.commands(2).ask(ask(),look(2,5,"covered")).can_confirm, "memory is not sight")


func exercise() -> String:
	budget = Budget.new(1,2,2,1)
	seq = [0,0,0]
	views = [null,null,null]
	displays = [null,null,null]
	effects = 0
	guards = 0
	observations = 0
	began = false
	verified = false
	start(1)
	gather()
	var other := 3-expected
	if mode == 15:
		room.interrupt(expected)
	var granted := room.resolve(3 if mode == 21 else 2)
	if mode == 15:
		require(granted == 1 and room.commands(other).current().get("can_confirm") == true, "remaining bid")
		room.interrupt(other)
	elif mode == 21:
		require(granted == 0, "missed deadline rolled over")
	else:
		require(granted == 1 and room.held == 1 and room.resolve(2) == -1, "one award")
		require(not room.confirm(other,displays[other],look(other,3),guard), "loser started")
		if mode == 23:
			room.interrupt(expected)
		began = room.confirm(expected,displays[expected],look(expected,3),guard)
		require(began == (mode != 14 and mode != 23), "start")
		if mode == 12:
			require(not room.confirm(expected,displays[expected],look(expected,3),guard), "double confirmation")
		if mode == 7:
			restore()
		else:
			if mode == 1:
				room.interrupt(expected)
			if mode == 3:
				require(room.publish("sheet.blue",2,true,4), "replacement")
			if mode == 11 or mode == 16:
				var changed := room.commands(expected).ask("stop" if mode == 16 else "What do birds eat?",look(expected,4))
				require(not changed.can_confirm and (mode != 16 or changed.route == "cancel"), "new input")
			var change: String = {2:"covered",3:"swap",9:"scene",13:"moved",20:"twin"}.get(mode,"")
			var tick := 7 if mode == 8 else 4
			var view := look(other if mode == 10 else expected,tick,change)
			if mode == 17 or mode == 22:
				var fresh := look(expected,tick)
				if mode == 22:
					view = fresh
			verified = room.settle(expected,displays[expected],view,guard,apply)
			if not room.closed:
				require(not room.settle(expected,displays[expected],look(expected,tick,"scene" if mode == 9 else ""),guard,apply), "replay")
				if effects > 0:
					require(not room.publish("sheet.blue",1,true,tick), "same generation reopened")
					require(room.publish("sheet.blue",2,true,tick), "cannot reconcile")
	require(effects == int(mode in [0,5,12,22]), "attempt count")
	require(verified == (mode in [0,12,22]), "verified count")
	require(room.held == 0, "orphan award")
	room.dispose()
	return "%s,%d,%d,%d,%d,%d,%d,%d,%d,%d" % [CASES[mode],int(reverse),expected,int(zh),granted,int(began),guards,effects,int(verified),observations]


func run() -> void:
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	if not file:
		quit(2)
		return
	file.store_line("case,reverse,favored,zh,granted,began,guards,effects,verified,observations")
	for i in CASES.size():
		mode = i
		for j in 8:
			reverse = bool(j & 1)
			expected = 2 if j & 2 else 1
			zh = bool(j & 4)
			file.store_line(exercise())
	file.close()
	if failures == 0:
		print("ARCHIVE_OK 192")
	quit(0 if failures == 0 else 1)
