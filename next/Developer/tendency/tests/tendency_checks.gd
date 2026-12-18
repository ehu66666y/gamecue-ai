extends SceneTree

const Gate := preload("gesture_tendency.gd")
const Direction := Gate.Direction
const Worker := Direction.Worker

class Probe:
	extends RefCounted
	var calls := 0
	var prompts := PackedStringArray()

	# The thread only handles a synthetic reply. No engine or scene objects.
	func reply(_instructions: String, prompt: String, count: int, ms: int, stopped: Callable) -> String:
		calls += 1
		if stopped.call() or count != 1 or ms < 1 or ms > 2400 or not prompt.contains('"choices":["z_tilt"]'):
			return "invalid"
		prompts.append(prompt)
		return '{"choice":0}' if calls % 2 == 1 else '{"choice":1}'

var probe := Probe.new()
var failed := false


func _check(ok: bool, what: String) -> void:
	if not ok:
		failed = true
		push_error(what)


func _list(text: String) -> Array:
	return Array(text.split(",", false))


func _map(text: String) -> Dictionary:
	var m := {}
	for field: String in _list(text):
		m[field.get_slice(":", 0)] = int(field.get_slice(":", 1))
	return m


func _line(revision: int, talk := false, allowed := true) -> Direction.Frame:
	return Direction.Frame.new("glazier","wind_tunnel","pressure_drop","studies_fracture","focused",
		revision,allowed,talk)


func _prepare(actor: Direction, ticket: Variant, at: int, revision: int) -> void:
	var start := Time.get_ticks_msec()
	while actor.status == "waiting" and Time.get_ticks_msec() < start + 2500:
		actor.tick(ticket,at,_line(revision),0.7,0.4,0.2,0.6,0.8)
		OS.delay_msec(1)
	_check(actor.status == "prepared","preview")


func _flow(reverse: bool) -> void:
	var initial := probe.calls
	var ids := _list("a_cover,h_listen,z_tilt")
	if reverse:
		ids.reverse()
	var actor := Direction.new("mill","day7","glazier",ids,["studies_fracture/focused"],true)
	var prefs := _map("a_cover:500,z_tilt:500")
	var allowed := _map("a_cover:5,z_tilt:5")
	var history := ["a_cover"]
	var quiet := Gate.choose(ids,{},allowed,history,2700,300,250)
	var tie := Gate.choose(ids,prefs,allowed,[],2700,300,250)
	var short_line := Gate.choose(ids,prefs,allowed,history,399,300,250)
	var review := Gate.choose(ids,prefs,allowed,history,2700,300,250)
	_check(Gate.choose(ids,null,allowed,history,2000,10,5).reason == "invalid","null scores")
	_check(review.begin(actor,null,0,_line(0)) == null,"offline")
	var before := actor.export_memory()
	var worker := Worker.new()
	_check(worker.start_provider(probe.reply),"test provider")
	var start := Time.get_ticks_msec()
	while not worker.ready and Time.get_ticks_msec() < start + 2500:
		OS.delay_msec(1)
	_check(worker.ready,"ready")
	_check(quiet.begin(actor,worker,10,_line(1)) == null,"empty")
	_check(tie.begin(actor,worker,11,_line(2)) == null,"tie")
	_check(short_line.begin(actor,worker,12,_line(3)) == null,"budget")
	_check(review.begin(actor,worker,13,_line(4,false,false)) == null,"permission")
	_check(probe.calls == initial and actor.export_memory() == before,"skip side effects")
	var turn := review.begin(actor,worker,14,_line(5))
	_check(turn != null,"skip consumed a ticket")
	_prepare(actor,turn,14,5)
	_check(actor.export_memory() == before,"early reply recorded")
	actor.tick(turn,80,_line(5,true),0.7,0.4,0.2,0.6,0.8,1,true)
	_check(actor.status == "still" and actor.export_memory() != before and probe.calls == initial+1,"deliberate still")
	_check(review.begin(actor,worker,100,_line(6)) == null,"decision gap")
	var ready := review.begin(actor,worker,2300,_line(7))
	_check(ready != null,"next line")
	_prepare(actor,ready,2300,7)
	var prior := actor.export_memory()
	_check(quiet.begin(actor,worker,2320,_line(8)) == null,"skip should cancel")
	_check(actor.tick(ready,2320,_line(7,true),0.7,0.4,0.2,0.6,0.8) == 0.0 and
		not actor.confirm_visible(ready,2320,_line(7,true)) and probe.calls == initial+2,"stale callback")
	_check(prior.contains("none|2220|") and prior.replace("none|2220|","none|2240|") == actor.export_memory(),
		"interruption recorded a pose")
	worker.close()


func _time_selection() -> void:
	var ids := _list("a_cover,h_listen,z_tilt,p_lean,j_face,d_study,u_watch,s_sway")
	var weights := {}
	var history := []
	for j in 64:
		history.append(ids[j%8])
		weights[ids[j%8]] = 500
	var start := Time.get_ticks_usec()
	for j in 2048:
		_check(Gate.choose(ids,weights,weights,history,1200,100,200).candidate == ids[0],"recency")
	var elapsed := Time.get_ticks_usec() - start
	var file := FileAccess.open("res://us.txt",FileAccess.WRITE)
	file.store_string(str(elapsed))
	file.close()


func _init() -> void:
	var rows := PackedStringArray()
	var lines := FileAccess.get_file_as_string("res://cases.tsv").split("\n",false)
	for line in lines:
		var v := line.split("\t")
		var plan := Gate.choose(_list(v[0]),_map(v[1]),_map(v[2]),_list(v[3]),int(v[4]),int(v[5]),int(v[6]))
		rows.append("%s|%s|%d|%d" % [plan.reason,plan.candidate,plan.score,plan.ttl_ms])
	_flow(false)
	_flow(true)
	var prompts := probe.prompts
	_check(prompts.size() == 4 and prompts[0] == prompts[2] and prompts[1] == prompts[3] and
		prompts[0] != prompts[1] and prompts[1].contains("weeks_same_beat_tone_weight"),"projection order")
	var log_file := FileAccess.open("res://prompts.txt",FileAccess.WRITE)
	log_file.store_string("\n".join(prompts)+"\n")
	log_file.close()
	_time_selection()
	var file := FileAccess.open("res://out.txt",FileAccess.WRITE)
	file.store_string("\n".join(rows)+"\n")
	file.close()
	if not failed:
		print("TENDENCY_OK")
	quit(1 if failed else 0)
