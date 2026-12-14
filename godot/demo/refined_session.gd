extends "res://demo/adaptive_session.gd"
## Rain House bindings for the second 0.7 pass. The optional speech-act head
## never supplies IDs. All effects remain behind the room's live receipt.
const Refined := preload("res://addons/gamecue_ai/refined.gd")


func _init() -> void:
	var current := Refined.new()
	current.load_profile()
	planner = current


func _context(choosing: bool) -> Dictionary:
	var ctx := super._context(choosing)
	for action in ctx.actions:
		if action.id=="exit":
			action.verbs = action.verbs + ["check","hurry","pop","guard","stay at","看看","守"]
		elif action.id=="wood":
			action.aliases = action.aliases + ["火","火苗","营火","木头"]
			action.verbs = action.verbs + ["点着","生个","build","spark","relight","tend","set up"]
	return ctx


func _speaker_fact(s: String) -> bool:
	# Preserve the scope of authored facts. A question about current rain
	# should not silently turn into a promise about the following day.
	var weather := Match._any(s,["下雨","有雨","雨势","大雨","雨停","雨要","雨啥","雨还","放晴","天晴","天气","预报","雨会","在下","rain","rainy","raining","weather","forecast","sunshine","sunny","pouring","clear up"])
	var asks := Match._any(s,["什么","会","多久","多长","几","啥","吗","嘛","没","呢","不","如何","?","？","how","when","will","still","forecast","today","tomorrow"])
	var unsupported := Match._any(s,["伞","车","雪","温度","气温","风力","哪里","台风","明年","昨天","上周","下周","地震","snow","storm","wind","degrees","umbrella","yesterday","next week","breakfast"])
	if weather and asks and not unsupported:
		_fact("forecast")
		if not Match._any(s,["明天","明早","明儿","明日","tomorrow","tmrw","tmr"]):
			answer = "It's raining here. The ferry forecast says it should clear by morning." if w.en else "这儿还在下雨。渡口的预报说明早会停。"
		return true
	if Match._any(s,["morning meal","早点吃","明早吃","明早喝"]) and not Match._any(s,talk._facts.breakfast.exclude):
		_fact("breakfast")
		return true
	if Match._any(s,["good afternoon","good to see you","晚上好","日安","哈喽","早上好"]) and s.length()<35:
		_fact("hello")
		return true
	return super._speaker_fact(s)


func ask(text: String, client: Node = null) -> void:
	var token: String = w.current.get("token","")
	await super.ask(text,client)
	if trace.get("input")!=text or token.is_empty() or w.current.get("token")!=token:
		return
	# A denial cannot leave the old confirmation button live. Chatter, however,
	# should not invalidate a deliberate pending choice.
	if trace.decision=="ignore" and trace.reason in ["negated","invalid"] and w.current.get("state")=="preview":
		w.cancel()
		trace.decision = "cancel"
		trace.operations = [{"type":"cancel","target":"","condition":""}]
		source = "cancel"
