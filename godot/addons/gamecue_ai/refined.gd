@tool
extends "res://addons/gamecue_ai/adaptive.gd"
## Turn-level constraints for the 0.7 planner. The speech-act head can suppress
## a choice. Object identity and permission are supplied only by the game.
const Speech := preload("res://addons/gamecue_ai/turn_model.gd")
const RETRACT := [
	"停止", "停住", "停一下", "中止", "终止", "作罢", "撤掉", "撤单", "撤了", "撤回", "取消", "取消掉", "别继续", "先放下", "作废", "都别",
	"都不", "不必了", "不需要", "不借", "不要了", "不拿", "别借", "用不上", "别送", "不用送", "不劳", "留在原地", "先不选", "先不要", "我有了",
	"我自己有", "自己带了", "我自己来", "算啦", "取消吧", "别折腾", "就这样吧", "收起来", "不用麻烦", "不麻烦", "退回", "不用管", "withdraw",
	"withdrawal", "drop that", "end this", "call that off", "收回", "打消", "打断", "撤销", "停了吧", "先停", "别忙",
	"不用啦", "不用借", "不要借", "不想要了", "不需要了", "不麻烦你", "ignore that", "ignore my", "scratch", "disregard",
	"drop the", "call it off", "forget", "leave them", "leave both", "leave everything", "keep them",
	"keep both", "all set", "no more", "i'll pass", "i pass", "don't need", "don't want", "i won't",
	"i won't be", "don't bother", "let's not", "lets not", "cancel", "stand still", "stay there",
	"stay here", "stay put", "hold off", "hold up", "stop", "abort", "nevermind", "never mind",
	"never needed", "leave me", "no thanks", "i have my own", "i brought", "got my own", "i'm good",
	"i'm fine",
]
const HARD_STOP := [
	"停", "停下", "停手", "停住", "停止", "别动", "原地", "中止", "取消", "打住", "stop", "stand down", "cancel", "freeze",
	"halt",
]
const REVISION := [
	"改", "不对", "换", "等一下", "等等", "打错", "看错", "说错", "错了", "反了", "我现在", "决定", "选定", "要的是", "我选", "我改", "我换",
	"打岔", "噢不", "不不", "错", "最终", "其实", "还是", "重新", "算了", "算啦", "想想", "倒是", "口误", "更合适", "actually",
	"correction", "wait", "hang on", "whoops", "oops", "sorry", "i meant", "i mean", "make it",
	"make that", "change", "instead", "rather", "on second thought", "scratch", "hold on", "hold up",
	"belay", "second thought", "no i", "in mind", "meant", "now", "never mind", "nevermind", "no wait",
	"let's do", "but now", "i changed", "switch", "but i", "not that", "wrong", "nope",
]
const PAST := [
	"昨天", "昨晚", "以往", "上次", "上回", "前天", "记得", "曾经", "那年", "那天", "那会", "从前", "当年", "以前", "过去我", "原先",
	"过去的", "上学", "去年", "前年", "回忆", "想起", "那时", "小时候", "总会", "从小", "曾用", "当时", "小时", "儿时", "见过", "用过",
	"拿过", "去过", "听说", "说起", "提起", "聊到", "听见", "听到", "有人说", "你说过", "写着", "写的", "他说", "她说", "我说过", "我说的",
	"我梦见", "以前的", "梦里", "回想", "yesterday", "once", "last", "ago", "back when", "used to", "we had",
	"we were", "i had", "back then", "in those days", "i'd always", "i used", "i remember", "remember",
	"when i", "when we", "reminds", "reminded", "remind me of", "my dad", "my mum", "i saw", "i saw you",
	"i owned", "i lost", "i borrowed", "i wore", "i bought", "i took", "we would", "i went", "i always",
	"i thought", "i was", "i've seen", "i told", "she said", "he said", "you said", "i said", "they said",
	"they told", "someone said", "i asked", "you asked", "i heard", "it says", "i read", "wasn't asking",
	"i didn't ask", "i didn't say", "would always",
]
const DISCARD := [
	"不要", "不用", "不选", "不拿", "不借", "别", "不是", "放着", "放那", "留下", "留下来", "你留", "留给", "归你", "你自己", "你用",
	"你拿着", "不动", "不碰", "不想", "不喜欢", "放回", "算了", "没说", "除外", "除了", "避开", "待着", "留在", "不要动", "扔下", "别管",
	"排除", "don't", "do not", "never", "not", "no", "didn't", "wasn't", "leave", "without", "rather than",
	"instead of", "except", "yours", "keep", "skip", "stay", "forget", "ignore", "avoid", "reject",
	"put back", "pass on", "scratch", "hold on to", "for yourself", "for someone", "leave out",
	"belongs to", "stay put", "over",
]
const OFFER := [
	"能不能", "可以", "方便", "可否", "给我", "帮忙", "帮我", "请", "借", "交给", "我要", "给咱", "替我", "劳烦", "帮", "挑", "归我",
	"选", "拿", "递", "我用", "就要", "就它", "带过", "带来", "麻烦", "走到", "你去", "去门", "lend", "pass", "hand", "grab",
	"gimme", "borrow", "give", "bring", "pick", "get", "fetch", "take", "want", "settle on", "lend me",
	"i'll", "i need", "i'd like", "please", "would you", "could you", "will you", "can you", "can i get",
	"can i have", "go for", "choose", "for me", "switch", "make it", "that'll do", "i prefer",
	"definitely", "would like", "bring me", "mind bringing", "mind taking", "mind lending",
	"mind picking", "mind handing", "mind fetching", "thanks", "i choose", "can i use",
]
const MISSING := [
	"再说一遍", "再说下", "没听清", "还没定", "没定", "再选", "还没想", "没想好", "选项", "哪几个", "哪几种", "有几把", "随意", "随你", "都好",
	"都行", "都可以", "没区别", "纠结", "哪个好", "没决定", "看你", "随便", "我指", "指的", "看着的", "手指", "刚指", "那一个", "这一个", "那一",
	"这一", "那顶", "这顶", "这支", "那支", "那个", "这个", "那把", "这把", "哪两把", "choices", "options", "choose from",
	"what have you got", "what are my", "which ones", "which two", "which one", "say again",
	"remind me which", "repeat", "can't decide", "can't pick", "not sure which", "colors again",
	"colours again", "区分", "就它", "you decide", "whichever", "either", "both", "don't mind",
	"doesn't matter", "pointing", "pointed", "this one", "that one", "over there", "right there",
	"this umbrella", "that umbrella", "looking at", "the other", "this thing", "that thing", "the one",
	"one of those", "one of these",
]
const OWN := [
	"你这", "你手", "你那", "你面前", "你边", "你那里", "你脚", "你身", "你旁", "你跟", "你近", "你远", "你站", "你走", "你离", "你站的",
	"你所在", "你眼前", "你眼下", "你的位置", "你自己的", "你自己", "你的距离", "同伴", "靠你", "挨你", "离你", "离他", "离它", "离她", "离小梅",
	"your", "you are", "you stand", "you'd", "by you", "by mei", "beside you", "from you", "to you",
	"near you", "near mei", "next to you", "for you", "closest you", "nearest you", "you have to",
	"you'll", "to mei", "from mei", "beside mei", "you can",
]
const MINE := [
	"近我", "我眼前", "我这", "我手", "我那", "我边", "我脚", "我身", "我旁", "我跟", "我站", "我的位置", "我自己", "靠我", "挨我", "离我",
	"我近", "我远", "离玩家", "我面前", "my", "by me", "i stand", "i'm standing", "where i", "from me", "beside me",
	"next to me", "to me", "near me", "closest me", "nearest me", "i am", "i can", "i'd have to",
	"player",
]
var head := Speech.new()
var _split := RegEx.create_from_string("[，。？！,;；!?…、.]+|\\b(?:but|and then|then)\\b")
var _marks := RegEx.create_from_string("(?=不要|换成|改拿|改成|不对|等等|别拿|\\b(?:not|instead of|rather than|without|actually|except|hang on|wait|scratch|no i|make that|i mean)\\b)")
var _cached := {}
var _scene := ""
var _profile := false


func load_profile(path: String = "res://data/turn_model.json") -> bool:
	_profile = head.load_profile(path)
	reset()
	return _profile


func reset() -> void:
	super.reset()
	_cached.clear()
	_scene = ""


static func _deny(s: String) -> bool:
	return _has(s,RETRACT) or _has(s,["没说","没讲","没提","没问","别理","就当","忘掉","当我没","刚才的不算","取消刚","不需要","不麻烦","不必拿","不必给","先不要","我不想要","先打住","不想借","什么也不","没必要","撤消","留着吧","不借了","hold your","take it back","cancel it","belay","never said","take that back","ignore the","don't do","i'm passing","don't get","we're good","we are good","never asked","can stop","not anymore","not after all","wrong chat","no umbrella","no umbrellas","don't bother","don't fetch","don't pick","no longer","not needed","skip it"])


static func _relative(s: String) -> String:
	# Direction and proximity have different frames of reference. Avoid assigning
	# the recipient in "hand it to me" as the origin of a distance comparison.
	var west := _has(s,["左","left","leftmost","left-hand","lhs"])
	var east := _has(s,["右","rightmost","right-hand","right side","right hand","the right","on your right","on my right","right one","rhs"]) or s=="right"
	var far := _has(s,["远","远端","更远","less close","not as close","more distant","far","farthest","furthest","distant","farther","further","longer walk","more steps","more walking"])
	var near := _has(s,["近","身边","旁","侧","跟前","跟旁","挨","靠你","靠我","边上","脚边","手边","身前","面前","那头","这头","这边","那边","伸手可及","nearest","closer","closest","beside","next to","near","nearest","nearer","your end","my end","shorter walk","short walk","your spot","by you","by me","by mei","your side","my side","your feet","my feet","right by","close to","right next"])
	if west or east:
		return "ambiguous" if west and east else ("left" if west else "right")
	if far and _has(s,["less close","not as close","more distant","on the far","farther","further","farthest","furthest","最远","更远"]):
		near = false
	if near==far:
		return "ambiguous" if near else ""
	var origin := s.replace("give it to me","").replace("hand it to me","").replace("pass it to me","").replace("bring it to me","").replace("递我手里","").replace("给我手里","").replace("往我这","").replace("往我手","")
	var actor := _has(origin,OWN)
	var player := _has(origin,MINE)
	if actor and player:
		if _has(origin,["离我","靠我","挨我","nearest to me","closest to me","from me","by me","my side"]):
			actor = false
		elif _has(origin,["离你","挨你","靠你","你边上","closest to you","from you","your side","to mei"]):
			player = false
	if actor==player:
		return "ambiguous"
	return ("actor" if actor else "player")+(".far" if far else ".near")


func _selection(s: String, items: Array) -> Dictionary:
	# Bind negation to its own mention. An excluded item is never selected by
	# elimination alone. The caller must also have named a positive alternative.
	var text := _split.sub(s,"|",true)
	text = text.replace(" and ","|").replace(" over ","|over ").replace("——","|").replace("算了换","|换").replace("算了我换","|我换").replace("no i ","|i ").replace("不对","|改成").replace("说反","|改成")
	text = _marks.sub(text,"|",true)
	var current := ""
	var excluded := {}
	var correction := false
	var conflict := false
	for chunk in text.split("|",false):
		var part: String = chunk.strip_edges()
		var reject := _has(part,DISCARD) and not _has(part,["switch","换成","改成","改拿","换蓝","换红","改选"])
		if " over " in part and not part.begins_with("over "):
			reject = _has(part.replace(" over "," "),DISCARD)
		var mentions := []
		for item in items:
			if _has(part,item.aliases):
				mentions.append(item.id)
		if mentions.size()>1:
			conflict = true
			continue
		if mentions.is_empty():
			if _has(part,["but","and","和","或"]):
				continue
			correction = correction or _has(part,REVISION) or part in ["不","不不","no","nah","nope"]
			continue
		var id: String = mentions[0]
		if reject:
			excluded[id] = true
			if current==id:
				current = ""
			continue
		var edit := correction or _has(part,REVISION) or _has(part,["i asked for","要的是","换成","我要","改选","scratch that","更合适"])
		if current!="" and current!=id and not edit:
			conflict = true
		if edit:
			conflict = false
			excluded.erase(id)
		current = id
		correction = false
	if conflict or current=="" or excluded.has(current):
		return _result("clarify","","conflicting_choices")
	return _result("propose",current,"positive_alternative")


func _resolve_turn(s: String, ctx: Dictionary, base: Dictionary, hint: Dictionary) -> Dictionary:
	var stem := s.strip_edges().rstrip("，。！…,.!?？ ")
	var end := _split.sub(stem,"|",true).rsplit("|",false,1)
	var last: String = end[-1].strip_edges() if not end.is_empty() else ""
	var hard := _has(stem,HARD_STOP) or stem in ["停","停吧","停了","别","不","不要","no","wait","cancel it"]
	var history := _has(stem,PAST)
	var changed := _has(stem,REVISION) or _has(stem,["现在","这次","这回","this time","now i","now please"])
	var speech: String = hint.get("label","") if hint.get("score",0.0)>=0.72 and hint.get("margin",0.0)>=0.40 else ""
	if base.reason=="quoted_or_conditional":
		return _result("ignore","","conditional")
	if _has(stem,["stop raining","rain stop","rain going to stop","雨停","雨会停","雨啥时候停","雨什么时候停"]) and _has(stem,["when","will","soon","什么时候","多久","几时","了吗","会不会","几点"]) and not stem.begins_with("stop"):
		return _result("aside","","weather_question")
	if _has(stem,["别停","不要停","don't stop","do not stop"]):
		return _result("ignore","","conditional")
	if hard and (_has(stem,["原地","停下","停止","打住","暂停","站住","停住","freeze","halt","cancel","stop"]) or stem=="停"):
		if not history or _has(stem,["停止","停下","取消","stop","cancel"]) and not _has(stem,["said","say","heard","听说","说过","他说","她说","asked","yesterday"]):
			if not _has(stem,["停在","门口停","等雨停","when the rain","rain stop","stop raining","stop by","stop picking","before we freeze","stop at","stop near","stop outside","stop in front","let the rain","停在","停到"]):
				return _result("cancel","","hard_stop")
	if base.reason=="too_many_clauses" or (base.decision=="defer" and not _has(stem,["forecast","rain","天气","下雨","雨停","雨势","笑话","joke"])):
		return {}
	var negated := _deny(stem)
	var named := []
	var tasks := []
	for row in ctx.get("targets",[]):
		if _has(stem,row.aliases):
			named.append(row)
	for action in ctx.get("actions",[]):
		if _has(stem,action.aliases) and _has(stem,action.verbs):
			tasks.append(action)
	var requested := _has(stem,OFFER)
	# Treat speech about the ability to perform an action as descriptive.
	# Never derive a positive task from a negated, conditional or quoted clause.
	if not tasks.is_empty():
		var descriptive := _has(last,["不能","不可","没法","无法","做不到","点不着","烧不着","生不了","走不到","到不了","禁止","不许","不准","没让","不是让","没打算","不该","别想","要是","不可以","不可能","我想知道","怎么才能","can't","cannot","unable","isn't","is not","couldn't","won't","shouldn't","wasn't","wouldn't","didn't","could we","can we","would it","is it possible","what if","why not","imagine","suppose","not allowed"])
		if descriptive and not _has(last,["能不能","可不可以"]):
			return _result("ignore","","description")
		if _has(last,["别","不要","不必","不用","不想","don't","do not","never","stop trying","no need"]):
			return _result("cancel","","task_refused")
	var task_change := tasks.size()==1 and _has(last,tasks[0].aliases) and _has(last,tasks[0].verbs) and not _has(last,DISCARD)
	var past_request := _has(stem,["听说","写着","她说","他说","你说过","上次","听见","我问过","my dad","remember when","you said","he said","she said","they said","i heard","last time","last year","used to","yesterday"])
	if history and not past_request and _has(stem,["我说的","我指的","我说的是"]) and named.is_empty() and _has(stem,MISSING):
		return _result("clarify","","no_reference")
	if (history and (not changed or past_request)) or (speech=="history" and not changed and not negated):
		if negated and not past_request and not _has(stem,["once","i had","i used","我以前","上次","那时","从小","i lost"]):
			return _result("cancel","","withdrawn")
		return _result("ignore","","reported" if history else "model_history")
	if task_change and not _has(last,["如果","要是","为啥","为什么","怎么","有没有","我打算","我想去","我去","我会","谁","why","when","how","what","who","where","did","i can","i will","i'll","if","i'm going","i might"]):
		if not _has(stem,["先别","不要","don't","not","never"]) or _has(stem,["，",",","instead","改","换","and"]):
			return _result("propose",tasks[0].id,"new_task")
	if negated and (_deny(last) or _has(last,["不算","别了","算了","不必","leave it","cancel","never mind","nevermind"])) and not _has(last,["忘了哪","forget which"]):
		if not named.size()>1 or not _has(last,DISCARD):
			return _result("cancel","","withdrawn")
	if not ctx.choosing or tasks.size()>0:
		return {}
	if named.size()>=2:
		if _has(stem,["两把都要","两把一起","or","both please","either","都要","都给我","一起拿"]) or "还是" in stem and (s.ends_with("?") or s.ends_with("？")):
			return _result("clarify","","multiple")
		return _selection(stem,named)
	if base.decision=="cancel" or negated:
		if _has(stem,["which","choices","options","哪几","没听清"]) and not hard:
			return _result("clarify","","repeat_options")
		return _result("cancel","","withdrawn")
	if _has(stem.replace("not as close","less close").replace("有没有",""),["别","不想","不要","不能","没让","没叫","不需要","不许","不是","不选","不准","没有","don't","didn't","do not","no","not","never","instead of","rather than","without","won't","wouldn't","can't"]):
		if _has(stem,MISSING):
			return _result("clarify","","no_reference")
		return _result("ignore","","negated")
	if _has(stem,ctx.get("distractors",[])) and not _has(stem,ctx.get("nouns",[])):
		return _result("aside","","other_subject")
	var request_question := _has(stem,["借","递","带给","给","劳烦","能帮","可否","mind bringing","mind passing","mind fetching","mind taking","mind lending","mind grabbing","可以","行吗","好吗","方便","能否","能不能","能借","借下","借给","借我","给我","可不可以","你能","帮我","挑","麻烦","请","would you","could you","will you","can you","can i have","can i get","can i borrow","could i","mind if","mind getting","please"])
	var question := _has(stem,["谁的","多少钱","为什么","为啥","怎么","是啥","是什么","what","where is","why","how","whose","who","did you","do you know"])
	if question and not request_question:
		if _has(stem,MISSING) or _has(stem,["which two","choices","可选","几种","挑什么"]):
			return _result("clarify","","repeat_options")
		return _result("aside","","other_subject") if named.is_empty() and not _has(stem,ctx.get("nouns",[])) else _result("ignore","","question")
	if _has(stem,["颜色还","没定","没选好","都可以","都行","都不要","哪一个","还没挑","难选","都好","both of them","either one","no preference","can't decide","have trouble deciding"]):
		return _result("clarify","","undecided")
	var relation := _relative(stem)
	if relation!="" and relation!="ambiguous" and (not s.ends_with("?") and not s.ends_with("？") or request_question) and (base.decision!="ignore" or base.reason=="question" or requested):
		var indices := _prepared if not _prepared.is_empty() else _indices(ctx.get("targets",[]))
		var target: String = indices.get(relation,"")
		if target=="" or (not named.is_empty() and target!=named[0].id):
			return _result("clarify","","ambiguous_space")
		return _result("propose",target,"spatial",relation)
	if named.size()==1 and (requested or request_question) and relation=="" and not _has(stem,["颜色好","喜欢","好看","坏","脏","破","漏","漂亮","looks","like the color","broken","pretty","nice","leak","lost","belongs","cost","colour of","color of","i plan","我打算","我去","我会"]):
		if not question and not _has(stem,["谁","在哪","是不是","你拿过","have you","is there","are you","can you see","which"]):
			return _result("propose",named[0].id,"named_request")
	if speech=="cancel" and named.is_empty() and base.decision in ["ignore","aside","clarify"] and not requested:
		return _result("cancel","","model_cancel")
	if base.decision in ["propose","review"] or base.reason in ["unavailable","budget","disabled","no_target"]:
		return {}
	if _has(stem,MISSING) or (speech=="clarify" and named.is_empty()):
		return _result("clarify","","no_reference")
	return {}


func decide(text: String, context: Dictionary, options: Dictionary = {}) -> Dictionary:
	var start := Time.get_ticks_usec()
	if not valid_input(text):
		return super.decide(text,context,options)
	var clean := text.to_lower().replace("’","'").replace("if you please","please").replace("if you would","please").replace("mind if i","can i").replace("if you can","please").replace("if you don't mind","please").replace("if possible","please").replace("if that's ok","please").replace("is what i meant","please")
	var trace := super.decide(clean,context,options)
	if trace.reason=="invalid" or not valid_input(text):
		_pending.clear()
		return trace if trace.reason=="invalid" else super.decide("",context,options)
	trace.input = text
	var stamp := Time.get_ticks_usec()
	var cacheable: bool = trace.options.cache and _key!=""
	if _scene!=_key or not cacheable:
		_cached.clear()
		_scene = _key
	var reused := cacheable and _cached.has(text)
	var entry: Dictionary
	var model_us := 0
	if reused:
		entry = _cached[text].duplicate(true)
	else:
		var s := clean.strip_edges().replace("dont ","don't ")
		var model_start := Time.get_ticks_usec()
		var hint := head.predict(s) if _profile else {}
		model_us = Time.get_ticks_usec()-model_start
		entry = {"hint":hint,"change":_resolve_turn(s,context,trace,hint)}
		# Budget and review admission are evaluated anew for each turn.
		if cacheable and trace.reason not in ["budget","disabled","no_target","indirect"]:
			if _cached.size()>=CAPACITY:
				_cached.erase(_cached.keys().front())
			_cached[text] = entry.duplicate(true)
	trace.cache_hit = reused and trace.cache_hit
	if not entry.hint.is_empty():
		trace.speech = entry.hint
		trace.stages.append({"stage":"speech","result":"%s · %.3f / Δ %.3f"%[entry.hint.label,entry.hint.score,entry.hint.margin],"us":model_us})
	var change: Dictionary = entry.change
	if not change.is_empty():
		var operations := []
		if change.decision=="cancel":
			operations.append(_op("cancel",trace.target))
		elif change.decision=="propose":
			for op in trace.operations:
				if op.type=="cancel":
					operations.append(op)
			if operations.is_empty() and trace.target!="" and trace.target!=change.target:
				operations.append(_op("cancel",trace.target))
			operations.append(_op("propose",change.target))
			for op in trace.operations:
				if op.type=="defer":
					operations.append(op)
		trace.merge(change,true)
		trace.operations = operations
		trace.requires_confirmation = trace.decision=="propose"
		_pending.clear()
	trace.stages.append({"stage":"context_check","result":trace.reason,"us":Time.get_ticks_usec()-stamp-model_us})
	trace.elapsed_us = Time.get_ticks_usec()-start
	if trace.decision=="review":
		if trace.elapsed_us>=trace.options.budget_us:
			_pending.clear()
			trace.decision = "clarify"
			trace.target = ""
			trace.reason = "budget"
		else:
			_pending.trace = trace.duplicate(true)
			_pending.start = start
	return trace
