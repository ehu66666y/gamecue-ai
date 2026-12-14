@tool
extends "res://addons/gamecue_ai/adaptive.gd"
## Parse speech acts separately from object identity. Only live host data can
## resolve a reference. Even the most confident classifier cannot issue a verb.
const Signals := preload("res://addons/gamecue_ai/role_signals.gd")
const NONE := "ignore"
const STOPPED := "cancel"
const CLARIFY := "clarify"
const TALK := "aside"
const PREVIEW := "propose"
var use_head := true
var _head_active := true
var _cues := Signals.new()
var _whitespace := RegEx.create_from_string("\\s+")


func _init() -> void:
	Signals.prepare()


static func _clean(text: String) -> String:
	return text.strip_edges().to_lower().replace("’", "'").replace("‘", "'").replace("dont ", "don't ").replace("cant ", "can't ").replace("i'ma ", "i will ").replace("plz", "please").replace("i ll ", "i'll ")


func _parts(s: String) -> Array[String]:
	var parts: Array[String] = []
	var cursor := 0
	for m in Signals._patterns["cut"].search_all(s):
		var part := s.substr(cursor, m.get_start()-cursor).strip_edges()
		if part != "":
			parts.append(part)
		cursor = m.get_end()
	var tail := s.substr(cursor).strip_edges()
	if tail != "":
		parts.append(tail)
	return parts


static func _alt(items: Array, id: String) -> String:
	if items.size() != 2:
		return ""
	if items[0].id == id:
		return items[1].id
	return items[0].id if items[1].id == id else ""


static func _mentions(s: String, items: Array) -> Array:
	var found := []
	for item in items:
		if _has(s, item.aliases):
			found.append(item.id)
	return found


static func _only_action(kind: String, actions: Array) -> String:
	var match_id := ""
	for action in actions:
		if action.get("role") == kind:
			if match_id != "":
				return ""
			match_id = action.id
	return match_id


func _task(s: String, ctx: Dictionary) -> Dictionary:
	var actions: Array = ctx.get("actions", [])
	var explicit := []
	var walking := (_cues.hit("exit_request", s) and not _has(s, ["get the door", "let's go with", "let's go for",
			"go over", "out of the two", "something out of", "on my way", "on our way", "before we go", "when i go",
			"when we go", "got lost", "my way out"]))
	if (_has(s, ["away from the", "away from that", "你别去", "远离", "离开门", "别靠近", "不要靠近", "is warm", "was warm",
			"this fire", "自己生火", "我自己点", "我来点", "我自己去", "我自己走", "我来开门"])):
		return _result(NONE, "", "non_directive")
	var heat := _cues.hit("warm", s) and _cues.hit("ignite_request", s)
	for item in actions:
		if not _has(s, item.aliases):
			continue
		if item.get("role") == "go":
			walking = walking or (_cues.hit("move", s) and not _has(s, ["get the door", "on my way", "way out", "left",
					"got lost", "找出", "帮我找", "传送门", "去过"]))
		elif item.get("role") == "warm":
			# Words like "get" or 点 do not by themselves grant ignition.
			continue
		elif _has(s, item.verbs):
			explicit.append(item.id)
	if not walking and not heat and explicit.is_empty():
		return {}
	if (walking or heat) and not _cues.hit("direct_task", s):
		return _result(NONE, "", "not_addressed")
	if walking and heat or explicit.size() > 1:
		return _result(CLARIFY, "", "two_tasks")
	var id := _only_action("go" if walking else "warm", actions) if walking or heat else ""
	if not explicit.is_empty():
		if id != "" and explicit.front() != id:
			return _result(CLARIFY, "", "conflicting_task")
		id = explicit.front()
	if id == "":
		return _result(CLARIFY, "", "unavailable")
	if _cues.hit("no_action", s) and not _has(s, ["why don't you", "why don't we"]):
		return _result(STOPPED, "", "task_withdrawn")
	if (_cues.hit("real_question", s) and not _has(s, ["why don't you", "why don't we"]) or _has(s, ["would it",
			"what if", "do i", "plan to", "i'll go", "i'm going", "i'll be", "i'm heading", "i'm leaving", "myself",
			"i can do", "我去", "我自己去", "我要去", "我打算", "我准备", "我来点", "我要出", "我自己来", "我想去", "我会去", "的话", "我先去", "我来生", "自己出门",
			"我要走了"])):
		return _result(NONE, "", "description")
	return _result(PREVIEW, id, "live_verb")


func _topic(s: String, requested: bool, intent: String) -> String:
	if (_cues.hit("joke", s) and not _has(s, ["不开玩笑", "别开", "别讲", "不想听", "don't tell", "no joke", "not a joke",
			"funny how", "funny i"])):
		return "joke"
	var question := _cues.hit("question", s)
	if _cues.hit("breakfast", s):
		if _has(s, ["today", "今天", "今早", "昨天", "昨晚", "yesterday", "last week",
				"this morning", "后天", "过敏", "allergic", "多少钱", "几点", "how much", "calories", "what time"]):
			return ""
		return "breakfast"
	if (_cues.hit("weather", s) and (question or intent == "aside" or _has(s, ["forecast", "天气", "预报", "雨",
			"下雨"])) and not _has(s, ["伞", "umbrella", "raincoat", "will you bring", "yesterday", "yesterday's",
			"temperature", "气温", "昨天", "上周", "去年", "打雷", "暴雪", "漏雨", "raincoat", "修理"])):
		return "forecast"
	if (not requested and _cues.hit("hello", s) and s.length() < 65 and not _has(s, ["which", "what time",
			"what is", "what's that", "who", "where", "when", "can you", "could you", "give", "help", "多少钱", "怎么走", "能不能",
			"有没有", "我想", "我要", "谁", "哪", "什么"])):
		return "hello"
	return ""


func _focus(s: String, parts: Array[String], ctx: Dictionary) -> String:
	# Prefer the last complete clause over trailing thanks, qualifications and fillers.
	if parts.size() < 2:
		return s
	for i in range(parts.size()-1, -1, -1):
		var p := parts[i]
		if _cues.hit("retire", p) or _cues.hit("hard", p):
			return p
		if (_has(p, ["请", "谢谢", "多谢", "麻烦了", "please", "thank you", "thanks", "mei", "小梅", "would you", "could you",
				"will you", "行不行", "好不好", "行吗", "okay"]) and p.length() <= 12 and not _cues.hit("exit", p)
				and not _cues.hit("warm", p) and _mentions(p, ctx.get("targets", [])).is_empty()):
			continue
		if (_cues.hit("exit_request", p) or _cues.hit("warm", p) or _cues.hit("near", p) or _cues.hit("effort", p)
				or _cues.hit("far", p) or _cues.hit("left", p) or _cues.hit("right", p) or not _mentions(p, ctx.get("targets",
				[])).is_empty()):
			return p
	return s


func _relative_pick(s: String, ctx: Dictionary, index: Dictionary) -> Dictionary:
	var left := _cues.hit("left", s) and not _has(s, ["i left", "left behind", "have left", "left it", "left over"])
	var right := _cues.hit("right", s)
	if left and right:
		if _has(s, ["first", "第一", "头一", "头一个"]) and _has(s, ["from", "从", "数"]):
			left = _has(s, ["从左", "from the left", "from left"])
			right = not left
		else:
			return _result(CLARIFY, "", "two_sides")
	if (_has(s, ["right there", "that's right", "that one there", "that one i", "that one i'm",
			"that one i showed", "指向", "我指", "我说的那个", "how to reach"]) and not _has(s, ["closest", "nearest", "beside",
			"脚边", "旁边"])):
		return _result(CLARIFY, "", "no_pointing")
	var near := _cues.hit("near", s)
	var far := (_cues.hit("far", s) and not _has(s, ["不想走远", "别走远", "不用走远", "不用跑远", "不必走远", "别跑远", "don't go far",
			"don't walk far", "not far", "how far", "too far", "as far", "别走太远"]))
	var effort := _cues.hit("effort", s)
	var player := _cues.hit("player", s)
	var actor := _cues.hit("actor_position", s) or _has(s, ["你边上", "小梅那", "你身边", "你在的地方"])
	if actor and _has(s, ["往我这", "向我这", "替我", "给我拿", "送到我这"]):
		player = false
	var relation := ""
	if left or right:
		relation = "left" if left else "right"
	elif near or far or effort:
		if (far and _has(s, ["不用走", "不要走", "少走", "别走", "不用你", "不用跑", "省得你", "省得我", "省得走", "别跑远", "can't walk",
				"don't walk", "don't have to walk"])):
			far = false
		elif far and _has(s, ["from my", "from your", "from where", "from you", "from me", "less close", "离我", "离你",
				"离小梅", "我这边", "你那边", "more of a walk", "my end", "your end"]):
			near = false
		if player and actor or near and far:
			return _result(CLARIFY, "", "conflicting_reference")
		if effort and not near and ctx.get("effort_frame", "") != "distance":
			return _result(CLARIFY, "", "route_blocked")
		if not effort and not (player or actor or _cues.hit("actor", s)):
			return _result(CLARIFY, "", "missing_origin")
		relation = ("player" if player else "actor") + (".far" if far else ".near")
	if relation == "":
		return {}
	var id: String = index.get(relation, "")
	if id == "" or ctx.get("targets", []).size() < 2:
		return _result(CLARIFY, "", "tied_or_missing")
	if (effort and not (near or far or left or right or actor or player or _cues.hit("actor", s)) and not _has(s,
			["取", "拿", "给", "伸手", "省力", "递", "靠", "挑", "选", "步", "receive", "pass", "bring", "hand", "get", "pick",
			"take", "give", "fetch", "grab", "reach", "walk", "steps", "for you", "effort"])):
		# Optional local review only when the ambiguous phrase has no clear owner.
		return _result("review", id, "indirect", relation)
	return _result(PREVIEW, id, "live_relation", relation)


func _named_contrast(s: String, parts: Array[String], targets: Array, repair: bool) -> Dictionary:
	if _has(s, ["either", "both", "或者", "还是说", "以及", "都要", "都拿", "都给", "一起给", " or "]):
		return _result(CLARIFY, "", "multiple_options")
	for word in ["rather than", "instead of", " over the ", "而不是", "也不选"]:
		if s.contains(word):
			var kept := _mentions(s.get_slice(word, 0), targets)
			if kept.size() == 1 and not _cues.hit("neg_ref", s.get_slice(word, 0)):
				return _result(PREVIEW, kept.front(), "preferred")
	var affirmative := {}
	var excluded := {}
	var last_positive := ""
	var last_named := ""
	for part in parts:
		var ids := _mentions(part, targets)
		if ids.size() != 1:
			continue
		var key: String = ids.front()
		last_named = key
		if (_cues.hit("neg_ref", part) and not _has(part, ["不对", "你不用", "not the one i meant", "不用管", "no wait",
				"no i", "不行不行"])):
			excluded[key] = true
		else:
			affirmative[key] = true
			if (_cues.hit("later_choice", part) or _has(part, ["才对", "才是", "就它", "改", "i'm going", "i'm choosing",
					"i'm here for", "will do"])):
				last_positive = key
	if affirmative.size() == 1 and excluded.size() == 1 and not excluded.has(affirmative.keys().front()):
		return _result(PREVIEW, affirmative.keys().front(), "contrast")
	if (last_positive != "" and last_positive == last_named and not excluded.has(last_positive) and (repair
			or not excluded.is_empty() or affirmative.size() > 1)):
		return _result(PREVIEW, last_positive, "corrected_choice")
	if last_named != "" and repair and not excluded.has(last_named):
		return _result(PREVIEW, last_named, "revised_choice")
	# An unpunctuated repair must still have a boundary between two mentions.
	if repair or _cues.hit("neg_ref", s):
		for key in ["correction", "later_choice", "neg_ref"]:
			var last := _cues.last(key, s)
			if last < 1:
				continue
			var head := _mentions(s.substr(0, last), targets)
			var tail := _mentions(s.substr(last), targets)
			if head.size() == 1 and tail.size() == 1 and head.front() != tail.front():
				if key == "neg_ref":
					if _cues.hit("neg_ref", s.substr(0, last)):
						return _result(STOPPED, "", "all_excluded")
					return _result(PREVIEW, head.front(), "positive_span")
				if not _cues.hit("neg_ref", s.substr(last)):
					return _result(PREVIEW, tail.front(), "repaired_span")
	return _result(CLARIFY, "", "multiple_options")


func _resolve_choice(s: String, focus: String, parts: Array[String], ctx: Dictionary, index: Dictionary,
		repair: bool, pull: bool) -> Dictionary:
	var targets: Array = ctx.get("targets", [])
	var named := _mentions(s, targets)
	var fresh := _mentions(focus, targets)
	var excluded := _cues.hit("only_except", s)
	var other := _cues.hit("other", s)
	var denied := _cues.hit("neg_ref", s)
	if not named.is_empty() and _has(s, ctx.get("distractors", [])) and not _has(focus, ctx.get("nouns", [])):
		return _result(CLARIFY, "", "other_reference")
	if named.size() > 1:
		return _named_contrast(s, parts, targets, repair)
	var new_slot := (_cues.hit("effort", focus) or _cues.hit("near", focus) or _cues.hit("far", focus)
			or _cues.hit("left", focus) or _cues.hit("right", focus))
	var alternative := other and denied or excluded
	if named.size() == 1 and alternative:
		var alternate := _alt(targets, named.front())
		if alternate == "":
			return _result(CLARIFY, "", "no_alternative")
		return _result(PREVIEW, alternate, "exclude_one")
	var recent := ((repair or denied or pull or _cues.hit("later_choice", focus)) and focus != s and (new_slot
			or not fresh.is_empty()))
	if (recent and new_slot and not (_cues.hit("actor", focus) or _cues.hit("player", focus))
			and not (_cues.hit("left", focus) or _cues.hit("right", focus)) and not _cues.hit("effort", focus)):
		recent = false
	var part := focus if recent else s
	var negative := (_cues.hit("neg_ref", part) and not _cues.hit("temporary", part) and not _has(part, ["不对",
			"no wait", "no i", "no,", "not only", "不想让你", "别特地", "不用你", "别累", "别来回", "别跑", "别多走", "不用管", "别绕",
			"without moving", "别走太远", "不要走太远"]))
	var reference := _relative_pick(part, ctx, index)
	if alternative and reference.get("decision") == PREVIEW:
		var alternate := _alt(targets, reference.target)
		if alternate != "":
			return _result(PREVIEW, alternate, "exclude_side")
		return _result(CLARIFY, "", "no_alternative")
	if negative and (not named.is_empty() or not reference.is_empty()):
		return _result(STOPPED if pull else CLARIFY, "", "excluded")
	if (pull and not (recent or _cues.hit("temporary", s) or _has(s, ["no rush", "i'm good with", "don't mind",
			"don't care", "我都行", "我无所谓"]))):
		return _result(STOPPED, "", "withdrawal")
	if not reference.is_empty() and (named.is_empty() or recent and fresh.is_empty()):
		return reference
	if named.size() == 1:
		if reference.get("decision") == PREVIEW and named.front() != reference.target and not repair:
			return _result(CLARIFY, "", "conflicting_reference")
		return _result(PREVIEW, named.front(), "live_name")
	return {}


# Resolve exclusions to the same ID domain as positive references. A color
# and a relative position can identify the very same object in one layout.
func _guard_selection(choice: Dictionary, parts: Array[String], ctx: Dictionary, index: Dictionary) -> Dictionary:
	if choice.get("decision") not in [PREVIEW, "review"]:
		return choice
	for clause in parts:
		if not _cues.hit("neg_ref", clause) or _cues.hit("temporary", clause):
			continue
		if _has(clause, ["不对", "不用管", "no wait", "no i", "not only", "don't mind", "not a problem"]):
			continue
		var excluded := _mentions(clause, ctx.get("targets", []))
		if excluded.size() == 1 and excluded.front() == choice.target:
			return _result(CLARIFY, "", "excluded")
		if excluded.is_empty():
			var ref := _relative_pick(clause, ctx, index)
			if ref.get("target") == choice.target or ref.get("decision") == CLARIFY:
				return _result(CLARIFY, "", "excluded")
	return choice


func _classify(s: String, ctx: Dictionary, index: Dictionary, hint: Dictionary) -> Dictionary:
	var intention := String(hint.get("label", "")) if hint.get("margin", 0.0) >= 0.12 else ""
	var confident := intention if hint.get("margin", 0.0) >= 0.32 else ""
	var parts := _parts(s)
	if parts.is_empty():
		return _result(CLARIFY, "", "no_reference")
	var focus := _focus(s, parts, ctx)
	var named := _mentions(s, ctx.get("targets", []))
	var report := _cues.hit("report", s)
	var past := _cues.hit("memory", s)
	var quoted := _cues.hit("quoted", s) or _cues.hit("quote", s)
	var repair := _cues.hit("correction", s) or _cues.hit("repair", s)
	var fresh := _cues.hit("later_choice", focus) or _cues.hit("new_task", focus)
	var asked := _cues.hit("request", s)
	var selected := (_cues.hit("effort", s) or _cues.hit("near", s) or _cues.hit("far", s) or _cues.hit("left", s)
			or _cues.hit("right", s))
	var change := _cues.hit("time_shift", s)
	var topic := _topic(s, not named.is_empty(), intention)
	var denied := _cues.hit("neg_ref", s)

	var retraction := _cues.hit("retire", s)
	var speech_cancel := _has(s, ["当我没", "当没", "取消", "撤回", "撤了", "撤销", "打消", "收回", "作罢", "作废", "disregard",
			"undo", "cancel", "never mind", "withdraw", "take back", "end this", "scratch", "forget", "drop that"])
	var hesitant := (_cues.hit("temporary", s) and selected and not _has(s, ["别动", "别继续", "别拿", "别帮我拿", "不要啦",
			"都不要", "别走了", "不用了", "再方便", "也不用", "我有伞", "either umbrella", "i won't", "won't be", "leave them", "neither",
			"no thanks", "no thank you"]))
	var literal := _cues.hit("stop_word", s)
	var picking := (not _mentions(focus, ctx.get("targets", [])).is_empty() or _cues.hit("near", focus)
			or _cues.hit("far", focus) or _cues.hit("effort", focus))
	var shift_task := _cues.hit("exit_request", focus) or (_cues.hit("warm", focus) and _cues.hit("ignite", focus))
	var active := shift_task or picking
	var switched := (focus != s and s.rfind(focus) > 0 and active and not _cues.hit("neg_ref", focus)
			and not _cues.hit("no_action", focus) and not _cues.hit("retire", focus) and (fresh or shift_task or repair
			or denied or speech_cancel))
	var final_no := _cues.hit("retire", parts.back()) or _cues.hit("hard", parts.back())
	var paired := _cues.hit("only_except", s) or (_cues.hit("other", s) and (denied or not named.is_empty()))
	var history_cancel := _has(s, ["yesterday", "years ago", "last night", "i remember", "when i", "last year",
			"i said", "i told", "昨天", "我以前", "上次我", "那时", "还记得", "记得我", "以前我", "去年", "那会儿"])
	# A retraction can refer to one's own earlier words. A quoted or negated
	# cancellation ("he said stop", "don't cancel") is never permission.
	var clear_end := _cues.last("clear_end", s)
	var own_words := _has(s, ["当没", "当我没", "当咱没", "what i said", "what i asked", "i asked you", "i told you"])
	var reported := (quoted or history_cancel) and not own_words
	var negated_stop := _has(s, ["不要取消", "不要撤", "别取消", "别撤", "别停", "不用停", "别说停",
		"don't cancel", "do not cancel", "don't stop", "do not stop", "don't forget", "do not forget"])
	if negated_stop:
		return _result(NONE, "", "negated_stop")
	var new_order := switched and (fresh or shift_task or repair) and not (
		_cues.hit("guarded", focus) or _cues.hit("description", focus)
		or _cues.hit("memory", focus) or _cues.hit("report", focus)
		or _has(focus, ["i already have", "i have", "i've got", "i own", "我有", "我找到", "自己有", "自己带"]))
	var explicit_replacement := new_order and s.rfind(focus) > clear_end
	var outer_stop := _cues.last("explicit_stop", s)
	if _has(s, ["i said stop", "i said cancel", "i told you to stop", "i told you to cancel", "请等我", "等我一下", "先等等我",
		"please wait for me", "停一停", "所有操作立即终止", "别过去", "请别过去", "不要继续", "把这事作废"]) and not _cues.hit("quote", s):
		return _result(STOPPED, "", "explicit_stop")
	if outer_stop >= 0 and not (new_order and s.rfind(focus) > outer_stop):
		if not quoted or not _cues.hit("quote", s.substr(outer_stop)) and not _cues.hit("quoted", s.substr(outer_stop)):
			return _result(STOPPED, "", "explicit_stop")
	if (_has(s, ["don't bring", "do not bring", "don't get", "don't want", "别拿", "别给", "不要拿", "不要给"]) and _has(s,
			["the other", "another", "instead of", "另外", "另一个", "别的那把", "另一把"]) and not (quoted or new_order)):
		return _result(STOPPED, "", "declined_alternative")
	if (_cues.hit("new_abort", s) and not (new_order or reported and not s.begins_with("never mind") or paired
			and not _cues.hit("neg_ref", s))):
		return _result(STOPPED, "", "withdrawal")
	if quoted and _has(s, ["cancel \"", "cancel '", "cancel “", "撤销“", "撤回“", "取消“", "”取消", "”撤销", "”撤回"]):
		return _result(STOPPED, "", "quoted_request")
	if clear_end >= 0 and not reported and not explicit_replacement:
		return _result(STOPPED, "", "declined_offer")
	var retract := ((retraction or literal or speech_cancel or (confident == "cancel" and _cues.hit("withdraw",
			s))) and not (hesitant or switched or paired or named.size() > 1 and not final_no))
	if (not quoted and (literal or (speech_cancel and retract and not history_cancel and not _has(s, ["不要取消",
			"别取消", "不要撤", "don't cancel", "do not cancel", "取消了吗", "did i", "did you"])))):
		return _result(STOPPED, "", "withdrawal")
	if _cues.hit("countermand", s) and not (speech_cancel and switched):
		return _result(STOPPED if not (report or past) else NONE, "", "negated_change")
	if (_has(s, ["stop raining", "rain stop", "rain stops", "雨停", "雨会停", "雨什么时候停", "雨啥时候停"])
			and topic == "forecast" and not retraction and not _cues.hit("new_task", s)):
		return _result(TALK, "", "topic").merged({"fact": topic})
	if (not history_cancel and final_no and parts.size() > 1 and not (_cues.hit("quoted", parts.back())
			or _cues.hit("quote", s) or _cues.hit("report", parts.back()) or _cues.hit("memory", parts.back()))
			and not (hesitant or paired or named.size() > 1)):
		return _result(STOPPED, "", "final_withdrawal")
	if quoted and not _has(s, ["我现在", "这次我要", "now i want", "but now i", "i meant", "我说错"]):
		return _result(NONE, "", "reported")
	if (_cues.hit("hard", s) and not history_cancel and not (_cues.hit("conditional", parts.front())
			and not _cues.hit("hard", parts.front())) and not _has(s, ["did you", "说", "i asked", "停雨"])):
		return _result(STOPPED, "", "stop")
	if (retract and not history_cancel and (not (report or past) or speech_cancel or intention == "cancel"
			or _cues.hit("retire", focus) and not (_cues.hit("memory", focus) or _cues.hit("report", focus)))):
		return _result(STOPPED, "", "withdrawal")
	var pull := _cues.hit("withdraw", s) and not (hesitant or switched or paired)
	var query := _cues.hit("question", s)
	if topic == "" and _cues.hit("breakfast", s) and not (_cues.hit("warm", s) or _cues.hit("exit_request", s)):
		return _result(TALK, "", "no_authored_fact")
	if (topic != "" and not (past and topic == "joke" or _cues.hit("warm", s) and _cues.hit("ignite", s)
			or _cues.hit("exit_request", s) and _cues.hit("new_task", s)) and not (topic == "hello" and (pull or asked
			and not _has(s, ["招呼", "hello", "hi", "好久", "你好", "long time", "how are"])))):
		return _result(TALK, "", "topic").merged({"fact": topic})
	if (_has(s, ["what if", "did you say", "哪一把", "哪一个", "我刚才说的", "刚才说的那", "我说的那个", "刚才那一"]) and (named.size() > 1
			or _cues.hit("deixis", s) and named.is_empty() and not selected)):
		return _result(CLARIFY, "", "missing_reference")
	if _cues.hit("prohibited", s):
		return _result(STOPPED if not (report or past) else NONE, "", "prohibited")
	var deferred_choice := (shift_task and _has(parts[0], ["i'll choose", "i'll pick", "i'll decide", "我再选",
			"我再挑"]) and not _cues.hit("guarded", focus))
	if _cues.hit("guarded", s) and topic == "" and not deferred_choice:
		if (_cues.hit("debate", s) or _cues.hit("unclear", s) and (named.size() > 1 or _has(s, ["whichever",
				"whatever", "哪把"]))):
			return _result(CLARIFY, "", "condition")
		return _result(NONE, "", "conditional")
	if _cues.hit("speaker_guard", s) and not (new_order and not _cues.hit("speaker_guard", focus) and repair):
		if query and named.is_empty() and not selected and not (_cues.hit("exit", s) or _cues.hit("warm", s)):
			return _result(TALK, "", "unrelated")
		return _result(NONE, "", "subject_or_intent")
	if (_cues.hit("observer", s) and not ((change or repair or new_order) and fresh and not _cues.hit("observer",
			focus))):
		return _result(NONE, "", "observer")
	var corrected_wording := (not quoted and _cues.hit("correction", s)
		and _has(s, ["应该是", "我说错", "口误", "看错", "i meant", "i mean", "my mistake", "typo"]))
	if (report or past) and not change and not corrected_wording:
		if (_has(s, ["我想借", "我想拿", "给我带", "我要借", "帮我挑", "我指的", "我说的那", "我刚想说", "i'd like", "i've been pointing",
				"i was talking about", "can i get", "i'll borrow"]) and _cues.hit("deixis", s)):
			return _result(CLARIFY, "", "missing_reference")
		if (not report and query and named.is_empty() and not selected and not _cues.hit("warm", s)
				and not _cues.hit("exit_request", s) and not history_cancel):
			return _result(TALK, "", "unrelated")
		if (not (switched and _cues.hit("new_task", focus) and not _cues.hit("memory", focus)
				and not _cues.hit("report", focus) and not _has(s, ["我以前", "我上次", "昨天", "last time", "used to", "i remember",
				"i heard someone"]))):
			return _result(NONE, "", "reported")
	if _cues.hit("information_only", s) and not (switched and not _cues.hit("information_only", focus) and fresh):
		if _cues.hit("unclear", s) and named.size() > 1:
			return _result(CLARIFY, "", "question")
		return _result(NONE if not named.is_empty() or selected else TALK, "", "information")
	if _cues.hit("unsupported", s):
		return _result(CLARIFY, "", "unsupported_verb")


	var undecided := (_cues.hit("debate", s) and not (paired or (repair and not query) or _has(s, ["两把都能", "都行",
			"whatever works", "either way", "if both", "or not", "between me", "between you", "if either", "either side"])))
	if (undecided or _has(s, ["我还没想好", "没有想好", "我没想好", "i can't decide", "i haven't decided", "哪把都可以", "都给我",
			"both of them please"])):
		return _result(CLARIFY, "", "ambiguous")
	if (_cues.hit("conditional", s) and not (_has(s, ["if possible", "if you can", "if that's", "if you please",
			"if it's", "if both", "even if", "if i", "if you heard", "if we're", "if that", "what if",
			"if you don't mind", "如果可以", "要是能", "要是两", "要是图", "要是都", "要是你", "要是不", "要是可以", "如果两", "如果都", "如果方便", "要是方便"])
			or switched and (selected or shift_task or _cues.hit("new_task", focus)) or repair and named.size() > 1)):
		if _cues.hit("unclear", s) and _cues.hit("request", s) and named.is_empty():
			return _result(CLARIFY, "", "condition")
		return _result(NONE, "", "conditional")
	var task := _task(focus, ctx)
	if task.is_empty() and focus != s and not selected and not (fresh and not named.is_empty()):
		task = _task(s, ctx)
	if not task.is_empty():
		# A queue of two commands cannot be represented by one preview.
		if (not named.is_empty() and _has(s, ["and", "then", "然后", "接着", "同时", "再去"]) and not (_cues.hit("correction",
				s) or denied)):
			return _result(CLARIFY, "", "two_tasks")
		if not named.is_empty() and not (switched or repair or pull or _has(s, ["先", "instead", "rather"])):
			return _result(CLARIFY, "", "two_tasks")
		if (_cues.hit("warm", s) and _cues.hit("ignite", s) and _cues.hit("exit_request", s) and not (repair or pull
				or _has(s, ["不去", "懒得", "不想", "不要去", "instead", "forget", "rather than"]))):
			return _result(CLARIFY, "", "two_tasks")
		return task
	if (pull and not (switched or selected or not named.is_empty() or paired or hesitant) or intention == "cancel"
			and not (asked or selected or query or not named.is_empty())):
		return _result(STOPPED, "", "withdrawal")
	if (_cues.hit("real_question", s) and not _has(s, ["bring", "hand", "give", "take", "go with", "get me",
			"pass me", "could i have", "借我", "帮我", "给我", "我要", "我想", "就要", "拿", "选", "递", "取", "i want", "i'll", "i need"])):
		if _cues.hit("unclear", s) and (_has(s, ["which", "哪", "选", "决定", "one with"]) or named.size() > 1):
			return _result(CLARIFY, "", "question")
		return _result(NONE if not named.is_empty() or selected else TALK, "", "information")
	if _cues.hit("info", s) and not (asked or repair or pull or _has(s, ["吧", "就", "please", "for me", "thanks"])):
		return _result(NONE if not named.is_empty() else TALK, "", "mention")
	if (named.size() == 1 and (_cues.hit("different_copy", s) and not denied or _cues.hit("other", s)
			and not denied and not repair)):
		return _result(CLARIFY, "", "unknown_copy")
	if (named.size() > 0 or selected) and _cues.hit("not_selection", s) and not (
			paired or new_order and not _cues.hit("not_selection", focus)
			or _has(s, ["给我", "递给", "就拿", "我选", "i'd like", "i'll take", "i want"])):
		if _has(s, ["指", "pointed", "showed", "third", "中间", "between"]):
			return _result(CLARIFY, "", "unknown_reference")
		return _result(NONE, "", "not_selection")
	if _cues.hit("landmark", s) and not paired:
		return _result(CLARIFY, "", "unknown_reference")
	if _cues.hit("conflicting_verb", s) and not (paired or new_order and not _cues.hit("conflicting_verb", focus)):
		return _result(CLARIFY, "", "unsupported_verb")
	if (selected or not named.is_empty()) and _cues.hit("description", s):
		var relative_clause := _has(s, ["where i'm", "where you're", "whichever", "the one i'm", "one you're",
				"from my position", "from where", "from here"])
		var requested_item := _has(s, ["递我", "给我", "交给", "拿来", "拿它", "给我用", "pass it", "give it", "can i use",
				"i'll have"])
		if not (relative_clause or requested_item or paired or new_order and not _cues.hit("description", focus)):
			return _result(NONE, "", "description")
	if ctx.choosing and ctx.get("offered", true) == false and not _cues.hit("item_order", s):
		return _result(CLARIFY, "", "no_offer")
	if ctx.choosing:
		var choice := _resolve_choice(s, focus, parts, ctx, index, repair, pull and not switched)
		if not choice.is_empty():
			return _guard_selection(choice, parts, ctx, index) if denied else choice
	elif not named.is_empty() or selected:
		return _result(CLARIFY, "", "no_offer")
	if (confident == "cancel" or intention == "cancel" and not query) and not hesitant:
		return _result(STOPPED, "", "role_withdrawal")
	if confident == "report":
		return _result(NONE, "", "role_report")
	if (_cues.hit("deixis", s) and (asked or intention != "aside" or not query) and not _has(s, ["what's that",
			"what's this", "what is that", "what is this"])):
		return _result(CLARIFY, "", "missing_reference")
	if intention == "aside" or query and not _cues.hit("unclear", s):
		return _result(TALK, "", "unrelated")
	if _cues.hit("unclear", s) or asked or intention in ["select", "unclear"] or _has(s, ctx.get("nouns", [])):
		return _result(CLARIFY, "", "no_reference")
	return _result(TALK, "", "unrelated")


static func valid_scene(context: Dictionary) -> bool:
	if not valid_context(context) or not context.get("offered", true) is bool:
		return false
	if context.get("effort_frame", "") not in ["", "blocked", "distance"]:
		return false
	for action in context.get("actions", []):
		if action.get("role", "") not in ["", "go", "warm"]:
			return false
	return true


func decide(text: String, context: Dictionary, options: Dictionary = {}) -> Dictionary:
	var start := Time.get_ticks_usec()
	var budget: Variant = options.get("budget_us", 16000)
	if (not valid_input(text) or not valid_scene(context) or not _number(budget) or budget > 500000
			or floor(budget) != budget or not options.get("cache", true) is bool or not options.get("experts", true) is bool):
		reset()
		return super.decide("", {}, options)
	_pending.clear()
	_last_ticket += 1
	var opts := {"cache": options.get("cache", true), "experts": options.get("experts", true),
			"budget_us": int(budget)}
	var trace := {"version": 1, "input": text, "context": context.duplicate(true), "options": opts, "votes": [],
			"ticket": _last_ticket, "stages": [], "operations": []}
	if use_head != _head_active:
		reset()
		_head_active = use_head
	if opts.cache:
		prepare(context)
	else:
		reset()
	var index := _prepared if opts.cache else _indices(context.get("targets", []))
	var cached: bool = opts.cache and _recent.has(text)
	var entry: Dictionary
	var hint_us := 0
	var parsed := Time.get_ticks_usec()
	if cached:
		entry = _recent[text].duplicate(true)
	else:
		var s := _whitespace.sub(_clean(text), " ", true)
		var hint := Signals.predict(s) if use_head else {}
		hint_us = Time.get_ticks_usec()-parsed
		_cues.begin(s)
		entry = {"hint": hint, "decision": _classify(s, context, index, hint)}
		_cues.end()
		if opts.cache:
			if _recent.size() >= CAPACITY:
				_recent.erase(_recent.keys().front())
			_recent[text] = entry.duplicate(true)
	trace.cache_hit = cached
	if not entry.hint.is_empty():
		trace.speech = entry.hint
		trace.stages.append({"stage": "speech", "result": "%s · Δ %.3f"%[entry.hint.label, entry.hint.margin],
				"us": hint_us})
	trace.merge(entry.decision, true)
	trace.stages.append({"stage": "cache" if cached else "parse", "result": trace.reason,
			"us": Time.get_ticks_usec()-parsed-hint_us})
	if trace.decision == STOPPED:
		trace.operations.append(_op("cancel", ""))
	elif trace.decision == PREVIEW:
		trace.operations.append(_op("propose", trace.target))
	elif trace.decision == "review":
		if not opts.experts or Time.get_ticks_usec()-start >= opts.budget_us:
			trace.decision = CLARIFY
			trace.target = ""
			trace.reason = "budget" if opts.experts else "disabled"
		else:
			trace.stages.append({"stage": "route", "result": "reach", "us": 0})
	trace.elapsed_us = Time.get_ticks_usec()-start
	trace.requires_confirmation = trace.decision == PREVIEW
	if trace.decision == "review":
		_pending = {"trace": trace.duplicate(true), "key": JSON.stringify(context, "", true, true), "start": start}
	return trace
