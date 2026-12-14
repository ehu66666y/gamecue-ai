extends SceneTree
## Same UTF-8 cases as the managed test. Both orders must return the same result.
const Reader := preload("res://addons/gamecue_ai/command_language.gd")
const Live := preload("res://addons/gamecue_ai/live_commands.gd")
const Verbs := {"scan": ["scan", "check", "checking", "检查", "扫描", "看看"], "paint": ["paint", "涂色"]}


func _init() -> void:
	var reader := Reader.new()
	var frame := {"actor": "host", "revision": 1, "items": [
		{"id": "a", "generation": 1, "label": "Mint box", "names": ["mint", "薄荷箱", "box", "箱子"],
			"tags": [], "verbs": ["scan"], "distance": 1, "alignment": 0, "player_distance": 2, "horizontal": -1},
		{"id": "b", "generation": 1, "label": "Amber box", "names": ["amber", "琥珀箱", "box", "箱子"],
			"tags": [], "verbs": ["scan", "paint"], "distance": 2, "alignment": 1, "player_distance": 1, "horizontal": 1}]}
	var count := 0
	var failures := 0
	if not reader.configure(Verbs, ["Nori", "诺里"]):
		quit(1)
		return
	for order in 2:
		var strict := Live.new()
		if not strict.configure(Verbs, ["Nori", "诺里"], 300, null, true):
			failures += 1
		for input in ["Paint the left box", "给左边的箱子涂色", "Paint the nearest box"]:
			var exact := strict.ask(input, frame, 0)
			if exact.route != "clarify" or exact.can_confirm or not exact.token.is_empty():
				push_error("Substituted a different object in strict mode")
				failures += 1
		if not strict.ask("Paint the right box", frame, 1).can_confirm or \
				reader.resolve("Paint the nearest box", frame).target != "b":
			failures += 1
		for strict_line in FileAccess.get_file_as_string("res://tests/command_strict_cases.txt").split("\n"):
			if strict_line.is_empty() or strict_line.begins_with("#"):
				continue
			var row := strict_line.trim_suffix("\r").split("|")
			var answer := strict.ask(row[2], frame, count + 2, "" if row[0] == "-" else row[0])
			var actual: String = answer.verb + "/" + answer.target if answer.route == "preview" else answer.route
			count += 1
			if row[1] != actual or answer.can_confirm != (answer.route == "preview"):
				failures += 1
				push_error("Strict command %d expected %s, received %s" % [count, row[1], actual])
		var base := FileAccess.get_file_as_string("res://tests/command_cases.txt")
		var extra := FileAccess.get_file_as_string("res://tests/command_discourse_cases.txt")
		for line in (base + "\n" + extra).split("\n"):
			if line.is_empty() or line.begins_with("#"):
				continue
			var fields := line.trim_suffix("\r").split("|")
			var choice := reader.resolve(fields[2], frame, "" if fields[0] == "-" else fields[0])
			var result: String = choice.verb + "/" + choice.target if choice.route == "preview" else choice.route
			count += 1
			if result != fields[1] or choice.reason.is_empty() or (choice.route != "preview" and \
					(choice.verb != "" or choice.target != "")):
				failures += 1
				push_error("Command %d expected %s, received %s" % [count, fields[1], result])
		frame.items.reverse()
	frame.items[1].erase("horizontal")
	frame.items[1].erase("player_distance")
	for text in ["scan the rightmost", "scan the box nearest me", "scan box"]:
		if reader.resolve(text, frame).route != "clarify":
			failures += 1
	frame.items[1].player_distance = 2.0001
	if reader.resolve("scan the box nearest me", frame).route != "clarify":
		failures += 1
	frame.items.pop_back()
	frame.items[0].names = ["stop", ".*", "scan", "(a+)+$"]
	for text in ["scan a", "scan anything", "scan mint box", "\ue000 mint box", "scan(a)", "STOP"]:
		if reader.resolve(text, frame, "scan").route == "preview":
			failures += 1
	if reader.resolve("stop", frame, "scan").route != "cancel":
		failures += 1
	print("GAMECUE_COMMAND_READER checks=%d failures=%d" % [count, failures])
	quit(1 if failures or count < 1390 else 0)
