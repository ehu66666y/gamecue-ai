@tool
extends "res://addons/gamecue_ai/grounded.gd"
## The model returns a speech role and a reference. Only this host binding
## can resolve it to an eligible object, and it can create only a preview.
const Model := preload("res://addons/gamecue_ai/scene_data.gd")
static var _tokenizer := RegEx.create_from_string(Model.MODEL_TOKEN)
static var _spaces := RegEx.create_from_string("\\s+")
static var _vocabulary := {}
static var _checks := {}
static var _ascii := {}
static var _non_latin := {}
static var _latin := RegEx.create_from_string("[a-z]")
static var _tag_names: Array = []


func _init() -> void:
	super()
	use_head = false
	warmup()


static func warmup() -> void:
	if not _vocabulary.is_empty():
		return
	var tree := {}
	var names := []
	var checks := {}
	var ascii := {}
	var non_latin := {}
	for key in Model.CHECKS:
		var source: String = Model.CHECKS[key][0]
		var split: int = Model.CHECKS[key][1]
		checks[key] = RegEx.create_from_string(source)
		ascii[key] = RegEx.create_from_string(source.substr(split)) if split > 0 else checks[key]
		non_latin[key] = RegEx.create_from_string(source.left(split - 1)) if split > 0 else checks[key]
	_non_latin = non_latin
	_checks = checks
	_ascii = ascii
	for term in Model.WORDS:
		var node: Dictionary = tree
		for part in term.split(" "):
			if not node.has(part):
				node[part] = {}
			node = node[part]
		node[""] = Model.WORDS[term]
	for field in Model.MODEL_FIELDS:
		names.append("colour" if field in ["blue", "red"] else "side" if field in ["left", "right"] else field)
	_tag_names = names
	_vocabulary = tree


static func interpret(text: String) -> Dictionary:
	if not valid_input(text):
		return {}
	warmup()
	var parts := PackedStringArray()
	var features := {}
	var prev := "^"
	var line := _clean(_spaces.sub(text, " ", true))
	for token in _tokenizer.search_all(line):
		var piece := token.get_string()
		parts.append(piece)
		features[piece] = true
		features[prev + " " + piece] = true
		prev = piece
	features[prev + " $"] = true

	var first := PackedInt32Array()
	var last := PackedInt32Array()
	first.resize(Model.MODEL_FIELDS.size())
	last.resize(Model.MODEL_FIELDS.size())
	var index := 0
	var pos := 0
	prev = "^"
	var before := "^"
	while index < parts.size():
		var branch := _vocabulary
		var matched: Array = []
		var next := index + 1
		for j in range(index, mini(parts.size(), index + Model.MODEL_MAX)):
			if not branch.has(parts[j]):
				break
			branch = branch[parts[j]]
			if branch.has(""):
				matched = branch[""]
				next = j + 1
		index = next
		for key in matched:
			if key < 0:
				continue
			var field: String = _tag_names[key]
			if field == "filler":
				continue
			pos += 1
			if first[key] == 0:
				first[key] = pos
			last[key] = pos
			features["#" + field] = true
			features["#" + prev + " " + field] = true
			features["~" + before + " " + field] = true
			before = prev
			prev = field
	features["#" + prev + " $"] = true

	var scores := PackedInt32Array()
	scores.resize(Model.MODEL_WIDTH)
	for feature in features:
		if Model.FEATURES.has(feature):
			var row: Array = Model.FEATURES[feature]
			for i in Model.MODEL_WIDTH:
				scores[i] += row[i]
	var winner := 0
	var runner_up := -2147483647
	for i in range(1, Model.MODEL_LABELS.size()):
		if scores[i] > scores[winner]:
			runner_up = scores[winner]
			winner = i
		elif scores[i] > runner_up:
			runner_up = scores[i]
	var gap := scores[winner] - runner_up
	var role: String = Model.MODEL_LABELS[winner]
	var key := Model.resolve(role, gap, first, last, scores)
	var checks := _ascii if line.to_utf8_buffer().size() == line.length() else (_checks if _latin.search(line) else _non_latin)
	var gate := Model.candidates(line)
	key = Model.focus(key, role, gap, first, last, scores, line, checks, gate)
	key = Model.guard(key, gap, line, checks, gate)
	return {"label": role, "margin": float(gap) / Model.MODEL_QUANTUM,
		"reference": Model.compose(key, role, gap, first, last, scores, line, checks, gate)}


static func _by_alias(label: String, items: Array) -> String:
	var id := ""
	var keys := ["red", "红", "红色", "scarlet"] if label == "red" else ["blue", "蓝", "蓝色"]
	for item in items:
		for alias in item.aliases:
			if alias.to_lower() in keys:
				if id != "" and item.id != id:
					return ""
				id = item.id
	return id


func _classify(s: String, ctx: Dictionary, index: Dictionary, _hint: Dictionary) -> Dictionary:
	var prediction := interpret(s)
	var blocked := _result(CLARIFY, "", "no_safe_reference")
	if prediction.is_empty():
		return blocked
	var key: String = prediction.reference
	var choice := _bind_reference(key, ctx, index, s)
	choice.speech = prediction
	return choice


func _bind_reference(key: String, ctx: Dictionary, index: Dictionary, s: String) -> Dictionary:
	if key == "cancel":
		return _result(STOPPED, "", "withdrawn")
	if key == "none":
		return _result(NONE, "", "not_addressed")
	if key == "clarify":
		return _result(CLARIFY, "", "ambiguous")
	if key in ["breakfast","forecast","joke","hello","unknown"]:
		var fact := _result(TALK, "", "conversation")
		fact.fact = "" if key == "unknown" else key
		return fact
	if key in ["exit","wood"]:
		var action := _only_action("go" if key == "exit" else "warm", ctx.get("actions", []))
		if action.is_empty():
			return _result(CLARIFY, "", "unavailable")
		return _result(PREVIEW, action, "live_verb")
	if not ctx.choosing or (not ctx.get("offered", true) and not _cues.hit("item_order", s)):
		return _result(CLARIFY, "", "no_offer")
	var targets: Array = ctx.get("targets", [])
	var invert := key.begins_with("!")
	var slot := key.trim_prefix("!")
	var relation := ""
	var id := ""
	if slot in ["red", "blue"]:
		id = _by_alias(slot, targets)
	elif targets.size() > 1:
		if slot.ends_with("_cost"):
			if ctx.get("effort_frame", "") != "distance":
				return _result(CLARIFY, "", "route_blocked")
			slot = slot.replace("_cost","_near")
		relation = slot.replace("_",".")
		id = index.get(relation, "")
	if invert and id != "":
		id = _alt(targets, id)
		relation = ""
	if not id:
		return _result(CLARIFY, "", "tied_or_missing")
	return _result(PREVIEW, id, "current_scene", relation)
