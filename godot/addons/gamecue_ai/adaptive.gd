@tool
extends RefCounted
## One planner per speaker. No Nodes, model I/O, scene mutations, or cached commands.
## Input is untrusted. Context, allowed verbs and calibration belong to the host.
const CAPACITY := 16
const MAX_TARGETS := 32
const BREAKS := ["，","。","、",";","；","!","！","…",",",".","?","？","\n"]
const STOP := ["停下","停手","停一","停停","打住","先停","暂停","原地","等一下","等会","等下","等等","缓缓","住手","别动","别忙","别去","别走","别拿","别递","别给","别跑","别管","别过来","不要动","不要走","不要去","不要拿","不要了","不拿了","不去了","不用了","不用拿","不用你","不用帮","用不着","不必","先不","我自己来","我自己拿","算了","算啦","算咯","拉倒","取消","撤销","撤回","作废","收回","当我没","当没","没说过","忘了吧","改主意","啥都别","什么都别","放下","待命","hold it","stop","cancel","cancel that","hold on","hold up","hang on","halt","freeze","abort","drop it","stand down","stay put","back off","never mind","nevermind","nvm","no need","no thanks","not now","scratch that","leave it","let it go","forget it","forget that","forget about it","don't bother","don't go","don't move","don't bring","don't grab","don't need","do not","i got it","i've got it","changed my mind","i'll do it","wait"]
const CORRECT := ["换成","换个","换红","换蓝","改成","改拿","改选","改要","改口","说错","说反","看错","看岔","不对","算了拿","还是拿","还是要","反过来","actually","on second thought","instead","make it","make that","rather","i meant","i mean","switch to","change to","go with","changed my mind"]
const NARRATE := ["我刚","我会","我自己会","小时候","我去","我要去","我打算","我准备","没让","没叫","之前","刚才","刚刚","原来","昨天","昨晚","以前","上回","上次","曾经","听说","本来","我想去","听见","记得","说过","他说","她说","你说","问你","如果","要是","假如","万一","假设","好像","似乎","可能会","有一次","我喜欢","我知道","我拿过","我见过","i was","i wasn't","i didn't","i never","i did","i used","i can","i know","i could","i went","i'll go","i'm going","i'm planning","i plan","i remember","you said","he said","she said","i said","they said","heard","earlier","yesterday","last time","last night","previously","before","remember","used to","if","suppose","imagine","i love","i like","i saw"]
const QUESTION := ["怎么","为啥","为什么","是什么","是啥","什么颜色","在哪","哪儿","哪一个","是谁","谁的","谁拿","是不是","能不能看","有没有","了吗","了没","会不会","吗","多少钱","有多","which","whose","who","where","why","what","how","is it","is that","is the","are you","do you","did you","did i","have you","can i","could i","would it"]
const UNSURE := ["随便","随意","哪个","哪一把","哪把","哪边","都行","都可以","任意","随你","你挑","你选","没想好","没决定","没主意","不知道","不确定","纠结","犹豫","选不","难选","两把","都要","无所谓","either","both","any one","any of","doesn't matter","whatever","whichever","not sure","unsure","i dunno","your pick","your call","you pick","you decide","you choose","up to you","torn","can't decide","which one","no idea","any will do"]
const TAKE := ["拿","借","给","递","选","要","带","取","用","挑","来把","来一","就它","换","归我","给我","帮我","就好","就行","就成","这把","那把","我要","给咱","肯定","gimme","give","bring","i'll","i will take","i want","i'd like","take","pass","hand","pick","grab","get","fetch","toss","please","pls","choose","prefer","going with","make it","make that","for me","i'm taking","let's go with","i'll have","send","i'll take"]
const PERSON := ["你那","你这","你边","你跟","你旁","你身","你脚","你手","你面前","小梅身","小梅旁","你够","你最近","你更近","靠近你","靠你","离小梅","离你","离她","离它","离他","离同伴","to you","near you","by you","your end","your side","your feet","next to you","beside you","by mei","to her","to it","to mei","from you","from mei","nearest you","closest you","near mei","your hand","your reach"]
const SELF := ["我这","我身","我旁","我边","我跟","我脚","我手","我面前","离我","靠我","靠近我","离玩家","to me","near me","beside me","by me","my end","my side","my feet","next to me","from me","nearest me","closest me","my hand","my reach"]
const REACH := ["顺手","顺路","省力","够得着","够到","不用跑","少走","省点路","省得你","费劲","省事","伸手","省几步","够得上","走最少","fewest steps","least walking","easiest to reach","shortest walk","arm's reach","save yourself","within reach","handiest","less walking","easiest for you"]
const WORD := "abcdefghijklmnopqrstuvwxyz0123456789_"
var _prepared := {}
var _recent := {}
var _key := ""
var _last_ticket := 0
var _pending := {}


static func _has(s: String, words: Array) -> bool:
	for term in words:
		var word: String = term
		var i := s.find(word)
		while i >= 0 and not word.is_empty():
			var j := i + word.length()
			if (i == 0 or not WORD.contains(word[0]) or not WORD.contains(s[i-1])) and (j == s.length() or not WORD.contains(word[-1]) or not WORD.contains(s[j])):
				return true
			i = s.find(word,i+1)
	return false


static func _number(v: Variant) -> bool:
	return (v is float or v is int) and is_finite(v) and v >= 0 and v < 1e12


static func _id(v: Variant) -> bool:
	return v is String and v.length() > 0 and v.length() <= 64 and v.replace(".","_").replace("-","_").is_valid_ascii_identifier()


static func valid_input(value: String) -> bool:
	if value.strip_edges().is_empty() or value.length()>256 or value.to_utf16_buffer().size()>512 or "<" in value or ">" in value or "```" in value:
		return false
	for i in value.length():
		var code := value.unicode_at(i)
		if code<32 or (code>=127 and code<=159) or (code>=0x2028 and code<=0x202e) or (code>=0x2066 and code<=0x2069):
			return false
	return true


static func _words(v: Variant) -> bool:
	if not v is Array or v.is_empty() or v.size() > 32:
		return false
	for w in v:
		if not w is String or w.strip_edges().is_empty() or w.length() > 64 or w != w.to_lower():
			return false
	return true


static func valid_context(ctx: Dictionary) -> bool:
	if not _id(ctx.get("actor")) or not _number(ctx.get("revision")) or floor(ctx.revision) != ctx.revision or not ctx.get("choosing") is bool:
		return false
	for names in ["nouns","distractors"]:
		if ctx.has(names) and not _words(ctx[names]):
			return false
	var ids := {}
	for field in ["targets","actions","conditions"]:
		var rows: Variant = ctx.get(field,[])
		if not rows is Array or rows.size() > MAX_TARGETS:
			return false
		for row in rows:
			if not row is Dictionary or not _id(row.get("id")) or ids.has(row.id) or not _words(row.get("aliases")):
				return false
			ids[row.id] = true
			if field == "actions" and not _words(row.get("verbs")):
				return false
			for f in ["actor_distance","player_distance","generation","x"]:
				if f=="x" and row.has(f) and (row[f] is int or row[f] is float) and is_finite(row[f]) and absf(row[f])<1e12:
					continue
				if row.has(f) and not _number(row[f]):
					return false
	return true


func reset() -> void:
	_recent.clear()
	_prepared.clear()
	_pending.clear()
	_key = ""


## Call from an idle frame after visibility filtering. A revision or changed geometry drops every cached parse.
func prepare(ctx: Dictionary) -> bool:
	if not valid_context(ctx):
		reset()
		return false
	var key := JSON.stringify(ctx,"",true,true)
	if key != _key:
		reset()
		_key = key
		_prepared = _indices(ctx.get("targets",[]))
	return true


static func _indices(rows: Array) -> Dictionary:
	var result := {}
	for pair in [["actor_distance","actor.near","actor.far"],["player_distance","player.near","player.far"],["x","left","right"]]:
		if rows.is_empty():
			break
		var sorted := []
		for row in rows:
			if not row.has(pair[0]):
				sorted.clear()
				break
			# Array comparison orders mixed Variant types before comparing values.
			# Coerce first so a 0.5 m sample sorts ahead of an integer 2 m.
			sorted.append([float(row[pair[0]]), row.id])
		if sorted.is_empty():
			continue
		sorted.sort()
		if sorted.size() == 1 or sorted[1][0] - sorted[0][0] > 0.001:
			result[pair[1]] = sorted.front()[1]
		if sorted.size() == 1 or sorted[-1][0] - sorted[-2][0] > 0.001:
			result[pair[2]] = sorted.back()[1]
	return result


static func _spatial(s: String) -> String:
	var left := _has(s,["左","left","leftmost","lhs"])
	var right := _has(s,["右","right one","rightmost","on the right","the right","rhs","right side"]) or s=="right"
	var near := _has(s,["近","旁","身边","手边","跟前","面前","脚边","靠你","靠我","你这边","你那边","我这边","我那边","closest","closer","close","nearest","nearer","near","beside","by you","by me","by mei","next to","your side","my side","your feet","my feet"])
	var far := _has(s,["远","far","farther","further","furthest","farthest"])
	if left or right:
		return "ambiguous" if left and right else ("left" if left else "right")
	if not near and not far:
		return ""
	var actor := _has(s,PERSON)
	var player := _has(s,SELF)
	if actor and player and _has(s,["give it to me","pass it to me","hand it to me","bring it to me"]):
		player = false
	if actor == player or (near and far):
		return "ambiguous"
	return ("actor" if actor else "player") + (".far" if far else ".near")


static func _result(kind: String, target := "", why := "", relation := "") -> Dictionary:
	return {"decision":kind,"target":target,"reason":why,"relation":relation}


static func _clause(s: String, ctx: Dictionary, indices: Dictionary, correction: bool, query: bool) -> Dictionary:
	var direct := _has(s,["帮我","麻烦","能帮","请","能不能","可不可以","能给","可以帮","你能","可以给","能否","能把","could you","can you","would you","will you","would ya","could ya","please","mind getting","mind grabbing","can i have","can i get","could i get","could i have"])
	var statement := _has(s,NARRATE) or _has(s,["我自己","没说要","没要你","没让","不需要你去过","you told","wasn't asking","i didn't ask","i'd never","he asked","she asked","she told","you asked"])
	var wait_at := _has(s,["wait by","wait at","wait for me there","停在","门口停"])
	var stop := _has(s,STOP) or s in ["不","停","算","算了","不要","别","不去","不走","不拿","等","别了","停吧","别了吧","no","nope","nah","stay","enough","all good","nvm"]
	var no := _has(s,["不要","不用","不必","不想","不准","别","不能","不许","不拿","不点","不是","不去","不选","免了","你留","留给你","留着","keep","don't","never","no","not","won't","can't","wouldn't","didn't","instead of"])
	var named := []
	for row in ctx.get("targets",[]):
		if _has(s,row.aliases):
			named.append(row.id)
	var act := []
	var object := false
	for action in ctx.get("actions",[]):
		if _has(s,action.aliases):
			object = true
			if _has(s,action.verbs):
				act.append(action.id)
	var relation := _spatial(s)
	var indirect := _has(s,REACH)
	var relevant := object or not named.is_empty() or relation!="" or indirect or _has(s,ctx.get("nouns",[]))
	if _has(s,["he said","she said","you said","they said","他说","她说","你说","听说","听到","听见","昨天","yesterday","last night","i heard","i asked","i said","我说过","刚才说"]) and not direct:
		return _result("ignore","","narrative")
	if _has(s,["没说过","当我没","当没","我自己拿","我自己来","作废","撤销","撤回","算了","算啦","打住","停手","停下","stop","cancel","hold on","forget it","scratch that"]) and not _has(s,["说过要","you said","he said","i said","she said","i didn't","wasn't","did you","don't stop","不停"]):
		return _result("cancel","","stop")
	if not statement and not wait_at and (stop or (no and _has(s,["别","不要","不用","不必","不准","不拿","不去","don't","do not","no need"]))):
		return _result("cancel","","stop")
	if _has(s,["别讲","不想听","don't tell","no joke"]):
		return _result("ignore","","negated")
	if statement and _has(s,["那把","那个","that one"]) and not relevant and not query:
		return _result("clarify","","no_reference")
	if statement and not (s.begins_with("我自己拿") or s.begins_with("我自己来")):
		return _result("ignore","","narrative") if relevant else _result("aside","","unrelated")
	if stop and not wait_at:
		return _result("cancel","","stop")
	if no and not (indirect and "不用跑" in s) and not _has(s,["long time no see"]):
		return _result("ignore","","negated")
	if _has(s,ctx.get("distractors",[])) and (relation!="" or not named.is_empty()) and not _has(s,ctx.get("nouns",[])):
		return _result("aside","","different_object")
	if _has(s,UNSURE) and not (relation!="" and _has(s,["whichever","哪个","哪一把"]) and not query):
		return _result("clarify","","uncertain")
	if (query or _has(s,QUESTION)) and (not direct or _has(s,["为什么","谁","怎么","did you","which","what","where","why","how"])) and relevant:
		return _result("ignore","","question")
	if act.size()>1 or named.size()>1 or (not act.is_empty() and not named.is_empty()):
		return _result("clarify","","multiple")
	if not act.is_empty():
		return _result("propose",act[0],"action")
	if not ctx.choosing:
		return _result("aside","","unrelated")
	if indirect and named.is_empty() and not object:
		return _result("review",indices.get("actor.near",""),"indirect","actor.near")
	if relation!="":
		var nearest: String = indices.get(relation,"")
		if nearest=="" or (not named.is_empty() and nearest not in named):
			return _result("clarify","","ambiguous_space")
		return _result("propose",nearest,"spatial",relation)
	if not named.is_empty():
		if _has(s,["好看","漂亮","真丑","漏雨","漏水","旧了","太","颜色","扎眼","looks","nice","pretty","ugly","leaking","broken","beautiful","colour","color"]) and not _has(s,["给我","我要","拿给","i'll take","i want"]):
			return _result("ignore","","description")
		if correction or s.length() <= (20 if s.to_utf8_buffer().size() == s.length() else 9) or _has(s,TAKE) or _has(s,ctx.get("nouns",[])):
			return _result("propose",named[0],"named")
		return _result("ignore","","description")
	if _has(s,["这把","那把","那一把","这一把","它就","这个","那个","就它","一把","那边的","换一把","都可","随你","that one","this one","the other","either one","one of them"]) or s in ["one","any","that","those","it","them","它"]:
		return _result("clarify","","no_reference")
	return _result("ignore","","mention") if object else _result("aside","","unrelated")


static func _op(kind: String, target: String, condition := "") -> Dictionary:
	return {"type":kind,"target":target,"condition":condition}


static func _parse(text: String, ctx: Dictionary, indices: Dictionary) -> Dictionary:
	var s := text.to_lower().strip_edges().replace("’","'").replace("dont ","don't ").replace("plz","please").replace("umbrela ","umbrella ")
	var steps := []
	var best := _result("aside","","unrelated")
	var replace_next := false
	var hard_stop := false
	var prefix := s.left(12)
	var imperative := s=="stop" or prefix.begins_with("stop ") or prefix.begins_with("stop,") or prefix.begins_with("stop!") or prefix.begins_with("停下") or prefix.begins_with("别动")

	if _has(s,["“","”","‘","「","」","\"","要是","假如","如果","假设","imagine","suppose","if"]):
		best = _result("cancel","","stop") if imperative else _result("ignore","","quoted_or_conditional")
		if imperative:
			steps.append(_op("cancel",""))
	else:
		# Split explicit revisions without losing which clause was negated.
		for word in ["换成","改成","改拿","改选","改要","不对","换蓝","换红","改口","其实我要","还是拿","还是要","actually ","i mean ","make that ","on second thought ","instead take ","then "]:
			s = s.replace(word,","+word)
		for mark in BREAKS:
			s = s.replace(mark,mark+",")
		var clauses := s.split(",",false)
		if clauses.size() > 24:
			best = _result("clarify","","too_many_clauses")
		else:
			for raw in clauses:
				var query: bool = raw.ends_with("?") or raw.ends_with("？")
				var part: String = raw.strip_edges().rstrip("，。；;、!?！…？.")
				if part.is_empty():
					continue
				var change := _has(part,CORRECT)
				var row := _clause(part,ctx,indices,replace_next or change,query)
				var kind: String = row.decision
				var condition := ""
				for rule in ctx.get("conditions",[]):
					if _has(part,rule.aliases):
						condition = rule.id
						break
				if condition!="" or _has(part,["等到","之后再","later","when","一会儿再","等下再","等会再","回头再"]) or (part.begins_with("after ") and not part.begins_with("after all")):
					steps.append(_op("defer",row.target,condition))
					if best.decision not in ["propose","cancel"]:
						best = _result("defer",row.target,"condition")
					continue
				if kind=="cancel":
					steps.append(_op("cancel",best.target))
					best = row
					hard_stop = hard_stop or _has(part,["停下","别动","停手","打住","取消","stop","cancel","halt","freeze","stay put"])
					replace_next = true
				elif kind=="propose" or kind=="review":
					if hard_stop and not change:
						continue
					if kind=="review" and best.decision=="propose" and not change:
						continue
					var is_switch: bool = best.decision=="propose" and best.target!=row.target
					if is_switch and not (change or replace_next or _has(part,["就","还是","改","先","给我","我要"])):
						best = _result("clarify","","multiple")
						break
					if best.decision=="cancel" and not (change or replace_next and (_has(part,TAKE) or row.reason=="action" or part.ends_with("的") or row.reason=="spatial")):
						continue
					hard_stop = false
					if is_switch:
						steps.append(_op("cancel",best.target))
					best = row
					replace_next = false
				elif kind=="clarify" and best.decision not in ["cancel","propose","review"]:
					best = row
				elif kind=="ignore" and best.decision=="aside":
					best = row
				elif kind=="aside" and row.reason=="different_object" and best.decision=="aside":
					best = row
				if change and kind not in ["propose","review"]:
					replace_next = true
	if best.decision=="propose":
		var idx := steps.size()
		while idx>0 and steps[idx-1].type=="defer" and steps[idx-1].condition!="":
			idx -= 1
		steps.insert(idx,_op("propose",best.target))
	best.operations = steps
	return best


func decide(text: String, context: Dictionary, options: Dictionary = {}) -> Dictionary:
	var t := Time.get_ticks_usec()
	_last_ticket += 1
	_pending.clear()
	var budget: Variant = options.get("budget_us",16000)
	var valid: bool = _number(budget) and budget <= 500000 and floor(budget)==budget
	for key in ["cache","experts"]:
		valid = valid and options.get(key,true) is bool
	var opts := {"budget_us":int(budget) if valid else 0, "cache":valid and options.get("cache",true), "experts":valid and options.get("experts",true)}
	var trace := {"version":1,"input":text.left(256),"context":{},"options":opts,"stages":[],"votes":[],"cache_hit":false,"ticket":_last_ticket}
	var result := _result("ignore","","invalid")
	result.operations = []
	if valid and valid_input(text) and valid_context(context):
		trace.context = context.duplicate(true)
		var preheated := false
		if opts.cache:
			var key := JSON.stringify(context,"",true,true)
			preheated = key==_key
			if not preheated:
				reset()
				_key = key
				_prepared = _indices(context.get("targets",[]))
		else:
			reset()
		var indices := _prepared if opts.cache else _indices(context.get("targets",[]))
		var now := Time.get_ticks_usec()
		trace.stages.append({"stage":"context","result":"warm" if preheated else "fresh","us":now-t})
		if opts.cache and _recent.has(text):
			result = _recent[text].duplicate(true)
			trace.cache_hit = true
		else:
			result = _parse(text,context,indices)
			if opts.cache:
				if _recent.size()>=CAPACITY:
					_recent.erase(_recent.keys().front())
				_recent[text] = result.duplicate(true)
		trace.stages.append({"stage":"cache" if trace.cache_hit else "parse","result":result.reason,"us":Time.get_ticks_usec()-now})
		if result.decision=="review":
			if not opts.experts or result.target=="" or Time.get_ticks_usec()-t >= opts.budget_us:
				result.decision = "clarify"
				result.reason = "no_target" if result.target=="" else ("disabled" if not opts.experts else "budget")
				result.target = ""
			else:
				trace.stages.append({"stage":"route","result":"reach","us":0})
	trace.merge(result,true)
	trace.requires_confirmation = result.decision=="propose"
	trace.elapsed_us = Time.get_ticks_usec()-t
	if result.decision=="review":
		_pending = {"trace":trace.duplicate(true),"key":JSON.stringify(context,"",true,true),"start":t}
	return trace


## Bind asynchronous evidence to a specific turn. A model may only endorse the pre-selected
## candidate or abstain. Any negative, missing, duplicate or untrusted vote vetoes the proposal.
func finish(ticket: int, live: Dictionary, votes: Array, calibration: Dictionary) -> Dictionary:
	if _pending.is_empty() or ticket!=_pending.trace.ticket:
		return {}
	var trace: Dictionary = _pending.trace
	var start: int = _pending.start
	var same: bool = valid_context(live) and JSON.stringify(live,"",true,true)==_pending.key
	_pending = {}
	var reason := "consensus"
	var seen := {}
	if not same:
		reason = "stale"
	elif votes.is_empty() or votes.size()>5 or votes.size()!=calibration.size():
		reason = "incomplete"
	else:
		for vote in votes:
			if not vote is Dictionary or not _id(vote.get("expert")) or not _number(vote.get("score")) or vote.score>1.0 or not vote.get("target") is String or vote.target.length()>64 or not _number(vote.get("us",0)):
				reason = "invalid_vote"
				break
			var name: String = vote.expert
			var threshold: Variant = calibration.get(name)
			if seen.has(name) or not _number(threshold) or threshold<=0 or threshold>1:
				reason = "untrusted"
				break
			seen[name] = true
			trace.votes.append({"expert":name,"target":vote.target,"score":vote.score})
			trace.stages.append({"stage":name,"result":vote.target,"us":int(vote.get("us",0))})
			if vote.target!=trace.target or vote.score<threshold:
				reason = "disagreement"
	trace.elapsed_us = Time.get_ticks_usec()-start
	if trace.elapsed_us >= trace.options.budget_us:
		reason = "timeout"
	trace.reason = reason
	trace.requires_confirmation = reason=="consensus"
	trace.decision = "propose" if trace.requires_confirmation else "clarify"
	if trace.requires_confirmation:
		trace.operations.append(_op("propose",trace.target))
	else:
		trace.target = ""
	trace.stages.append({"stage":"gate","result":reason,"us":0})
	return trace
