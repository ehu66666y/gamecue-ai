extends SceneTree
const World := preload("res://demo/cabin_world.gd")
const Host := preload("res://demo/room_turns.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var w := World.new()
	root.add_child(w)
	var host := Host.new()
	var client := root.get_node("GameCueAI")
	var start := Time.get_ticks_usec()
	while client.bundle_status.state == "warming" and Time.get_ticks_usec()-start<30000000:
		await process_frame
	var inputs: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_TURN_CASES")))
	var warm_us := 0
	if "--prewarm" in OS.get_cmdline_user_args():
		var begin := Time.get_ticks_usec()
		if not host.prewarm(client):
			quit(2)
			return
		while host.warming and Time.get_ticks_usec()-begin < 4000000:
			await process_frame
			host.poll()
		warm_us = Time.get_ticks_usec()-begin
	var rows := []
	for test in inputs:
		var row := {}
		var old := ""
		for legacy in [true,false]:
			w.en = test[0] == "en"
			w.restore({"version":1,"inventory":[],"locked":false,"wet":true,"crate":false,"lit":false,"variant":test.size()==4})
			host.setup(w)
			await w.ask("Bring an umbrella")
			var original: String = w.current.token
			var t := Time.get_ticks_usec()
			if legacy:
				await w.ask(test[1],client)
				old = w.current.state
				continue
			await host.ask(test[1],client)
			var worker := host.review != ""
			while host.review != "" and Time.get_ticks_usec()-t < 1500000:
				await process_frame
				host.poll()
			var elapsed := Time.get_ticks_usec()-t
			var events := host.talk.events()
			var actual := "none"
			if not events.is_empty():
				actual = events.back().fact if events.back().fact != "" else "unknown"
			elif w.current.state == "preview":
				if w.current.target == "exit":
					actual = "exit"
				else:
					actual = "near" if w.objects[w.current.target].position.x > 230 else "far"
			elif w.current.state == "cancelled":
				actual = "cancel"
			elif host.answer != "":
				actual = "clarify"
			row = {"us":elapsed,"previousState":old,"actual":actual,"provider":host.source,"worker":worker,
				"same":w.current.get("token") == original,"state":w.current.state,"effects":w.inventory.size()+int(w.lit)+int(w.body.position.x!=w.HOME)}
		rows.append(row)
	host.close()
	print("GAMECUE_TURNS ",JSON.stringify({"tier":client.bundle_status.tier,"rows":rows,"warmUs":warm_us}))
	quit()
