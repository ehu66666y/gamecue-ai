extends "res://demo/companion_session.gd"
## 0.7 Rain House bindings. The planner knows neither how to transfer an item nor how to start a walk.
const Adaptive := preload("res://addons/gamecue_ai/adaptive.gd")
const Review := preload("res://addons/gamecue_ai/adaptive_review.gd")
const ANCHORS := ["请把离你最近、伸手就够得着的那把伞递给我。Pass me the easiest umbrella for you to reach.",
	"我想聊聊天，不需要你拿伞。No request, just a conversation."]
var planner := Adaptive.new()
var worker := Review.new()
var trace := {}
var options := {"budget_us":200000,"cache":true,"experts":true}
var _warming_anchors := false
var _job := -1
var _initial := 0
var _proof_view := {}


func setup(world: World) -> void:
	super.setup(world)
	planner.reset()
	_proof_view = {}
	if options.cache:
		planner.prepare(_context(true))


func _context(choosing: bool) -> Dictionary:
	var items := []
	for color in ["red","blue"]:
		var id := w._key(color)
		if w._seen(id):
			var obj: Node2D = w.objects[id]
			var p := obj.position
			items.append({"id":id,"generation":obj.generation,"aliases":terms[color],"x":p.x,
				"player_distance":p.distance_to(Vector2(76,w.FLOOR_Y-110)),
				"actor_distance":p.distance_to(Vector2(w.body.position.x,w.FLOOR_Y-110))})
	var actions := []
	if w._seen("exit"):
		actions.append({"id":"exit","aliases":["门口","门边","门前","门外","大门","门那","门旁","门边上","出口","门那里","门那边","门","door","doorway","entrance","exit","threshold","gate"],"verbs":terms.visit})
	if w._seen("wood"):
		actions.append({"id":"wood","aliases":["火炉","火堆","炉","柴","篝火","壁炉","生火","点火","火盆","火塘","fire","firewood","stove","wood","logs","fireplace","campfire","kindling","hearth"],"verbs":terms.warm})
	return {"actor":"mei","revision":w.epoch,"language":"en" if w.en else "zh","choosing":choosing,
		"targets":items,"actions":actions,"nouns":terms.idle,"locked":w.locked,"wet":w.wet,
		"distractors":["灯","箱","钥匙","车","雨衣","帽","衣服","鞋","墙","天空","衬衫","头发","lamp","box","key","car","coat","bike","hat","shirt","shoes","sky","wall","jacket","hair","dress"]}


func clear() -> void:
	super.clear()
	if _job>=0:
		worker.cancel()
	_job = -1
	trace = {}


func prewarm(client: Node) -> bool:
	if client==null or client.bundle_status.state!="ready" or _tried or review!="" or not options.experts:
		return false
	var generative: bool = client.bundle_status.tier=="generate"
	if generative:
		super.prewarm(client)
	else:
		_tried = true
	_warming_anchors = worker.begin(0,"warmup","reach",config.prompt,ANCHORS,client.bundle_status.tier,2000000,false,true)
	warming = warming or _warming_anchors
	return warming


func close() -> void:
	worker.close()
	super.close()


func _resolve(record: Dictionary) -> void:
	if record.is_empty() or review=="" or record.ticket!=_job:
		return
	var same: bool = w.current.get("token")==review and w.current.get("state")=="clarify" and w.current.get("verb")=="bring"
	review = ""
	_job = -1
	trace = planner.finish(record.ticket,_context(true) if same else {},record.get("votes",[]),record.get("calibration",{}))
	if trace.is_empty():
		return
	var pos := 0
	for i in trace.stages.size():
		if trace.stages[i].stage=="route":
			pos = i+1
	for stage in record.get("stages",[]):
		trace.stages.insert(pos,stage)
		pos += 1
	if trace.decision=="propose" and same and trace.target in w.current.options:
		_select("actor.near",true)
		if w.current.get("target")!=trace.target:
			w.cancel()
			_explain()
		else:
			_proof_view = {"token":w.current.token,"context":trace.context.duplicate(true)}
	elif same:
		_explain()
		if record.get("timeout",false) or trace.reason=="timeout":
			source = "timeout"
	trace.elapsed_us = Time.get_ticks_usec()-_initial


func poll() -> bool:
	var record := worker.poll()
	if _warming_anchors and not record.is_empty() and record.ticket==0:
		_warming_anchors = false
		if not _prefill._worker.is_started():
			warming = false
	var changed := super.poll()
	if _warming_anchors:
		warming = true
	if record.is_empty() or _job<0:
		return changed
	_resolve(record)
	return true


func can_confirm() -> bool:
	if not super.can_confirm():
		return false
	return _proof_view.get("token")!=w.current.token or _proof_view.context==_context(_proof_view.context.choosing)


func _preview(id: String) -> void:
	if id in ["wood","exit"]:
		await w.ask("Light the stove" if id=="wood" else "Walk to the door")
		source = "reference"
	elif w.current.get("state")!="clarify":
		w.focus = ""
		await w.ask("Bring an umbrella")
	if id not in ["wood","exit"] and w.current.get("state")=="clarify":
		if trace.relation in ["actor.near","actor.far","player.near","player.far"]:
			_select(trace.relation)
		else:
			_target(id)
	if w.current.get("state")!="preview" or w.current.get("target")!=id:
		if w.current.get("state")=="preview":
			w.cancel()
		_explain()
		trace.decision = "clarify"
		trace.reason = "unavailable"
		trace.requires_confirmation = false
		trace.target = ""
		trace.operations = []
	else:
		_proof_view = {"token":w.current.token,"context":trace.context.duplicate(true)}


func _speaker_fact(s: String) -> bool:
	var morning := s.replace("一早","早").replace("明个","明天")
	var tomorrow := Match._any(morning,["明早","明天","明儿","明日","明晚","tomorrow","tmrw","tmr"])
	var weather := Match._any(s,["天气","下雨","有雨","放晴","雨停","晴天","预报","rain","weather","sunny","forecast","clear up"])
	if tomorrow and weather and not Match._any(s,talk._facts.forecast.exclude) and not Match._any(s,["早餐","早饭","吃","breakfast","雪","温度","几度","snow","storm","wind","温"]):
		_fact("forecast")
		return true
	if Match._any(s,["早啊","早呀","早上好","好久不见","long time no see","heyyy","hey there","how's it going","good to see you"]) or s.begins_with("morning,") or s in ["morning","早","哟"]:
		_fact("hello")
		return true
	return _social(morning)


func ask(text: String, client: Node = null) -> void:
	clear()
	_initial = Time.get_ticks_usec()
	if w.current.get("state")=="thinking":
		w.cancel()
	var choosing: bool = w.current.get("state") in ["clarify","preview"] and w.current.get("verb")=="bring"
	var s := text.strip_edges().to_lower().replace("’","'")
	var request_item := Match._any(s,terms.idle) and Match._any(s,terms.pick)
	trace = planner.decide(text,_context(choosing or request_item),options)
	var serial := _request
	var local: Dictionary = trace
	match local.decision:
		"cancel":
			w.cancel()
			source = "cancel"
		"ignore","defer":
			if local.reason=="question" and _speaker_fact(s):
				local.decision = "aside"
			else:
				_wait("none")
		"propose":
			await _preview(local.target)
		"review":
			if w.current.get("state")!="clarify" or w.current.get("verb")!="bring":
				w.focus = ""
				# Do not promote or discard a single visible option while awaiting clarification.
				await w.ask("Bring an umbrella", null, true)
			var left := int(options.budget_us) - (Time.get_ticks_usec()-_initial)
			if w.current.get("state")=="clarify" and not warming and client!=null and client.bundle_status.state=="ready" and worker.begin(local.ticket,text,local.target,config.prompt,ANCHORS,client.bundle_status.tier,left,client.bundle_status.tier=="generate"):
				review = w.current.token
				_job = local.ticket
				source = "pending"
			else:
				if w.current.get("state")=="preview":
					w.cancel()
				_explain()
				local.decision = "clarify"
				local.target = ""
				local.reason = "unavailable" if left>0 else "timeout"
		"clarify":
			if w.current.get("state")!="clarify" and request_item:
				w.focus = ""
				# Do not promote or discard a single visible option while awaiting clarification.
				await w.ask("Bring an umbrella", null, true)
			if w.current.get("state")=="preview":
				w.cancel()
			_explain()
		_:
			if Match._any(s,["你还记得","上次发生","刚才发生","刚刚发生","刚才为什么","what happened","do you remember","last attempt"]):
				await _past(text,client)
			elif _speaker_fact(s):
				pass
			elif choosing and not request_item:
				await _aside(text,client,w.current.get("state")=="preview")
			else:
				# Base adapter retains object discovery, semantic retrieval and catalog replies.
				await super.ask(text,client)
				if _request!=serial+1:
					return
				trace = local
				serial = _request
				if w.current.get("state")=="clarify":
					trace.decision = "clarify" if source=="" else "aside"
				elif w.current.get("state")=="preview" and source in ["spatial","reference",""]:
					trace.decision = "propose"
					trace.target = w.current.target
					trace.requires_confirmation = true
					trace.operations = [{"type":"propose","target":trace.target,"condition":""}]
	if serial!=_request:
		return
	trace.elapsed_us = Time.get_ticks_usec()-_initial
	if review=="":
		var host_us: int = trace.elapsed_us
		for stage in trace.stages:
			host_us -= stage.us
		trace.stages.append({"stage":"host","result":source if source!="" else str(w.current.get("state","idle")),"us":maxi(0,host_us)})
