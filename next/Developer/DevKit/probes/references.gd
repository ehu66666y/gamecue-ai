extends SceneTree
const Port := preload("res://addons/gamecue_reader/reference_port.gd")
const Reader := Port.Reader
var checks := 0
var failed := false
var mode := 0
var writes := 0
var phase := 0
var line := ""
var expected := ""
var port: Port
var toggle := false
var axes := false
var reject := false
var refuse := false


func need(ok: bool, label: String) -> void:
	if not ok:
		push_error(line + " #" + str(mode) + " " + label)
		failed = true
	checks += 1


func row(id: String, generation: int, label: String, verb: String, names: Array, distance := 0) -> Dictionary:
	return {"id":id, "generation":generation, "label":label, "names":names, "distance":distance,
			"verbs":[verb], "alignment":1 if id == "b" else 0, "tags":[]}


func sample() -> Dictionary:
	var generation := 2 if phase > 0 and mode == 10 else 1
	var actor := "other" if phase > 0 and mode == 20 else "host"
	var items := [
		row("r",generation,"umbrella" if mode == 19 else "red umbrella",
				"inspect" if mode == 8 or (mode == 16 and phase == 2) else "give",["红伞"],9),
		row("b",1,"umbrella" if mode == 19 else "blue umbrella","give",["蓝伞"],1),
		row("tree",1,"tree","inspect",[]),row("bench",1,"bench","inspect",[])]
	if mode == 7 or (mode == 22 and phase > 0):
		items.remove_at(2)
	if mode == 23 and phase > 0:
		items.reverse()
	if axes:
		for item: Dictionary in items:
			item.player_distance = .1 if item.id == "b" else (11.0 if item.id == "r" else 20.0)
			item.horizontal = -9.0 if item.id == "b" else (8.0 if item.id == "r" else 0.0)
	var frame := {"actor":actor,"revision":2 if mode == 14 and phase > 0 else 1,"items":items}
	var x := 9.0 if mode == 1 or (mode == 13 and phase == 2) or toggle else \
			(5.0 if mode in [3,18,27] else (5.0001 if mode == 21 else 1.0))
	var points := [["r",4 if mode == 24 else generation,2,0,0],["b",1,8,0,0],
			["tree",1,x,0,0],["bench",1,2 if mode == 4 else 9,0,0]]
	if mode == 6:
		points.remove_at(1)
	if mode == 25:
		points[2][2] = NAN
	var refs := [] if mode == 5 else (["tree","bench"] if mode in [2,4,14] else ["tree"])
	return {"frame":frame,"observed_at":4 if mode == 26 else 0,"expires":2 if mode == 9 else 20,
			"points":points,"references":refs}


func guard(_action: Dictionary) -> String:
	if mode == 17:
		port.stop()
	if mode == 15:
		toggle = true
	return "forbidden" if mode == 11 else ""


func apply(action: Dictionary) -> bool:
	writes += 1
	return action.verb == "give" and action.target == expected


func run_case(model: Reader.Head, offer: String) -> void:
	phase = 0
	writes = 0
	toggle = false
	expected = "b" if mode in [1,2,3,8,21] else "r"
	var reader := Reader.new(model)
	var ledger := Reader.Live.Ledger.new()
	need(ledger.reset(1) and reader.configure({"give":["递给我","递","give","bring","hand"],
			"inspect":["inspect","查看"]},[],300,ledger),"reader")
	var glossary := Reader.Glossary.new()
	need(glossary.load_nouns(["umbrella","red umbrella","blue umbrella","红伞","蓝伞","tree","bench"]),"glossary")
	if refuse:
		glossary = Reader.Glossary.new()
		need(glossary.load_nouns(["离它","nearest to it","closest to it"]),"blocked expressions")
	reader.set_glossary(glossary)
	port = Port.new(reader,sample,guard,apply)
	var view := port.ask(line,1,offer)
	need(writes == 0 and not port.is_running() and view.is_read_only() and view.options.is_read_only(),"display")
	if reject:
		need(view.route != "preview" and view.target == "" and view.options.is_empty() and
				not port.confirm(view,2) and not port.settle(view,3) and writes == 0, "no substitution "+view.reason)
		return
	phase = 1
	if mode in [27,28]:
		need(ledger.reset(2),"reload")
	if mode in [5,6,7,19,24,25,26]:
		need(view.route != "preview" and view.target == "" and view.options.is_empty() and \
				not port.confirm(view,2) and not port.settle(view,3) and writes == 0,"no guess "+view.reason)
		return
	if mode in [2,3,14,18,21,27]:
		var anchor := mode in [2,14]
		need(view.reason == ("which_reference" if anchor else "which_object") and view.options.size() == 2 and \
				not port.confirm(view,2),"question "+view.reason)
		var question := view
		need(port.select(view.duplicate(),"b",2).route == "stale","copied question")
		view = port.select(view,"unknown" if mode == 18 else ("bench" if anchor else "b"),2)
		need(port.select(question,"r",2).route == "stale","cannot replay")
		if mode in [14,18,27]:
			need(view.route == "stale" and port.pending().is_empty() and writes == 0,"expired question")
			return
	need(view.route == "preview" and view.target == expected and view.verb == "give",str(view))
	if mode == 12:
		need(port.ask("Stop!",2).route == "cancel","withdraw")
	need(not port.confirm(view.duplicate(),2),"forged view")
	var start := port.confirm(view,2)
	var blocked := mode in [9,10,11,12,15,17,20,22,28]
	need(start != blocked and writes == 0,"confirm")
	phase = 2
	var success := not blocked and mode not in [13,16]
	need(port.settle(view,3) == success and not port.settle(view,4) and not port.is_running() and \
			writes == int(success),"finish only once")


func _init() -> void:
	var model := Reader.Head.new()
	need(model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")),"load")
	var inputs := ["递给我离它近的那一把","把离它最近的那把递给我。","Could you bring me the one closest to it?",
			"Hand me the one nearest to it.","离它近的那一把","The one nearest to it."]
	for i in inputs.size():
		line = inputs[i]
		for m in 29:
			mode = m
			run_case(model,"give" if i >= 4 else "")
			if failed:
				quit(1)
				return
	print("REFERENCE 174 ", checks)
	axes = true
	for i in inputs.size():
		line = inputs[i]
		for m in 29:
			mode = m
			run_case(model,"give" if i >= 4 else "")
			if failed:
				quit(1)
				return
	axes = false
	reject = true
	mode = 0
	for denied: String in ["把离我最近的那把递给我。", "给我递最左边那把。", "Bring me the one closest to me.", "Give me the rightmost one.", "递给我离它近的那把。算了，作废。", "别把离它最近的那把递给我。", "等我睡醒再递给我离它最近的那把。", "有人说过『把离它最近的那把递给我』吗？", "Do not hand me the one closest to it.", "Could you bring me the one closest to it? Never mind.", "If I call tomorrow, bring me the one closest to it.", "She said 'hand me the one nearest to it'.", "离它近的那把和最远的那把，先别动。", "Which umbrella is closer to it?", "The one closest to it.", "离它近的那一把。"]:
		line = denied
		run_case(model,"")
	for i in inputs.size():
		line = inputs[i]
		if i < 4:
			run_case(model,"inspect")
		refuse = true
		run_case(model,"give" if i >= 4 else "")
		refuse = false
	print("ANCHOR_AXES 174 VETO 26 ", checks)
	quit(1 if failed else 0)
