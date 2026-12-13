extends "res://demo/room_turns.gd"
## Separate speech acts from world references. The previous adapter is still replayable.
const History := preload("res://demo/room_history.gd")
var history := History.new()
var terms: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/phrasing.json"))
var _request := 0


func setup(world: World) -> void:
	super.setup(world)
	history.reset(world.variant)


func clear() -> void:
	_request += 1
	super.clear()


func _has(s: String, group: String) -> bool:
	return Match._any(s,terms[group])


func _wait(reason: String) -> void:
	source = reason
	if reason=="clarify":
		_explain()
	else:
		answer = "I’ll stay here." if w.en else "嗯，我先在这儿等着。"


func _fact(id: String) -> void:
	# Keep a single authored source of truth for both locales.
	var answer_key: String = talk._facts[id].phrases.front()
	_show(talk.turn(answer_key,"room",false))


func _social(s: String) -> bool:
	if Match._any(s,["笑话","段子","逗我","搞笑","joke","make me laugh","something funny","crack me up"]) and not Match._any(s,["别讲","不想听","no joke","don't tell","not a joke"]):
		_fact("joke")
		return true
	var morning := Match._any(s,["明早","明天早","明儿早","明儿个早","早饭","早餐","早点","早上","早晨","breakfast","brekkie","brekky","tomorrow morning","morning meal"])
	var food := Match._any(s,["吃","饭","早餐","早点","菜单","食堂","伙食","早餐","breakfast","brekkie","brekky","eat","food","menu","having"])
	var weather := Match._any(s,["天气","雨","放晴","晴天","天晴","晴不晴","预报","会晴","会不会晴","下不下","rain","raining","weather","sunny","forecast","clear up","pouring"])
	var tomorrow := Match._any(s,["明早","明天","明儿","明日","tomorrow","tmrw","tmr","morning"])
	var outlook := weather and (tomorrow or Match._any(s,["预报","天气","forecast","weather","雨啥时候","雨什么时候","雨几时"]))
	if morning and food and outlook:
		return false
	if morning and food and not Match._any(s,talk._facts.breakfast.exclude) and not Match._any(s,["在哪","要去","买","做法","有毒","吃不","起床","吃了","吃过","pay","cook","price","serving time","cost","served at","bring","bought"]):
		_fact("breakfast")
		return true
	if outlook and not Match._any(s,talk._facts.forecast.exclude) and not Match._any(s,["伞","雨衣","umbrella","raincoat","昨天","下周","next week","snow","下雪","气温","度","storm","过几天","前天"]):
		_fact("forecast")
		return true
	if Match._any(s,["你好","嗨","哈喽","哈啰","嘿","早安","早上好","晚上好","下午好","在吗","在不在","hello","hi","hey","hiya","howdy","good morning","good evening","yo","what's up","sup"]) and s.length()<38:
		_fact("hello")
		return true
	return false


func _target(id: String) -> void:
	if not w._seen(id) or id not in w.current.get("options",[]):
		_wait("clarify")
		return
	if w.choose(id).get("state") == "preview":
		source = "reference"
	else:
		_wait("clarify")


func _past(text: String, client: Node) -> void:
	var request := _request
	var last := history.recall(w.en)
	if client!=null and not warming and client.bundle_status.state=="ready" and history.count>1:
		var lines := {}
		for id in History.LINES:
			lines[id] = History.LINES[id][int(w.en)]
		var record := await history.journal.search(text,history.clock,216000,history.permitted,lines,client)
		if request!=_request:
			return
		if not record.is_empty():
			last = lines[record.fact]
	source = "memory"
	answer = last


func ask(text: String, client: Node = null) -> void:
	clear()
	if not Match.Rules.plain(text,256):
		_wait("none")
		return
	var s := text.strip_edges().to_lower().replace("’","'").replace("，",",").replace("。",".")
	s = s.replace("伞伞","伞").replace("umbrela ","umbrella ").replace("plz","please").replace("dont ","don't ")
	if w.current.get("state")=="thinking":
		w.cancel()
	var choosing: bool = w.current.get("state")=="clarify" and w.current.get("verb")=="bring"
	var waiting: bool = w.current.get("state")=="preview"
	var plain := Talk._key(s,true)
	if Match._any(s,["你还记得","上次发生","上次怎么","刚刚发生","刚才发生","刚才为什么","上回怎么","what happened","do you remember","last attempt","last thing"]):
		await _past(text,client)
		return
	var exit := _has(s,"exit")
	var wood := _has(s,"wood")
	var red := _has(s,"red")
	var blue := _has(s,"blue")
	var item := _has(s,"idle")
	var known := exit or wood or red or blue or item
	var polite := Match._any(s,["请","麻烦","能帮","能不能","可不可以","能给","可以帮","帮我","can you","could you","would you","please","mind grabbing","will you"])
	var question := _has(s,"question") or ((s.contains("?") or s.contains("？") or s.contains("吗")) and not polite)
	var refuse := _has(s,"negative")
	var reported := s.begins_with("我去") or _has(s,"narrative") or Match._any(s,["我刚","刚刚","过吗","谁让","i didn't ask","i never asked"])
	var correction := Match._any(s,["改成","换成","换个","改拿","换蓝","换红","还是拿","说错","算了拿","actually","i mean","make that","instead","on second thought"])
	if correction and red and blue:
		var cut := maxi(s.rfind(","),s.rfind("."))
		for word in ["改成","换成","改拿","换蓝","换红","还是拿","actually","make that","i mean","on second thought"]:
			cut = maxi(cut,s.rfind(word))
		if cut>0:
			var tail := s.substr(cut)
			if _has(tail,"red") != _has(tail,"blue") and not _has(tail,"negative") and not reported and not question:
				red = _has(tail,"red")
				blue = not red
				refuse = false
	if not reported and (talk.is_stop(text) or _has(s,"cancel") or plain in ["不","停","不要","不去","不走","不拿","no","stay","nope","nah","算了","别","等","停停停"]):
		w.cancel()
		source = "cancel"
		return
	if not known and not _has(s,"uncertain") and _social(s):
		return
	if talk.recognizes(text) and not (known and not question and _has(s,"pick")):
		await _aside(text,client,waiting)
		return
	var near := _has(s,"near")
	var far := _has(s,"far")
	var actor := _has(s,"actor")
	var player := _has(s,"player")
	var left := _has(s,"left")
	var right := _has(s,"right") or plain=="right"
	# A recipient alone is not a distance anchor, and colour can describe a different object.
	if choosing and not item and (red or blue) and Match._any(s,["天","灯","帽","车","衣","钥匙","鞋","墙","箱","sky","hat","box","lamp","coat","shirt","shoes","key","car","wall"]):
		await _aside(text,client,false)
		return
	if not (near or far) and (red or blue or item or exit or wood or Match._any(s,["to me","to you","from me","from you","from mei","to mei"])):
		actor = false
		player = false
	var relation := near or far or actor or player or left or right
	var indirect := Match._any(s,config.indirect)
	var mixed := (red and blue) or (left and right) or (near and far) or (actor and player)
	var indecisive := Match._any(s,["还是","随便","哪个","哪把","任意","都行","either"," or ","not sure","whichever","any one","dunno"])
	if choosing and relation and not (item or red or blue) and Match._any(s,["灯","箱","钥匙","吃","超市","车","lamp","box","key","car","coat","bike","food"]):
		await _aside(text,client,false)
		return
	if choosing and ((relation and question) or mixed or (indecisive and not correction)) and not (reported or indirect or refuse):
		_wait("clarify")
		return
	if (reported or refuse or question) and (known or relation or indirect):
		if not (polite and not reported and not _has(s,"question") and Match._any(s,["能不能","可不可以"])):
			if refuse and not question and not reported and Match._any(s,["别","不要","不用","不必","don't","do not"]):
				w.cancel()
				source = "cancel"
			else:
				_wait("none")
			return
	if choosing and (mixed or (not correction and red and blue)):
		_wait("clarify")
		return
	if choosing and not exit and not wood and (red or blue or relation) and not indirect:
		if (red or blue) and relation:
			_wait("clarify")
		elif red or blue:
			var concise := s.length() <= (19 if w.en else 8)
			if item or concise or _has(s,"pick"):
				_target(w._key("red" if red else "blue"))
			else:
				_wait("none")
		elif left or right:
			_select("player.near" if left else "actor.near")
		elif actor != player and not mixed:
			_select(("actor" if actor else "player")+(".far" if far else ".near"))
		else:
			_wait("clarify")
		return
	if choosing and not (exit or wood or indirect) and (_has(s,"uncertain") or plain in ["这个","那个","不确定","都可","随你吧","那一个","either one","that","any","both","maybe","one"]):
		_wait("clarify")
		return
	if (exit and wood) or ((exit or wood) and (red or blue or item)):
		_wait("clarify")
		return
	if not question and not reported and not refuse:
		if exit and _has(s,"visit"):
			await w.ask("Walk to the door")
			return
		if wood and _has(s,"warm"):
			await w.ask("Light the stove")
			return
	if not known and not relation and not indirect and _social(s):
		return
	await super.ask(text,client)
