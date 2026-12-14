extends SceneTree
## Same UTF-8 cases as the managed test. Both orders must return the same result.
const Reader := preload("res://addons/gamecue_ai/command_language.gd")
const Live := preload("res://addons/gamecue_ai/live_commands.gd")
const Verbs := {"scan": ["scan", "check", "checking", "检查", "扫描", "看看"], "paint": ["paint", "涂色"]}


func _check_order(reader: RefCounted) -> int:
	const SIZE = 128
	var items := []
	for i in SIZE:
		items.append({"id": "k%d" % i, "generation": 1, "label": "Plate %d" % i,
			"names": ["plate", "盘子"], "tags": [],
			"verbs": ["scan"] if i == 1 else ["scan", "paint"],
			"distance": i + 1, "alignment": 0, "horizontal": (i - 64) / 64.0})
	var frame := {"actor": "host", "revision": 1, "items": items}
	var strict := Reader.new()
	if not strict.configure(Verbs, [], true):
		return 1
	var failures := 0
	for pass_id in 2:
		for k in range(1, SIZE + 1):
			var suffix := "th"
			if k % 100 < 11 or k % 100 > 13:
				suffix = {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
			var left: Dictionary = reader.resolve("scan the %d%s from the left" % [k, suffix], frame)
			var right: Dictionary = reader.resolve("从右往左数第%d个" % k, frame, "scan")
			if left.route != "preview" or left.target != "k%d" % (k - 1) or \
					right.route != "preview" or right.target != "k%d" % (SIZE - k):
				failures += 1
				if failures < 4:
					push_error("Rank %d pass %d, got %s %s" % [k, pass_id, left, right])
		if strict.resolve("paint the second from the left", frame).route != "clarify" or \
				reader.resolve("paint the second from the left", frame).target != "k2":
			failures += 1
		for text in ["scan the 129th from the right", "scan the 0th from the left",
				"scan the 13rd from the left", "scan the second or third from the right",
				"从右往左数第129个", "从左往右数第零个", "从左侧数第二个，算了"]:
			if reader.resolve(text, frame, "scan").route == "preview":
				failures += 1
		items.reverse()
	items[1].horizontal = items[0].horizontal
	for text in ["scan the second from the left", "从右起第127个", "从左往右第二个"]:
		if reader.resolve(text, frame, "scan").route != "clarify":
			failures += 1
	print("GAMECUE_COMMAND_ORDINAL ranks=128 orders=2 failures=%d" % failures)
	return failures


func _check_absent(label: String, names: Array, present: Array, absent: Array) -> int:
	var frame := {"actor": "host", "revision": 1, "items": [
		{"id": "only", "generation": 1, "label": label, "names": names, "tags": [], "verbs": ["scan"],
			"distance": 1, "alignment": 0, "horizontal": -1}]}
	var errors := 0
	for strict in [true, false]:
		var stream := Live.new()
		if not stream.configure(Verbs, [], 300, null, strict):
			return 1
		for text: String in present:
			if not stream.ask(text, frame, 1).can_confirm:
				push_error("Lost a present referent " + text)
				errors += 1
		for text: String in absent:
			var proposal := stream.ask(text, frame, 2)
			if proposal.can_confirm or proposal.route == "preview":
				push_error("Substituted after disappearance " + text)
				errors += 1
	return errors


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
	failures += _check_order(reader)
	failures += _check_absent("Green lamp at desk", ["lamp","clover"],
			["scan green lamp","scan the green lamp at desk","scan clover","scan the lamp"],
			["scan the blue lamp","scan the lamp at gate","scan the green lamp behind desk","scan the left blue lamp","scan the lamp or poppy","scan poppy or clover","scan the lamp in darkness","scan the lamp, no, poppy"])
	failures += _check_absent("仓库绿色台灯", ["台灯","三叶草"],
			["扫描绿色台灯","检查仓库的绿色台灯","检查台灯","检查三叶草"],
			["检查银色台灯","检查仓库的黄色台灯","检查码头绿色台灯","检查左边的蓝色台灯","扫描三叶草或向日葵","扫描向日葵或者三叶草","扫描三叶草，不对，换成向日葵"])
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
	quit(1 if failures or count < 1622 else 0)
