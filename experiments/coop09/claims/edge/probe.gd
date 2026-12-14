extends SceneTree
## Offline host for the same operation tape as Probe.cs.

const Room := preload("res://claims/claim_room.gd")
const Sight := preload("res://addons/gamecue_ai/perception.gd")
const ID := "sheet.blue"
const OTHER_ID := "sheet.other"
const QUESTION := "Index the blue sketch."
const VERBS := {"index": ["index"]}

var room: Room
var names := {}
var sequences := {}
var frames := {}
var displays := {}
var jobs := {}
var remembered := {}
var guards := 0
var effects := 0
var nested := "-"
var actor: int
var shown: Dictionary
var view: Dictionary
var action: String
var settling: bool
var held_before: int


func look(who: int, tick: int, generation: int, revision: int, distance: int, scan := "single") -> Dictionary:
	var item := {"id": OTHER_ID if scan == "other" else ID, "generation": generation,
			"label": "Blue sketch", "verbs": ["index"],
			"tags": [], "names": ["blue sketch"], "distance": distance, "alignment": 0}
	var items := [item]
	if scan in ["ordered", "reversed"]:
		var extra := {"id": OTHER_ID, "generation": 1, "label": "Red notebook", "verbs": ["index"],
				"tags": [], "names": ["red notebook"], "distance": 5, "alignment": 0}
		items = [item, extra] if scan == "ordered" else [extra, item]
	var evidence := []
	for row in items:
		evidence.append(Sight.sound("left", 30) if scan == "covered" else Sight.sight(row))
	sequences[who] += 1
	return room.senses(who).sample(names[who], room.epoch, revision, tick, sequences[who],
			evidence, items)


func rejected_sample(who: int, tick: int, fault: String) -> String:
	var actor_name: String = "visitor" if fault == "scope" else names[who]
	if fault != "stale":
		sequences[who] += 1
	var item := {"id": ID, "generation": 1, "label": "Blue sketch", "verbs": ["index"],
			"tags": [], "names": ["blue sketch"], "distance": 1, "alignment": 0}
	var allowed := [item, item] if fault == "invalid_live" else [item]
	var result := room.senses(who).sample(actor_name, room.epoch, 1, tick, sequences[who],
			[Sight.sight(item)], allowed)
	return "accepted" if result.valid else result.reason


func check_command(cmd: Dictionary) -> void:
	var generation := 0
	for row in view.items:
		if row.id == shown.target:
			generation = row.generation
	if cmd.actor != names[actor] or cmd.verb != "index" or cmd.target != shown.target or \
			cmd.generation != generation or cmd.state != ("running" if settling else "preview"):
		push_error("Unexpected host command")


func guard(cmd: Dictionary) -> Variant:
	check_command(cmd)
	guards += 1
	match action:
		"close": nested = str(int(room.publish(ID, cmd.generation, false, view.tick)))
		"swap": nested = str(int(room.publish(ID, cmd.generation + 1, true, view.tick)))
		"expire": nested = str(int(room.advance(view.tick + 10)))
		"stop": room.interrupt(actor)
		"dispose": room.dispose()
		"leave": nested = str(int(room.unregister(actor)))
		"recursive": nested = str(int(room.settle(actor, shown, view, guard, apply)))
		"resample": look(actor, view.tick, cmd.generation + 1, view.revision, 1)
		"deny": return "denied"
		"invalid_reason": return "Access denied"
		"null_reason": return null
	return ""


func apply(cmd: Dictionary) -> bool:
	check_command(cmd)
	if room.held != held_before - 1:
		push_error("Lease not consumed before write")
	effects += 1
	if action == "stop_effect":
		room.interrupt(actor)
	if action == "dispose_effect":
		room.dispose()
	return action != "unknown"


func dispatch(p: PackedStringArray) -> String:
	var a := p[1].to_int() if p.size() > 1 else 0
	var b := p[2].to_int() if p.size() > 2 else 0
	var c := p[3].to_int() if p.size() > 3 else 0
	match p[0]:
		"world":
			if room != null:
				room.dispose()
			room = Room.new(a, 2, 2)
			return "ok"
		"register":
			if not room.register(a, p[2], VERBS, true, [], c):
				return "0"
			names[a] = p[2]
			sequences[a] = 0
			return "1"
		"unregister": return str(int(room.unregister(a)))
		"detached": return str(int(room.commands(a) == null and room.senses(a) == null))
		"channel":
			var api := room.commands(a)
			return str(int(not api.has_method("confirm") and not api.has_method("settle")))
		"remember":
			remembered[b] = room.commands(a)
			return str(int(remembered[b] != null))
		"late_ask": return remembered[a].ask(QUESTION, frames[b]).get("route", "none")
		"late_sample": return str(int(remembered[a].sample("lei", room.epoch, 1, 5, 99, [], []).is_empty()))
		"publish": return str(int(room.publish(OTHER_ID if p.size() == 5 else ID, a, b == 1, c)))
		"advance": return str(int(room.advance(a)))
		"look":
			frames[b] = look(a, c, p[4].to_int(), p[5].to_int(), p[6].to_int(), p[7])
			return str(int(frames[b].valid))
		"reject": return rejected_sample(a, b, p[3])
		"bad_frame": return str(int(room.offer(a, displays[b], {"valid": "yes"})))
		"ask":
			displays[c] = room.commands(a).ask("stop" if p[4] == "stop" else QUESTION, frames[b])
			return displays[c].get("route", "none")
		"offer": return str(int(room.offer(a, displays[b], frames[c], p[4].to_int(), p[5].to_int())))
		"resolve": return str(room.resolve(a))
		"confirm", "settle":
			held_before = room.held
			actor = a
			shown = displays[b]
			view = frames[c]
			action = p[4]
			settling = p[0] == "settle"
			if settling:
				return str(int(room.settle(actor, shown, view, guard, apply)))
			return str(int(room.confirm(actor, shown, view, guard)))
		"interrupt":
			room.interrupt(a)
			return "ok"
		"dispose":
			room.dispose()
			return str(int(room.closed))
		"current": return room.commands(a).current().get("route", "none")
		"begin":
			var key := p[4].to_int()
			jobs[key] = room.commands(a).begin_review(displays[b], frames[c], QUESTION, "en",
					[{"target": ID, "label": "Blue sketch"}], 10000, true)
			return str(int(not jobs[key].is_empty() and room.commands(a).awaiting_review()))
		"finish":
			var key := p[4].to_int()
			var job: Dictionary = jobs[b]
			# Synthetic protocol reply. No transport, HTTP client or model is started.
			var reply := {"id": job.id, "revision": job.revision, "decision": "preview",
					"choiceId": "c1", "source": "lan", "reason": "ok"}
			displays[key] = room.commands(a).finish(job, reply, frames[c])
			return displays[key].get("route", "none")
	push_error("Unknown test operation")
	return "error"


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var source := FileAccess.open(args[0], FileAccess.READ)
	var output := FileAccess.open(args[1], FileAccess.WRITE)
	if not source or not output:
		quit(2)
		return
	while source.get_position() < source.get_length():
		guards = 0
		effects = 0
		nested = "-"
		var result := dispatch(source.get_line().split(" "))
		output.store_line("%s %d %d %d %s %d %d" % [
				result, room.held, guards, effects, nested, room.now, int(room.closed)])
	source.close()
	output.close()
	room.dispose()
	print("CLAIM_EDGE_OK")
	quit()
