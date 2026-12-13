extends SceneTree
## The harness receives only language, utterance and layout. Expectations remain outside Godot.
const World := preload("res://demo/cabin_world.gd")
const Candidate := preload("res://demo/companion_session.gd")
const Baseline := preload("res://demo/room_turns.gd")


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var w := World.new()
	root.add_child(w)
	var client := root.get_node("GameCueAI")
	var legacy := "--baseline" in OS.get_cmdline_user_args()
	var host: RefCounted = Baseline.new() if legacy else Candidate.new()
	var start := Time.get_ticks_usec()
	while client.bundle_status.state=="warming" and Time.get_ticks_usec()-start<30000000:
		await process_frame
	var startup := Time.get_ticks_usec()-start
	var warming := 0
	if client.bundle_status.tier=="generate":
		var t := Time.get_ticks_usec()
		if not host.prewarm(client):
			quit(2)
			return
		while host.warming:
			await process_frame
			host.poll()
		warming = Time.get_ticks_usec()-t
	var rows := []
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_FIELD_INPUT")))
	for probe in cases:
		w.en = probe[0]=="en"
		var layout: bool = probe[2]=="loft"
		if not w.restore({"version":1,"variant":layout,"wet":true,"lit":false,"inventory":[],"locked":false,"crate":false}):
			quit(3)
			return
		host.setup(w)
		await w.ask("Bring an umbrella")
		if w.current.get("state")!="clarify" or w.current.options.size()!=2:
			quit(4)
			return
		var token: String = w.current.token
		var t := Time.get_ticks_usec()
		await host.ask(probe[1],client)
		var worker: bool = host.review!=""
		while host.review!="" and Time.get_ticks_usec()-t<2000000:
			await process_frame
			host.poll()
		var us := Time.get_ticks_usec()-t
		var events: Array = host.talk.events()
		var actual := "none"
		var state: String = w.current.get("state","")
		if state=="preview":
			actual = w.current.target.get_slice(".",1) if "." in w.current.target else w.current.target
		elif state=="cancelled":
			actual = "cancel"
		elif not events.is_empty():
			actual = events.back().fact if events.back().fact!="" else "unknown"
		elif host.source=="clarify" or (host.answer!="" and host.source!="none" and not host.answer.begins_with("I’ll wait for a clear") and not host.answer.begins_with("我先不动")):
			actual = "clarify"
		if host.review!="" or host.source in ["pending","timeout"] or (worker and us>=300000 and host.source!="review"):
			actual = "timeout"
		var started := state=="running"
		var same: bool = w.current.get("token")==token and state=="clarify"
		for i in 3:
			w.step(1.0/60)
		rows.append([actual,us,host.source,worker,same,started,w.body.position.x!=w.HOME,not w.inventory.is_empty() or w.lit])
	host.close()
	print("GAMECUE_FIELD ",JSON.stringify({"tier":client.bundle_status.tier,"startupUs":startup,"prefillUs":warming,"rows":rows}))
	quit()
