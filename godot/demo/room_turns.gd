extends RefCounted
## Game-owned context. All selections still need a live, manual confirmation.
const Talk := preload("res://addons/gamecue_ai/side_dialogue.gd")
const Space := preload("res://addons/gamecue_ai/spatial_choice.gd")
const Reader := preload("res://addons/gamecue_ai/local_reader.gd")
const Match := preload("res://addons/gamecue_ai/affordances.gd")
const World := preload("res://demo/cabin_world.gd")
var talk := Talk.new()
var reader := Reader.new()
var _prefill := Reader.new()
var warming := false
var _tried := false

## Idle work on a second thread handle. The native decoder is serialized.
## Never put a player request behind prefill, or start a second warmup.
func prewarm(client: Node) -> bool:
	if _tried or review != "" or client == null or client.bundle_status.tier != "generate":
		return false
	_tried = true
	warming = _prefill.start(config.prompt,"…",config.ids,2500)
	return warming


func close() -> void:
	_prefill.close()
	reader.close()


var config: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/relations.json"))
var w: World
var answer := ""
var source := ""
var review := ""
var composing := false
var _proof := {}
var _scope := []
var _review_rows := []
var _relation := ""
var _pack: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/side_dialogue.json"))


func setup(world: World) -> void:
	w = world
	clear()
	talk.configure(_pack, int(w.en))


func clear() -> void:
	reader.cancel()
	talk.invalidate()
	review = ""
	composing = false
	answer = ""
	source = ""


func _rows(ids: Array) -> Array:
	var result := []
	for id in ids:
		if not w._seen(id):
			return []
		var item: Node2D = w.objects[id]
		if "umbrella" not in item.tags or "bring" not in item.verbs:
			return []
		result.append({"id":id, "generation":item.generation, "position":Vector3(item.position.x,item.position.y,0)})
	return result


func _pick(rows: Array, relation: String) -> Dictionary:
	# Player stands at the left window. Mei's position comes from the moving body.
	var x := w.body.position.x if relation.begins_with("actor.") else 76.0
	return Space.pick(rows,Vector3(x, w.FLOOR_Y-110, 0),relation.ends_with(".far"),2.0)


func can_confirm() -> bool:
	if composing or review != "" or w.current.get("state") != "preview":
		return false
	if _proof.get("token","") != w.current.token:
		return true
	var pick := _pick(_rows(_scope),_relation)
	return pick.get("id") == _proof.id and pick.get("generation") == _proof.generation


func _explain() -> void:
	answer = "Which umbrella? Point at one, or say who it should be close to." if w.en else "是哪把伞？说说离谁近，或者指给我看。"
	source = "clarify"


func _select(relation: String, model := false) -> void:
	var options: Array = w.current.get("options",[])
	var pick := _pick(_rows(options),relation)
	if not pick.is_empty() and w.choose(pick.id).get("state") == "preview":
		_scope = options.duplicate()
		_relation = relation
		_proof = pick
		_proof.token = w.current.token
		source = "review" if model else "spatial"
		answer = ""
	else:
		_explain()


func poll() -> bool:
	if warming and not _prefill.poll().is_empty():
		warming = false
	var expired := talk.expire()
	if not expired.is_empty():
		_show(expired)
		return true
	var result := reader.poll()
	if result.is_empty() or review == "":
		return false
	var live: bool = w.current.get("state") == "clarify" and w.current.token == review and _rows(w.current.options) == _review_rows
	review = ""
	if live and result.get("id") == "actor.near" and result.get("margin",0) >= 1.5:
		_select("actor.near",true)
	else:
		_explain()
	return true


func _show(reply: Dictionary) -> void:
	answer = reply.text
	source = reply.source


func _search(client: Node, reply: Dictionary) -> void:
	# Normalize regional wording only for lookup. Never rewrite the player’s control input.
	reply.request.input = reply.request.input.replace("明儿早","明天早上").replace("啥","什么")
	var result: Dictionary = await client.search(reply.request,"intent")
	var ids: Array = result.get("matches",[])
	var id: String = ids[0] if ids.size() == 1 and result.get("source") == "model" else ""
	var value := talk.complete(reply.turn,id)
	if not value.is_empty():
		_show(value)


func _aside(text: String, client: Node, waiting: bool) -> void:
	var local: bool = not warming and client != null and client.bundle_status.state == "ready"
	var reply := talk.turn(text,"room",waiting,"rank" if local else "offline",100)
	match reply.route:
		"cancel":
			w.cancel()
		"choice":
			if reply.choice == "stay":
				w.cancel()
			else:
				answer = "All set. Press Confirm when you're ready." if w.en else "好，点确认行动我就出发。"
		"clarify":
			answer = "I'll wait for you to decide." if w.en else "没关系，我等你想好。"
		"unrelated":
			_show(reply)
			if reply.has("request"):
				await _search(client,reply)


func ask(text: String, client: Node = null) -> void:
	clear()
	var lower := text.to_lower().strip_edges()
	var state: String = w.current.get("state","")
	if state == "thinking":
		w.cancel()
	var waiting := state == "preview"
	var choosing: bool = state == "clarify" and w.current.get("verb") == "bring"
	var stop := talk.is_stop(text) or lower.begins_with("不去") or lower.begins_with("不走") or Match._any(lower,["别动","别拿","别递","不要走","别给","不要拿","stop","cancel","don't go","don't bring"])
	if stop or lower in ["no","不要","算了","stay","不去","no thanks"]:
		w.cancel()
		return
	if talk.recognizes(text):
		await _aside(text,client,waiting)
		return
	var relation := Space.interpret(text,config)
	var umbrella := Match._any(lower,["伞","umbrella","parasol"])
	var one := Match._any(lower,["一把","那把","这把","一柄"])
	var giving := Match._any(lower,w.recipe.verbs.bring)
	var speech := Match._any(lower,["打算","计划","本来","我想去","i plan","i intend","maybe","i was going","suppose","要是","如果"])
	var question := Match._any(lower,w.recipe.questions)
	var forbidden := Match._any(lower,w.recipe.stop)
	if relation != "" and (choosing or umbrella or (one and giving)):
		if relation == "unclear" or speech or question or (not giving and not choosing) or (forbidden and "不用跑" not in lower):
			_explain()
			return
		if Match._any(lower,["红","蓝","red","blue","door","wood","门","炉","柜子","灯","箱","lamp","box","bicycle","coat","bike","钥匙","吃","dinner","lunch"]):
			_explain()
			return
		if not choosing:
			w.focus = ""
			await w.ask("Bring an umbrella")
		if w.current.get("state") != "clarify":
			if w.current.get("state") != "preview":
				_explain()
			return
		if relation == "review":
			if not warming and client != null and client.bundle_status.tier == "generate" and reader.start(config.prompt,text,config.ids,300):
				review = w.current.token
				_review_rows = _rows(w.current.options)
				answer = "Let me check which one I can reach." if w.en else "我看看哪把好拿。"
				source = "pending"
			else:
				_explain()
		else:
			_select(relation)
		return
	if choosing and lower in ["红色","蓝色","红伞","蓝伞","红的","蓝的","red","blue","red one","blue one"]:
		var color := "red" if "红" in lower or "red" in lower else "blue"
		var id := w._key(color)
		if w._seen(id) and id in w.current.options:
			w.choose(id)
		return
	var command := false
	for terms in w.recipe.verbs.values():
		if Match._any(lower,terms):
			command = true
	var named := umbrella or Match._any(lower,["门","柴","炉","挡雨","雨具","door","fire","stove","wood","rainwear","rain cover"]) or Match._any(lower,w.recipe.point)
	if not named:
		await _aside(text,client,waiting)
		return
	if speech or (question and named) or (forbidden and named):
		answer = "I’ll wait for a clear request." if w.en else "我先不动，等你说好。"
		return
	if not command or not named or question or forbidden or (waiting and lower in ["去","go"]):
		await _aside(text,client,waiting)
		return
	await w.ask(text,null if warming else client)
