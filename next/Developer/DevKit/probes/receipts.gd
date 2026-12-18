extends SceneTree
const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
var checks := 0
var starts := 0
var writes := 0
var verified := 0
var mode := 0
var flow: Reader


func need(ok: bool, label: String) -> void:
	if not ok:
		push_error(label + " case " + str(mode))
	checks += 1


func look(version := 1, covered := false, allowed := true) -> Dictionary:
	var desk := {"id":"v", "generation":version, "label":"vase", "verbs":["label" if allowed else "move"],
		"tags":[], "names":["花瓶"], "distance":1.0, "alignment":0.5}
	return {"actor":"reader","revision":1,"items":[] if covered else [desk]}


func gate(cmd: Dictionary) -> String:
	if (mode == 8 and cmd.state == "preview") or (mode == 10 and cmd.state == "running"):
		flow.invalidate()
	return "denied" if mode == 6 or cmd.target != "v" or cmd.verb != "label" else ""


func apply(cmd: Dictionary) -> bool:
	writes += 1
	if mode == 13:
		flow.invalidate()
	return mode != 12 and cmd.target == "v" and cmd.verb == "label"


func _init() -> void:
	var source := FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")
	var model := Reader.Head.new()
	if not model.load_bytes(source):
		quit(1)
		return
	for i: int in [0,7,12,source.size()-1,source.size() >> 1]:
		var copy := source.duplicate()
		copy[i] ^= 1
		need(not Reader.Head.new().load_bytes(copy),"integrity")
	for text: String in ["Label the vase.","帮我把花瓶贴签。","I need this vase for work tomorrow. Can you label it?"]:
		for m in 14:
			mode = m
			flow = Reader.new(model)
			if not flow.configure({"label":["label","贴签"]},[],4):
				quit(1)
				return
			var old := flow.ask(text,look(),1)
			need(old.can_confirm and old.target == "v" and old.token != "","first preview")
			if m in [1,2,3,9]:
				var next := ["","Stop!","The sign reads: label the vase.","早餐想吃什么？"]
				var fresh := flow.ask(text if m == 9 else next[m],look(),2)
				need(old.token != fresh.token and fresh.can_confirm == (m == 9),"prior retired")
			var view := look(2) if m == 4 else (look(1,true) if m == 5 else look())
			var begin := flow.confirm(old.token,view,5 if m == 7 else 2,gate)
			need(begin == (m == 0 or m >= 10),"confirmation")
			starts += int(begin)
			need(not flow.confirm(old.token,view,2,gate),"second start")
			var before := writes
			var done := flow.settle(old.token,look(1,false,false) if m == 11 else look(),3,gate,apply)
			need(done == (m == 0),"acknowledgement")
			verified += int(done)
			need(not flow.settle(old.token,look(),4,gate,apply),"second effect")
			need(writes-before == (1 if m == 0 or m >= 12 else 0),"effect count")
	print("RECEIPTS ",checks," ",starts," ",writes," ",verified)
	quit()
