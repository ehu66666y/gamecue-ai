extends RefCounted
## An in-memory game world. The UI can change the desk between steps.

const Port := preload("res://addons/gamecue_reader/command_port.gd")
const Reader := Port.Reader
const TTL_MS := 30000
var _world := Reader.Live.Ledger.new()
var _labels := {}
var _revision := 1
var _generation := 1
var rack_here := false
var allowed := true


func _init() -> void:
	_world.reset(1)


func connect_actor(model: Reader.Head, actor := "keeper") -> Port:
	var reader := Reader.new(model)
	if not reader.configure({"label":["label", "贴签"]}, ["May", "小梅"], TTL_MS, _world):
		return null
	var glossary := Reader.Glossary.new()
	if not glossary.load_nouns(["spool", "spool rack", "lantern", "线轴", "线轴架", "灯笼"]):
		return null
	reader.set_glossary(glossary)
	return Port.new(reader, _observe.bind(actor), _check.bind(actor), _apply_and_verify.bind(actor))


func tagged(id: String) -> bool:
	return _labels.has(id)


func toggle_rack() -> void:
	rack_here = not rack_here
	_revision += 1


func toggle_permission() -> void:
	allowed = not allowed
	_revision += 1


func replace_items() -> void:
	_labels.clear()
	_generation += 1
	_revision += 1


func _available(id: String) -> bool:
	return allowed and not tagged(id) and (id in ["spool", "lantern"] or (id == "rack" and rack_here))


func _observe(actor: String) -> Dictionary:
	var items := []
	for row: Array in [["spool", "spool", "线轴", 1.0, 0.4, 3.0, -0.35],
			["lantern", "lantern", "灯笼", 3.0, 0.8, 1.0, 0.21],
			["rack", "spool rack", "线轴架", 2.0, 0.8, 2.0, 0.14]]:
		if _available(row[0]):
			items.append({"id":row[0], "generation":_generation, "label":row[1], "names":[row[2]],
				"verbs":["label"], "tags":[], "distance":row[3], "alignment":row[4],
				"player_distance":row[5], "horizontal":row[6]})
	return {"actor":actor, "revision":_revision, "items":items}


func _check(action: Dictionary, actor: String) -> String:
	if action.actor == actor and action.verb == "label" and action.generation == _generation \
			and _available(action.target):
		return ""
	return "unavailable"


func _apply_and_verify(action: Dictionary, actor: String) -> bool:
	if action.state != "running" or _check(action, actor) != "":
		return false
	_labels[action.target] = true
	_revision += 1
	return tagged(action.target)
