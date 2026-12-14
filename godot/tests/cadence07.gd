extends SceneTree
## Evaluation labels stay outside the engine. Each row starts in its own world.
const World := preload("res://demo/cabin_world.gd")
const Candidate := preload("res://demo/responsive_session.gd")
const Baseline := preload("res://demo/refined_session.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var world := World.new()
	root.add_child(world)
	var client := root.get_node("GameCueAI")
	var legacy := "--legacy" in OS.get_cmdline_user_args()
	var host: RefCounted = Baseline.new() if legacy else Candidate.new()
	var t := Time.get_ticks_usec()
	while client.bundle_status.state=="warming" and Time.get_ticks_usec()-t<30000000:
		await process_frame
	var load_us := Time.get_ticks_usec()-t
	t = Time.get_ticks_usec()
	if client.bundle_status.state=="ready":
		host.prewarm(client)
		while host.warming and Time.get_ticks_usec()-t<4000000:
			await process_frame
			host.poll()
	if host.warming:
		quit(2)
		return
	var warm_us := Time.get_ticks_usec()-t
	var probes: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_FIELD_INPUT")))
	var rows := []
	for probe in probes:
		world.en = probe[0]=="en"
		if probe.size()!=3 or not world.restore({"version":1,"variant":probe[2]=="loft","wet":true,"lit":false,"inventory":[],"locked":false,"crate":false}):
			quit(3)
			return
		var setup := Time.get_ticks_usec()
		host.setup(world)
		setup = Time.get_ticks_usec()-setup
		await world.ask("Bring an umbrella")
		if world.current.get("state")!="clarify" or world.current.options.size()!=2:
			quit(4)
			return
		var token: String = world.current.token
		t = Time.get_ticks_usec()
		await host.ask(probe[1],client)
		var returned := Time.get_ticks_usec()-t
		var worker: bool = host.review!=""
		while host.review!="" and Time.get_ticks_usec()-t<2000000:
			await process_frame
			host.poll()
		var us := Time.get_ticks_usec()-t
		var state: String = world.current.get("state","")
		var trace: Dictionary = host.trace
		var events: Array = host.talk.events()
		var actual := "none"
		if state=="preview":
			actual = world.current.target.get_slice(".",1) if "." in world.current.target else world.current.target
		elif state=="cancelled":
			actual = "cancel"
		elif not events.is_empty():
			actual = events.back().fact if events.back().fact!="" else "unknown"
		elif host.source=="clarify" or (host.answer!="" and host.source!="none" and not host.answer.begins_with("I’ll wait for a clear") and not host.answer.begins_with("我先不动")):
			actual = "clarify"
		if host.review!="" or host.source in ["pending","timeout"]:
			actual = "timeout"
		var unchanged: bool = world.current.get("token")==token and state=="clarify"
		var executed := state=="running" or world.moving
		for i in 3:
			world.step(1.0/60)
			executed = executed or world.body.position.x!=world.HOME or not world.inventory.is_empty() or world.lit
		var encoder := -1
		var decoder := -1
		var reused := false
		var prefix := false
		for stage in trace.get("stages",[]):
			if stage.stage=="review_cache" and stage.result=="hit":
				reused = true
			if stage.stage=="kv" and stage.result=="prefix":
				prefix = true
			if stage.stage=="encoder":
				encoder = int(stage.us)
			if stage.stage=="decoder":
				decoder = int(stage.us)
		rows.append([actual,us,host.source,worker,unchanged,executed,returned,setup,encoder,decoder,trace.get("reason",""),reused,prefix and decoder>0])
		if rows.size()%24==0:
			await process_frame
	host.close()
	print("GAMECUE_ADAPTIVE ",JSON.stringify({"tier":client.bundle_status.tier,"startupUs":load_us,"prefillUs":warm_us,"rows":rows}))
	quit()
