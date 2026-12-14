@tool
extends "res://addons/gamecue_ai/turn_guard.gd"
## Clause-scoped bilingual policy. Aliases, capabilities, distances and costs
## come from the host. A matching request still produces only a preview.
var _boundary := RegEx.create_from_string("[，,。.!！?？;；…—]+|\\b(?:but(?!\\s+not)|then|except that|instead take|and (?=please|give|pass|hand|bring|fetch|get|pick|go|walk|light))\\b|不过|但是|可是|然后|(?=我还是|我现在|改拿|改选|改成|我要的是|我就要|换成|算了改|我选|我想要)")
var _said := RegEx.create_from_string("\\b(?:says|said|shouted|heard|overheard|asked|asking|told|tells|read|reads|wrote|written|quote[sd]?|quoting|recording|recorded|story|lyrics|sign says|used to say|reminds me)\\b|说起|转述|复述|说过|念叨|写着|录音|有人说|[他她你]说|听到|听见|听说|喊着|老说|常说|平时.{0,8}说|争论|在争|听了|讲过|跟.{0,4}说起")
var _past_time := RegEx.create_from_string("\\b(?:yesterday|previously|ago|last (?:time|night|year|week)|remember|back when|as a kid|used to|always used|in those days|back in|had one|once had|in college)\\b|刚才|那时候|过去|前几天|那时|以前|小时|从前|小学|当年|昨天|去年|那年|当时|原来|上回|上次|头一天|有一年|有一次|有一回|上学|儿时|小时候|曾经|还记得|想起来|拿过|买过|用过|送过(?!来)|借过|小时候")
var _reject_all := RegEx.create_from_string("\\b(?:never ?mind|no thanks|no thank you|no need|no longer|neither|nothing for me|i'?m (?:all set|fine without|good without)|won't need|keep (?:them|both)|leave (?:them|both|everything)|(?:both|they) can stay|(?:i |we )?(?:do not|don't|don't actually|don't really|won't) (?:need|want|bring|fetch|get|pick|grab|go|take|move|bother|do)|(?:i'll|i can) (?:manage|pass|do it myself)|call(?:ing)? (?:it |this |that )?off|take (?:it|that) back|drop it|skip (?:this|both|it)|forget (?:that|it)|scratch (?:it|that)|cancel|abort|stand down|stay put|stop now|i (?:found|have|brought) mine)\\b|不用了|不用啦|不需要|不必了|不要了|不拿了|不走了|不借了|不选了|别来了|别动|别走|别忙|别送|别给|别拿|别取|别帮|别递|先不用|不用拿|不用送|不用带|不要拿|不要递|不要送|不要动|作废|作罢|当我没|算了|撤[回销掉了]|取消|打住|停下|停手|收回|我自己来|我自己拿|两个都不|都不要|都不用|都别|一把也不|什么都不")
var _withdraw_now := RegEx.create_from_string("^(?:hey |mei |please |小梅[，, ]*|先|现在|都|全都|请|麻烦你)*(?:stop\\b(?! (?:at|by|near|in|raining|outside))|halt\\b|freeze\\b|cancel\\b|停[！。吧下手住一]|停止|别动|打住|住手|站住)")
var _ask_now := RegEx.create_from_string("\\b(?:now|please|pls|actually|another|instead|after all|rather|this time|i (?:choose|want|need|prefer|mean|meant)|i'm (?:taking|going with|here for)|i'll (?:take|pick|go with|have|borrow|use)|give me|gimme|hand me|pass me|get me|(?:could|can|would|will) (?:i|you|we)|i'd like|make (?:that|it)|let's go with|go for|swap|trade|switch|changed my mind)\\b|我要|我就|选|我拿|就拿|还是|换|改|我用|我想|算了改|想要|我借|给我|麻烦|帮我|替我|请你|现在|这次|这回|递给|借我|就它")
var _repair := RegEx.create_from_string("\\b(?:typo|by mistake|meant|actually|wait|instead|rather|wrong|oops|correction|scratch that|swap|trade|switch|hold on|second thought|over|never mind|nope)\\b|说错|口误|看错|看岔|算了|改|换|不对|不行|等等|错了|还是|不要|别拿|不选|不想|别给|留给|留在|留着")
var _conditional := RegEx.create_from_string("\\b(?:if|unless|provided|suppose|imagine|hypothetically|would have|might)\\b|如果|假如|假设|万一|要是|等到|之后再|一会儿再")
var _talking := RegEx.create_from_string("\\b(?:whose|who|why|how much|how many|how long|when did|did you|could you tell|explain|wonder|did i|do you remember|are these|is that|is there|which is|which one is)\\b|有几|哪两种|干什么|几时|问一下|打听|谁|为什么|怎么回事|多长|多少钱|什么颜色|有多|是不是|有没有|记不记得")
var _close := RegEx.create_from_string("\\b(?:closer|closest|near(?:est|er)?|next to|beside|right by|by (?:my|your|you|me)|touching|a step (?:from|away)|least space|shortest distance|at (?:my|your)|(?:my|your) (?:end|side|feet|boots|elbow|hand))\\b|最近|近些|近点|更近|靠近|挨着|靠着|贴着|脚边|旁边|手边|身边|面前|跟前|那头|这头|离.{1,5}近")
var _distant := RegEx.create_from_string("\\b(?:far|farthest|furthest|farther|further|distant|longer walk|most steps|more (?:walking|steps)|hardest to reach|harder to get|other end|other side)\\b|离.{1,6}远|最远|更远|远处|远点|隔.{0,4}一截|多走|走.{0,4}最远|最费劲|最难拿")
var _by_actor := RegEx.create_from_string("\\b(?:by you|(?:to|for|from|beside|near|next to) (?:you|mei)|you(?:'re| are) standing|your (?:side|end|feet|spot|boots|hand|position|place|elbow)|where you|you (?:stand|have to|need to|can|could)|you'd|yourself|your legs|saves? you)\\b|(?:离|靠|跟|挨|贴|让|从|给)(?:着|近)?(?:你|小梅|同伴|他|她|它)|(?:你|小梅|同伴)(?:跟|旁|这|那|身|眼|手|脚|面|得|最|顺|少|伸|站|自己|走)")
var _by_player := RegEx.create_from_string("\\b(?:by me|nearest me|closest me|between me|(?:from|near|beside|next to) me|(?:close|closest|nearest|closer) to me|where i|my (?:side|end|feet|boots|shoe|spot|hand|position|character|place|elbow)|i (?:stand|can reach|have to|need to))\\b|(?:离|靠|跟|挨|贴|让|从)(?:着|近)?我|我(?:最|手|身|面|脚|那|这边|边上|旁|够|站|跟前|眼前|自己|得走)")
var _work := RegEx.create_from_string("\\b(?:easy|easier|easiest|within reach|handy|handier|handiest|legwork|fewest|least|less|convenient|effort|shortest|easily|reach without|without (?:getting|leaving|moving|walking)|lean over|saves? (?:you|yourself|your)|barely move|quickest|closest at hand)\\b|顺手|伸手|省.{0,3}(?:劲|力|路|事|步|脚)|顺路|省得|少走|最少|最顺|方便|轻松|好拿|好取|够得|够到|抬手|不费|不用.{0,3}(?:跑|走|挪|动)")
var _deny_choice := RegEx.create_from_string("\\b(?:not|never|neither|no|instead of|rather than|anything but|skip|leave|keep|without|avoid|don't|do not|can't|cannot|not taking|belongs to|yours)\\b|不要|不许|不是|不想|不选|不用|不拿|不要|没让|没叫|别|不需要|不喜欢|留着|留下|留给|放回|人家|送给")
var _non_action := RegEx.create_from_string("\\b(?:not a request|just (?:kidding|talking|wondering|asking)|isn't a request|wasn't asking|didn't ask|didn't say|don't mean|not asking|what if|just an example)\\b|举个例|开玩笑|只是问|只是说|只是聊|不是叫|不是让|没让|没叫|没说要|随口|打个比方|假装|开个玩笑")


func _items(part: String, ctx: Dictionary) -> Array:
	var ids := []
	for item in ctx.get("targets", []):
		if _has(part, item.aliases):
			ids.append(item.id)
	return ids


func _spatial_choice(part: String, ctx: Dictionary, ids: Array) -> Dictionary:
	var effort := _work.search(part) != null
	var near := _close.search(part) != null
	var cost_text := part.replace("saves you the most", "saves you").replace("save you the most", "save you")
	var far := _distant.search(cost_text) != null
	if not near and not far and not effort:
		return {}
	if _has(part, ["left","rightmost","the right","right side","左","右","上次","yesterday"]):
		return {}
	if _has(part, ["or","both","either","两把都","还是说","或者","难道","你觉得","都给","我猜","seems","i wonder"]):
		return _result("clarify", "", "multiple_frames")
	var clean := part.replace("without leaving", "staying at").replace("without moving", "still").replace("without walking", "stationary").replace("不用走", "").replace("不用挪", "").replace("不用动", "").replace("不用跑", "").replace("别费劲", "").replace("别来回", "").replace("not as close","far")
	if _deny_choice.search(clean):
		return {}
	var actor := _by_actor.search(part) != null
	var player := _by_player.search(part) != null
	if actor and player or near and far:
		return _result("clarify", "", "multiple_frames")
	if not actor and not player and not effort:
		return {}
	if _has(part, ctx.get("distractors", [])) and not _has(part, ctx.get("nouns", [])):
		return _result("clarify", "", "other_reference")
	if _has(part, ["哪","吗","什么","which","can i reach","can you reach","could i reach","do you think"]) and not (_fresh.search(part) or _has(part, ["拿哪","取哪","挑哪","哪把就","哪把给","哪把借","借哪","递哪"])):
		return _result("ignore", "", "question")
	var relation := ("player" if player else "actor") + (".far" if far else ".near")
	var index := _prepared if not _prepared.is_empty() else _indices(ctx.get("targets", []))
	var id: String = index.get(relation, "")
	if id == "" or (not ids.is_empty() and (ids.size() != 1 or ids[0] != id)):
		return _result("clarify", "", "spatial_conflict")
	if effort and not near:
		if ctx.get("effort_frame", "") == "blocked":
			return _result("clarify", "", "route_blocked")
		var explicit_cost := actor or player or _has(part, ["步数","少走","走最少","最少路","fewest steps","least walking","shortest walk","less walking"])
		if ctx.get("effort_frame", "") == "distance" and explicit_cost:
			return _result("propose", id, "effort_distance", relation)
		if far or player:
			return _result("clarify", "", "no_cost_metric")
		# The binary worker can only endorse this single spatial relation.
		return _result("review", id, "indirect", relation)
	return _result("propose", id, "scoped_distance", relation)


func _task(part: String, ctx: Dictionary) -> Dictionary:
	var actions := []
	for action in ctx.get("actions", []):
		if not _has(part, action.aliases):
			continue
		if action.has("unsupported") and _words(action.unsupported) and _has(part, action.unsupported):
			return _result("clarify", "", "unsupported_verb")
		if _has(part, action.verbs):
			actions.append(action.id)
	if actions.is_empty():
		return {}
	if actions.size() != 1 or _has(part, ["would it","is it","will it","i'm going","i'll go","i will","i plan","i might","couldn't","won't","cannot","can't","could we","should we","我去","我会","我要去","我想去","我准备","打算","不能","不可能","点不着","没法","走不到","无法","怎么","好像","能点着","wet","湿的"]):
		return _result("ignore", "", "description")
	if _deny_choice.search(part.replace("别的","")):
		return _result("cancel", "", "task_refused")
	if _has(part, ["after","when","later","等到","再说","之后","一会儿"]):
		return _result("defer", "", "condition")
	if _fresh.search(part) or _ask_now.search(part) or _has(part, ["walk","go","head","move","light","start","ignite","make","kindle","warm","去","走","到门","生火","点火","点燃","点个","点上","过去"]):
		return _result("propose", actions[0], "scoped_task")
	return {}


func _resolve_turn(s: String, ctx: Dictionary, base: Dictionary, hint: Dictionary) -> Dictionary:
	if base.reason == "too_many_clauses":
		return {}
	var stem := s.strip_edges().rstrip("，。！…,.!?？ ")
	var clauses := _boundary.sub(stem.replace("anything but ", "anything except "), "|", true).split("|", false)
	if clauses.size() > 24:
		return _result("clarify", "", "too_many_clauses")
	if _withdraw_now.search(stem) or stem == "停":
		return _result("cancel", "", "direct_stop")
	if _has(stem, ["“","”","‘","「","」","\"","别停","不要停","don't stop","do not stop"]):
		return super._resolve_turn(s, ctx, base, hint)
	var report := _said.search(stem) != null
	var conditional := _conditional.search(stem) != null
	var past := _past_time.search(stem) != null or _report.search(stem.replace("送过来","送来")) != null
	var withdrawn := _reject_all.search(stem) != null
	if _has(stem, ["撤回","收回","撤销","撤了","作废","forget i","disregard my","ignore my","别送过来","别递过来"]) and not _has(stem, ["他说","她说","说过","故事","上次","昨天","who","he said","she said","heard","remember","yesterday","instead","改成","换成"]):
		return _result("cancel", "", "direct_retraction")
	var last := ""
	var recent := ""
	# Only a later explicit instruction may replace an earlier one. A bare
	# mention after a conjunction, or a negated change, cannot replace it.
	for i in range(clauses.size()-1, -1, -1):
		var part := clauses[i].strip_edges()
		if part.is_empty():
			continue
		if last == "":
			last = part
		if _reject_all.search(part) and not _has(part, ["算了改","算了换","算了我","never mind that"]) and not _said.search(part) and not _past_time.search(part):
			if i > 0 and not report and not _has(part, ["留","别费劲","别来回","不用特地","no need to walk","don't worry"]) and _items(part, ctx).is_empty() and not _has(part, ["换","改","instead","but","rather"]):
				return _result("cancel", "", "final_withdrawal")
			break
		if _ask_now.search(part) or _fresh.search(part) or _has(part, ["walk","go to","head to","light","去门","点火","生火","点燃"]):
			recent = part
			break
	var correction := recent != "" and recent != stem and not _negated_change.search(stem) and not _deny_choice.search(recent) and not _report.search(recent) and not _past_time.search(recent) and not _talking.search(recent)
	var quoted := _has(stem, ["he said","she said","they said","told me","told you","you said","says","someone said","friend said","heard","shouted","quoted","recording","他让","她让","他说","她说","你说","有人说","听到","听见","转述","复述","录音","在争","上面写"])
	if report and (quoted or not correction or not _has(stem, ["i said","i asked","i meant","almost said","meant","我说","我问","我刚","说错","口误","but now","now i","我现在"])):
		if withdrawn and _reject_all.search(last) and not _said.search(last) and not quoted:
			return _result("cancel", "", "final_withdrawal")
		return _result("ignore", "", "reported")
	if conditional:
		if withdrawn and not report and (_has(stem, ["after all","i found","i've got","don't need","不用了","算了","不需要了"]) or _reject_all.search(clauses[0])):
			return _result("cancel", "", "withdrawn")
		return super._resolve_turn(s, ctx, base, hint)
	if _non_action.search(stem) and not correction:
		return _result("ignore", "", "negated")
	if _negated_change.search(stem):
		return _result("ignore", "", "negated")
	if _has(stem, ["stop raining","rain stop","雨停","雨会停","雨什么时候停"]) or base.reason == "quoted_or_conditional":
		return super._resolve_turn(s, ctx, base, hint)
	if past and not correction:
		if withdrawn and (not _past_time.search(last) or _has(stem, ["先别","不用了","don't need","no thanks","never mind","算了","取消","不需要了"])):
			return _result("cancel", "", "withdrawn")
		return _result("ignore", "", "reported")
	var active := recent if correction else stem
	if _talking.search(active) or _has(active, ["either","or","或者","两个都","都给","两把都要","are you","is it possible"]):
		return super._resolve_turn(s, ctx, base, hint)
	var ids := _items(active, ctx)
	var named := _items(stem, ctx)
	var revised := _repair.search(stem) != null or _deny_choice.search(stem) != null or report or past or withdrawn
	if withdrawn and not correction and named.size() < 2:
		if not _has(stem, ["don't bother walking","别费劲","别来回","不必走","别折腾","别绕","别多走","别跑","no need to walk"]):
			return _result("cancel", "", "withdrawn")
	if _has(stem, ["全都别","都别拿","都不拿","都不要","neither","leave both","neither of them","leave them both"]):
		return _result("cancel", "", "withdrawn")
	var task := _task(active, ctx)
	if not task.is_empty():
		if task.decision != "propose" or named.is_empty() or revised:
			return task
		return _result("clarify", "", "two_requests")
	if not ctx.choosing:
		return super._resolve_turn(s, ctx, base, hint)
	if correction and ids.size() == 1 and revised and not _has(active, ctx.get("distractors", [])) and _relative(active) == "":
		return _result("propose", ids[0], "final_choice")
	if _has(stem, ["anything except","anything but","except for","instead of","rather than","除外","除了"]) and named.size() > 1:
		var kept := []
		for part in clauses:
			if not _has(part, ["anything except","except for","rather than","instead of","除了","除外"]) and not _deny_choice.search(part):
				kept.append_array(_items(part, ctx))
		if kept.size() == 1:
			return _result("propose", kept[0], "explicit_alternative")
	if _has(active, ["left","right","左","右"]) and _has(active, ["第一","头一","第一个","first","数起","数过来"]) and not _deny_choice.search(active):
		var side := "left" if _has(active, ["左","left"]) else "right"
		if _has(active, ["从右","from the right","from right"]):
			side = "right"
		var id: String = _indices(ctx.get("targets", [])).get(side, "")
		return _result("propose", id, "ordinal", side) if id != "" else _result("clarify", "", "tied")
	var spatial := _spatial_choice(active, ctx, ids)
	if spatial.is_empty() and correction and not revised and ids.is_empty():
		spatial = _spatial_choice(stem, ctx, named)
	if not spatial.is_empty():
		return spatial
	return super._resolve_turn(s, ctx, base, hint)
