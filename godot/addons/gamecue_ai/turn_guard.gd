@tool
extends "res://addons/gamecue_ai/refined.gd"
## Scope a correction to the last unambiguous request. Effort is different
## from distance: a model can endorse actor.near but cannot name an object.
var _report := RegEx.create_from_string(
	"\\b(?:gave|lent|owned|carried|brought|bought|wore|received|handed|preferred|picked(?! up)|chose|borrowed|took|wanted|had|liked|was|were|told|wrote|said|shouted|joked|quoted|mentioned|dreamt|dreamed|meant to|talking about|a while back|back in|as a kid|in school)\\b|小学|中学|读书时|那时候|那阵|那次|小时候|有一年|有一次|当初|曾经|从前|回忆|记得|送过|借过|用过|拿过|买过|穿过|给过|喊过|叫过|念叨|说过|学着说|嘴上说|上面写|提到|复述|引用")
var _withdraw := RegEx.create_from_string(
	"\\b(?:undo|retract|rescind|withdraw|abort|cancel|disregard|drop|quit|scrap|ditch|scrub|skip|forget|shelve|pause|abandon|belay|strike|scratch|call) (?:that|this|it|both|those|my|the|everything|all|what|borrowing)\\b|\\b(?:take back my|leave .{0,28}(?:alone|there|in place|where|be)|stay right there|don't trouble|don't bother|don't need|not taking|not borrowing|no need|neither|i'll manage|i can manage|got mine|got my own|i have one|i've got one|let it be|we're done|without one|i'll go without)\\b|作罢|算了吧|撤回|作废|退了|退掉|都放回|别再|别选|一个也不|一把也不|什么都不|不用麻烦|甭管|不用了|不用管|别折腾|不用借|不用递|不用取|不用拿|不用带|不必了|当我没|就当没|当没说|我有伞|我带伞|自个儿来|自己来|自己拿|不劳烦|不麻烦|不借了|不拿了|不要了|不选了|先搁|先放下|先算了|别忙活")
var _renew := RegEx.create_from_string(
	"\\b(?:swap|switch|instead|correction|actually|on second thought|no wait|put me down for|change (?:that|it)|i'll (?:take|pick|have|grab)|i'm taking|i'd like|make (?:it|that)|go with|let's (?:do|take)|i meant|i mean|i want)\\b|改成|改选|换成|改拿|重选|重来|看岔|说反|说错|要的是|我就拿|我拿|我选|我要|我用|还是拿|就拿|改要|要不就")
var _effort := RegEx.create_from_string(
	"\\b(?:quickest|easiest|easier|simplest|simpler|handiest|least (?:hassle|work|effort|trouble|walking|steps|distance)|less (?:work|effort|walking|trouble)|fewest (?:steps|paces)|fewer steps|shortest (?:walk|trip|distance)|most convenient|right at hand|at hand|within (?:easy |arm's )?reach|reach (?:easily|without)|without (?:moving|walking|getting up|going far)|save (?:you|yourself)|barely (?:have to|need to))\\b|顺手|顺路|省力|省路|省事|省劲|省心|省得|方便拿|好拿|好够|最好取|够得着|够得到|伸手|抬手|少走|省.{0,3}步|走.{0,3}最少|不用.{0,3}(?:跑|走|挪|动|起身)|不费|不必.{0,2}(?:走|跑|动)|最方便|最轻松")
var _actor_cost := RegEx.create_from_string(
	"\\b(?:you|your|you'd|you'll|yourself|for you|for mei)\\b|你|小梅|同伴|她|他|它")
var _player_cost := RegEx.create_from_string(
	"\\b(?:for me|for myself|my (?:arm|side|hand|reach|feet|position)|i (?:can|could|have to|need to)|i'd have to|from me|near me|closer to me|closest to me|me to (?:grab|reach|take|get|walk))\\b|我(?:最|好|伸|够|手|少|省|得走|能|比较|自己|不用|方便|顺手)|让我|离我|靠我|我这边")
var _reject := RegEx.create_from_string(
	"\\b(?:don't|do not|didn't|did not|never|not|neither|neither of|no|can't|cannot|won't|wouldn't|rather than|instead of|except|leave|avoid|keep|ignore|skip|discard|reject|forget|without)\\b|不要|别|不是|不想|不选|不借|不拿|不需要|不喜欢|不用|不许|不能|留给|排除|除外|放回|给别人|留着|不必|没让|没叫")
var _costly := RegEx.create_from_string(
	"\\b(?:farther|further|farthest|furthest|longest walk|longer walk|more distant|more of a walk|most (?:effort|steps|walking)|more (?:steps|walking|work)|harder|hardest|least convenient|out of reach)\\b|离.{1,4}远|更远|最远|多走|最费|最难|最不方便|够不着|够不到|不顺手")
var _fresh := RegEx.create_from_string(
	"\\b(?:please|plz|pls|can you|could you|would you|will you|grab|fetch|hand|pass|pick|bring|give|lend|snag|take|get|for me|my pick|i'll|let me|going with|i choose|i prefer|i want|i'd like|i'm taking)\\b|我拿|给我|给咱|我用|我选|我要|替我|我借|就要|就拿|来把|换成|递|借我|拿|选|劳烦|麻烦|帮我|请")
var _negated_change := RegEx.create_from_string("(?:不要|不用|别|不是|不想|不能|不必|不许|没让|没叫|没说|不准)(?:再|给我|让你|你|我)?(?:改成|改选|换成|改拿|换|改|重选)|\\b(?:don't|do not|never|can't|didn't|not) (?:swap|switch|change|take|ask for)\\b")
var _tail := RegEx.create_from_string("[，。？！,;；!?…、.]+|—+|\\b(?:but|and|then|except|nah|no wait)\\b|(?=改成|改拿|改选|换成|重选|我拿|我就拿|还是拿)")


func _last_request(s: String, ctx: Dictionary) -> Dictionary:
	var parts := _tail.sub(s, "|", true).split("|", false)
	if parts.size() < 2:
		return {}
	var last := parts[-1].strip_edges()
	if _report.search(last) or _reject.search(last) or _has(last, ["why","when","how","what","who","where","or","both","later","after","might","计划","为什么","怎么","谁","还是选","一起","都给","或者","可能","以后","之后"]):
		return {}
	var renewed := _renew.search(last) != null
	if not renewed and not _fresh.search(last):
		return {}
	var prefix := s.left(s.rfind(last))
	var revised := _has(prefix, CORRECT) or _has(prefix, ["strike that","scrap that","scratch that","nah","by accident","wrong","重选","改","看岔","算了","说反","算算","不对","说错","口误"])
	var previous := _report.search(prefix) != null or _has(prefix, PAST)
	var reserved := _reject.search(prefix) != null or _has(prefix, ["for my","for someone","someone else","goes to","差点意思","给下一位","给别人"])
	if not (revised or previous or reserved or renewed):
		return {}
	if _negated_change.search(s) and not _has(prefix, ["，",",","。",".",";","；"]):
		return {}
	if _has(prefix, ["said","told","yelled","shouted","wrote","mentioned","quoted","他说","她说","你说过","喊过","引用","复述","写着","说过"]) and not _has(last, ["now i","but now","现在我要","现在我选"]):
		return {}
	if previous and not (renewed or revised or _has(last, ["please","can you","麻烦","现在","请"])):
		return {}
	var choices := []
	for action in ctx.get("actions", []):
		if _has(last, action.aliases) and _has(last, action.verbs):
			choices.append(action.id)
	if ctx.choosing:
		for item in ctx.get("targets", []):
			if _has(last, item.aliases):
				choices.append(item.id)
	if choices.size() != 1 or _has(last, ctx.get("distractors", [])) or _relative(last) != "":
		return {}
	if _has(prefix, ["and","和","以及","both","一起"]) and not (revised or reserved):
		return {}
	return _result("propose", choices[0], "revised_request")


func _cost(s: String, ctx: Dictionary, named: Array) -> Dictionary:
	var costly := _costly.search(s) != null
	var effort := _effort.search(s) != null or _has(s, REACH)
	if not effort and (not costly or _has(s, ["further","farther","farthest","furthest","更远","最远","离你远","离我远"])):
		return {}
	if effort and _relative(s) in ["actor.near", "player.near"] and not costly and not _reject.search(s) and not _has(s, ["shortest walk","short walk","your spot","伸手可及"]):
		# A literal, unambiguous distance wins over a redundant aside.
		return {}
	if _has(s, ["能不能够","能不能拿到","哪把","哪一把","哪一个","哪种","吗","么","which","can i reach","could i reach","can you reach","is the"]) and not _has(s, ["帮我","给我","递我","替我","我就拿","拿给","借我","请","could you get","can you bring","please","give me","hand me","pass me","grab me"]):
		return _result("ignore", "", "question")
	var clean := s.replace("without walking","").replace("without moving","").replace("without getting up","").replace("without going far","").replace("不用走","").replace("不必走","").replace("不用跑","").replace("不用动","").replace("不用挪","")
	if _reject.search(clean) or _has(s, ["谁","为何","为什么","怎么","能否看","猜","which is","which one is","which one can","what","why","how","do you know","did you","is it","where","i wonder","or","both","两把都","或者","还是说"]):
		return _result("clarify", "", "uncertain_effort")
	if _has(s, ctx.get("distractors", [])) or _has(s, ["left","rightmost","right side","the right","左","右"]):
		return _result("clarify", "", "other_reference")
	var player := _player_cost.search(s) != null
	var actor := _actor_cost.search(s.replace("can you ","").replace("could you ","").replace("would you ","").replace("will you ","").replace("你能","").replace("麻烦你","")) != null
	if player and actor:
		return _result("clarify", "", "uncertain_origin")
	var relation := ("player" if player else "actor") + (".far" if costly else ".near")
	if costly and not actor and not player:
		return _result("clarify", "", "uncertain_origin")
	var index := _prepared if not _prepared.is_empty() else _indices(ctx.get("targets", []))
	var id: String = index.get(relation, "")
	if id.is_empty() or (not named.is_empty() and (named.size() != 1 or id != named[0])):
		return _result("clarify", "", "ambiguous_space")
	# Only actor.near is represented by the two native review labels.
	if relation == "actor.near":
		return _result("review", id, "indirect", relation)
	return _result("propose", id, "effort_origin", relation)


func _resolve_turn(s: String, ctx: Dictionary, base: Dictionary, hint: Dictionary) -> Dictionary:
	if base.reason in ["quoted_or_conditional", "too_many_clauses"] or not ctx.choosing:
		return super._resolve_turn(s, ctx, base, hint)
	var stem := s.strip_edges().rstrip("，。！…,.!?？ ")
	if _has(stem, ["“","”","「","」","\"","‘","别停","不要停","don't stop","do not stop"]):
		return super._resolve_turn(s, ctx, base, hint)
	if _has(stem, ["停下","别动","停手","停止","打住","停住","住手","stop","cancel","halt","freeze"]) and not _has(stem, ["雨停","stop raining","rain stop","stop at","stop by","stop near","stop in front","stop outside"]):
		return super._resolve_turn(s, ctx, base, hint)
	var report := _report.search(stem) != null
	var withdrawing := _withdraw.search(stem) != null
	if report and withdrawing and not _has(stem, ["said","told","shouted","wrote","quoted","他说","她说","说过","喊过","写着"]):
		var parts := _split.sub(stem, "|", true).rsplit("|", false, 1)
		if parts.size() > 1 and _withdraw.search(parts[-1]) and not _report.search(parts[-1]):
			return _result("cancel", "", "withdrawn")
	var named := []
	for item in ctx.get("targets", []):
		if _has(stem, item.aliases):
			named.append(item.id)
	var new_task := false
	for action in ctx.get("actions", []):
		if _has(stem, action.aliases) and _has(stem, action.verbs):
			new_task = true
	if withdrawing and named.size() < 2 and not new_task and (not report or _has(stem, ["undo","retract","withdraw","take back","i'll manage","don't trouble","当我没","作废"])):
		if not _has(stem, ["instead","改成","改拿","重新","换成","strike that","scratch that","rather","but","forget which","forget what","forgot"]):
			return _result("cancel", "", "withdrawn")
	if base.decision != "defer" and not _has(stem, ["如果","要是","假设","if","suppose","imagine","whether","后来","之后再","later"]):
		var changed := _last_request(stem, ctx)
		if not changed.is_empty():
			return changed
	if _negated_change.search(stem) and not report:
		return _result("ignore", "", "negated")
	if report and not _has(stem, ["what were the","what were my","what were those","which were","what were our"]):
		return _result("ignore", "", "reported")
	if base.decision == "defer":
		return super._resolve_turn(s, ctx, base, hint)
	if _has(stem, ["哪两","哪几","选项","再说遍","再说一遍","which ones","what were the","what are the choices","what were my","repeat the options"]) and not _has(stem, ["不选","取消","never mind"]):
		return _result("clarify", "", "repeat_options")
	if new_task:
		return super._resolve_turn(s, ctx, base, hint)
	if _has(stem, PAST) and not withdrawing:
		return super._resolve_turn(s, ctx, base, hint)
	if _has(stem, ["等下","等一下","wait","hold on"]) and named.is_empty() and _has(stem, ["早餐","早饭","预报","天气","joke","breakfast","weather","forecast"]):
		return _result("aside", "", "other_subject")
	if _has(stem, ["打住","算了","撤销","别递","不用了","不要了","不想要","取消","nevermind","never needed","call it off","don't bother","leave it","forget it","never asked","stay put","no thanks","changed my mind","do nothing","别动","别给","别去","别走","不要动","别过来","别帮","先不","别管","先放着","别忙","先停","待着","算啦","别送","不需要","用不着","停止","不必了","不用帮","不用你拿","不要帮","别拿","stand down","stay there","do not move","don't move","don't get","don't give","don't grab","don't fetch","don't bring","don't take","don't need","never mind","leave them","neither","skip both"]) and named.size() < 2:
		return _result("cancel", "", "withdrawn")
	var effort := _cost(stem, ctx, named)
	if not effort.is_empty():
		return effort
	# Match spatial roles without mistaking the recipient for the origin.
	var spatial := stem.replace("小梅跟前","你跟前").replace("跟你","离你").replace("跟我","离我").replace("mei's side","your side").replace("standing closest to","closest to you").replace("barely a step","a step away").replace("a step away","near")
	if spatial != stem and _relative(spatial) not in ["", "ambiguous"] and not _reject.search(spatial):
		return super._resolve_turn(spatial, ctx, base, hint)
	if named.size() == 1 and not _reject.search(stem) and _has(stem, ["snag","i'd be happy with","i'll grab","i'll take","i'm taking","就要","就拿"]) and not _has(stem, ["who","which","did","when","where","why","how","没","谁","为什么"]):
		return _result("propose", named[0], "named_request")
	return super._resolve_turn(s, ctx, base, hint)


func decide(text: String, context: Dictionary, options: Dictionary = {}) -> Dictionary:
	var start := Time.get_ticks_usec()
	var trace := super.decide(text, context, options)
	if trace.decision != "review":
		return trace
	# Model admission is per request, even when the parser reused a result.
	if not trace.options.experts or Time.get_ticks_usec() - start >= trace.options.budget_us:
		_pending.clear()
		trace.decision = "clarify"
		trace.target = ""
		trace.reason = "budget" if trace.options.experts else "disabled"
	else:
		if not trace.stages.any(func(stage): return stage.stage == "route"):
			trace.stages.append({"stage":"route", "result":"reach", "us":0})
		_pending = {"trace":trace.duplicate(true), "key":JSON.stringify(context,"",true,true), "start":start}
	trace.elapsed_us = Time.get_ticks_usec() - start
	return trace
