extends SceneTree
const Reader := preload("res://addons/gamecue_ai/local_reader.gd")
const Talk := preload("res://addons/gamecue_ai/side_dialogue.gd")
const Space := preload("res://addons/gamecue_ai/spatial_choice.gd")


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var client := root.get_node("GameCueAI")
	var started := Time.get_ticks_usec()
	while client.bundle_status.state == "warming" and Time.get_ticks_usec() - started < 30000000:
		await process_frame
	var loaded := Time.get_ticks_usec() - started
	if client.bundle_status.tier != "generate":
		quit(2)
		return
	var config: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/relations.json"))
	var pack: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/side_dialogue.json"))
	var talk := Talk.new()
	if not talk.configure(pack):
		quit(3)
		return
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_READER_CASES")))
	var rows := []
	for cached in [false,true,true,false]:
		for pair in cases:
			var t := Time.get_ticks_usec()
			var row := Reader.score(config.prompt,pair[0],config.ids,2000,cached)
			row.us = Time.get_ticks_usec() - t
			row.reuse = cached
			row.rule = Space.interpret(pair[0],config)
			rows.append(row)
	print("GAMECUE_READER ",JSON.stringify({"loadedUs":loaded,"rows":rows}))
	quit()
