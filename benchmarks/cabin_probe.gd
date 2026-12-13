extends SceneTree
const World := preload("res://demo/cabin_world.gd")
const Proposals := preload("res://addons/gamecue_ai/affordances.gd")


func _initialize() -> void:
	_measure.call_deferred()


func _measure() -> void:
	var client := root.get_node("GameCueAI")
	var limit := Time.get_ticks_msec() + 45000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < limit:
		await process_frame
	if client.bundle_status.state != "ready":
		quit(2)
		return
	client.min_similarity = 0.60
	var w := World.new()
	root.add_child(w)
	var rows := []
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string("res://trials.json"))
	for mode in ["rules", "retrieval"]:
		w.en = false
		w.restore({})
		for i in cases.size():
			if i == cases.size() / 2:
				w.en = true
				w.restore({})
			var trial: Array = cases[i]
			w.focus = ""
			if trial.size() == 3:
				w.focus = "exit" if trial[2] == "exit" else w._key(trial[2])
			var start := Time.get_ticks_usec()
			var response := await w.ask(trial[0], client if mode == "retrieval" else null)
			var elapsed := Time.get_ticks_usec() - start
			if response.get("state") not in ["none","preview","clarify"] or not w.inventory.is_empty() or w.body.position.x != w.HOME or w.lit:
				quit(3)
				return
			var got: String = response.get("target",response.state).trim_prefix("cabin.")
			var search := false
			if mode == "retrieval":
				w.cancel()
				var frame := w.snapshot("observer")
				search = Proposals.resolve(frame,trial[0],w.recipe).state == "search"
				w.book.cancel("observer",frame.token,w.tick)
			rows.append([mode,i,trial[1],got,elapsed,search,w.model_used])
	print("GAMECUE_PROBE ",JSON.stringify(rows))
	quit()
