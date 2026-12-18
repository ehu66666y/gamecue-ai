extends SceneTree
const Live := preload("res://addons/gamecue_ai/live_commands.gd")
var checks := 0


func check(ok: bool, name: String) -> void:
	checks += 1
	if not ok:
		push_error(name)


func _init() -> void:
	var live := Live.new()
	check(live.configure({"light":["light"]}), "configure")
	var rows := []
	var words := {}
	for i in 32:
		var label := "Torch %d" % i
		var names := [label.to_lower(),"灯%d" % i]
		words[label] = "not a supplied fold"
		for raw in names:
			words[raw] = "ignored"
		var item := {"id":"id%d" % i, "generation":9007199254741111+i, "label":label, "names":names,
			"tags":["on"], "verbs":["light"], "distance":1.2, "alignment":0.4, "horizontal":0.3, "player_distance":2}
		if i%3==1:
			item.erase("player_distance")
		if i%5==1:
			item.search = "lit"
		rows.append(item)
	var host := {"actor":"player","revision":9007199254741117,"items":rows}
	live.set("_known_words",words)
	live.set("_dialogue_read",host)
	var sample: Dictionary = live.get("_dialogue_read")
	check(not sample.is_empty() and sample.is_read_only(), "immutable container")
	check(sample.visible.is_read_only() and sample.visible.size()==64 and sample.visible.has("torch 1"), "known folds only")
	check(sample.frame.is_read_only() and sample.frame.items.is_read_only(), "frame wrapper")
	check(sample.view.is_read_only() and sample.view.items.is_read_only(), "view wrapper")
	check(not is_same(sample.frame,host) and not is_same(sample.frame.items,rows), "private arrays")
	for i in rows.size():
		var copy: Dictionary = sample.frame.items[i]
		var old: Dictionary = rows[i]
		check(is_same(copy,sample.view.items[old.id]),"shared only within snapshot")
		check(copy == old and copy.is_read_only() and not is_same(copy,old),"immutable row")
		check(not old.is_read_only(),"host row unaffected")
		for k: String in ["names","tags","verbs"]:
			check(copy[k].is_read_only() and not is_same(copy[k],old[k]) and not old[k].is_read_only(),"nested ownership")
		old.generation += 1
		old.names[0] = "changed"
		old.tags.clear()
		old.verbs.clear()
		check(copy.generation+1 == old.generation and copy.names[0] != "changed","private generation and aliases")
		check(copy.verbs == ["light"] and copy.tags == ["on"], "private permissions")
	check(sample.frame.revision==9007199254741117, "64-bit revision")
	for key: String in ["generation","id","tags","verbs","names","label","horizontal","alignment","player_distance","distance"]:
		var bad: Dictionary = sample.frame.duplicate(true)
		bad.items[0][key] = null
		live.set("_dialogue_read",bad)
		check(live.get("_dialogue_read").is_empty(),"reject invalid "+key)
	live.set("_dialogue_read",sample)
	check(live.get("_dialogue_read").is_empty(),"reject supplied proof")
	var omitted: Dictionary = sample.frame.duplicate(true)
	omitted.items[0].names.append("another name")
	live.set("_dialogue_read",omitted)
	check(live.get("_dialogue_read").visible.is_empty(),"unknown alias disables coverage")
	words["bad<>word"] = "valid"
	live.set("_known_words",words)
	var bad: Dictionary = sample.frame.duplicate(true)
	bad.items[0].label = "bad<>word"
	live.set("_dialogue_read",bad)
	check(live.get("_dialogue_read").is_empty(),"reject supplied spelling")
	live.set("_dialogue_read",sample.frame)
	var second: Dictionary = live.get("_dialogue_read")
	check(not is_same(second.frame,sample.frame) and second.frame==sample.frame,"fresh assignment even of a prior sealed frame")
	live.set("_dialogue_read",{})
	check(live.get("_dialogue_read").is_empty(),"release")
	print("REPORT:",checks)
	quit()
