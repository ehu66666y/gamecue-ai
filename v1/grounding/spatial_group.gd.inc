# Collapse the whole direction before identifying a target class.
static var _sg_hint := RegEx.create_from_string(@hint@)
static var _sg_direction := RegEx.create_from_string(@direction@)
static var _sg_english := RegEx.create_from_string(@english@)
static var _sg_tagged := RegEx.create_from_string(@tagged@)
static var _sg_chinese := RegEx.create_from_string(@chinese@)
static var _sg_zh_tagged := RegEx.create_from_string(@zh_tagged@)
static var _sg_predicate := RegEx.create_from_string(@predicate@)
static var _sg_barrier := RegEx.create_from_string(@barrier@)
static var _sg_conflict := RegEx.create_from_string(@conflict@)


static func _sg_singular(term: String) -> String:
	if term.ends_with("ies"):
		return term.left(-3) + "y"
	if term.ends_with("xes") or term.ends_with("ches") or term.ends_with("shes") or term.ends_with("sses"):
		return term.left(-2)
	return term.left(-1)


func _read_spatial_group(u: Dictionary, text: String, frame: Dictionary, tick: int,
		offered: String, prior: Dictionary, scene: Dictionary) -> Dictionary:
	if _glossary == null or prior.route == "cancel" or prior.reason in [
			"pending_authorization", "condition_unverified", "unmet_condition", "missing_selection",
			"final_withdrawal", "not_available"] or u.get("invalid_role", false) \
			or u.names.size() == 1 and u.names[0].ids.size() <= 1 \
			or u.actions.size() == 1 and u.actions[0].ids.size() != 1:
		return {}
	var line: String = u.line
	if u.actions.size() == 1 and _cl_background_hint.search(line) != null:
		var aside := _cl_preface.search(line)
		if aside != null:
			line = line.substr(aside.get_end())
	var bearing := _sg_direction.search(line)
	if bearing == null or line.contains("\ue003"):
		return {}
	var reduced := line.left(bearing.get_start()) + "\ue003" + line.substr(bearing.get_end())
	var english := line.contains(" ")
	var gaze := bearing.get_start("gaze") >= 0
	var endpoint := bearing.get_start("leftmost") >= 0 or bearing.get_start("rightmost") >= 0
	if prior.route == "preview" and english and not endpoint and _sg_conflict.search(reduced) != null:
		return _hold("unresolved_direction")
	if _sg_barrier.search(line) != null:
		return {}
	if not u.actions.is_empty():
		var form: String = u.actions[0].term
		if _tone_stop.search(form) != null or _sg_barrier.search(form) != null or _spatialinflected.search(form) != null:
			return {}
	var kind := ""
	var pair := false
	var player := false
	var common := false
	var edge := false
	var extended := false
	var predicate_class := false
	var plural := ""
	if english:
		var en := _sg_english.search(reduced)
		if en == null and not _glossary._spoken_classes.is_empty():
			en = _sg_tagged.search(reduced)
			extended = true
		if en == null:
			return {}
		if line.ends_with("?") and (u.actions.is_empty() or not line.contains(" you ") and not line.contains(" you?")):
			return _hold("question", "none") if prior.route == "preview" else {}
		edge = en.get_start("edge") >= 0
		if edge and bearing.get_start("left") < 0 and bearing.get_start("right") < 0:
			return {}
		plural = en.get_string("front") + en.get_string("pair")
		kind = en.get_string("before") + en.get_string("after")
		if kind in ["one", "whatever", "whichever", "whoever"]:
			kind = ""
		if plural != "":
			if kind != "" or en.get_start("front") >= 0 and en.get_start("pair") >= 0:
				return _hold("unverified_category")
			pair = true
			kind = _sg_singular(plural)
		if en.get_start("origin") >= 0 and bearing.get_start("near") < 0 and bearing.get_start("far") < 0:
			return {}
		player = en.get_string("origin") == "me"
		common = en.get_string("origin") == "us"
	else:
		var zh := _sg_chinese.search(reduced)
		if zh == null and not _glossary._spoken_classes.is_empty():
			zh = _sg_zh_tagged.search(reduced)
			extended = zh != null
		if zh != null:
			pair = extended and zh.get_start("counted") >= 0
			kind = zh.get_string("counted" if pair else "kind")
			var mine := zh.get_string("mine")
			if mine != "" and not ((mine == "近" and bearing.get_start("far") >= 0) or
					(mine == "远" and bearing.get_start("near") >= 0)):
				return _hold("conflicting_distance")
			if mine != "" or bearing.get_string().ends_with("处"):
				pair = true
		else:
			if bearing.get_start("leftmost") < 0 and bearing.get_start("rightmost") < 0:
				return {}
			var predicate := _sg_predicate.search(reduced)
			if predicate == null:
				return {}
			predicate_class = true
			kind = predicate.get_string("group")
		common = bearing.get_string().contains("我们")
		player = not common and bearing.get_string().contains("我")
	if kind == "" and not gaze:
		return {}
	var marked := kind == Language.NOUN
	if marked != (u.names.size() == 1) or u.collision and not marked:
		return {}
	if marked:
		kind = u.names[0].term
	var tag: String = "" if predicate_class else _glossary._spoken_classes.get(kind, "")
	if english and pair and not _glossary._spoken_classes.is_empty():
		var explicit_plural: String = _glossary._spoken_classes.get(plural, "")
		if tag != "" and explicit_plural != "" and explicit_plural != tag:
			return _hold("unverified_category")
		if explicit_plural != "":
			tag = explicit_plural
	if extended and tag == "":
		return {}
	if marked and tag != "":
		return _hold("unverified_category")
	var op: String = offered if u.actions.is_empty() else u.actions[0].ids.keys()[0]
	if not _registered_verb(op) or offered != "" and offered != op:
		return _hold("unresolved_operation")

	# Only the current frame contributes members. The glossary is veto-only.
	var scope: Array = frame.items
	var principal := 0
	if tag != "":
		# Compare every member before checking authority. A single item
		# can verify an absolute side or aim, never a comparison.
		scope = []
		for item: Dictionary in frame.items:
			if item.tags.has(tag):
				scope.append(item)
		var absolute := gaze or not edge and (bearing.get_start("left") >= 0 or bearing.get_start("right") >= 0)
		if scope.is_empty() or pair and scope.size() != 2 or not absolute and scope.size() < 2:
			return _hold("unverified_category")
	elif kind != "":
		scope = []
		var tail := " " + kind if english else kind
		var prefix := kind + " of "
		var names := {}
		var explicit_group: bool = marked and _glossary._group_alias(kind)
		for item: Dictionary in frame.items:
			var member: bool = marked and u.names[0].ids.has(item.id)
			var label: String = _live._known_words.get(item.label, "")
			if label == "":
				label = Glossary._fold(item.label)
			if label == kind or label.ends_with(tail) or english and label.begins_with(prefix):
				principal += 1
			for alias: String in _visible_terms(item, _live._known_words):
				names[alias] = true
				if alias == kind or alias.ends_with(tail) or english and alias.begins_with(prefix):
					if not marked:
						member = true
					elif not member:
						return _hold("unverified_category")
			if member:
				scope.append(item)
		if not explicit_group and (not _glossary._directed_head(kind, names)
				or english and _glossary._class_prefix(kind) and not _glossary.confirms_prefix(kind + " ", names)):
			return _hold("unverified_category")
		if scope.is_empty() and english and not pair and not marked and _classgeneric.search(kind) != null:
			return {}
		if scope.size() < 2 or pair and scope.size() != 2:
			return _hold("unverified_category")

	# Quantize the measurements for the C# comparison. The full observation
	# and the winning identity are still checked by the ordinary receipt path.
	var left := bearing.get_start("left") >= 0 or bearing.get_start("leftmost") >= 0
	var right := bearing.get_start("right") >= 0 or bearing.get_start("rightmost") >= 0
	var far := bearing.get_start("far") >= 0
	var lens := PackedFloat32Array([0.9, 0.0])
	var best := INF
	var second := INF
	var id := ""
	for item: Dictionary in scope:
		if gaze:
			lens[1] = -item.alignment
		elif left or right:
			if not item.has("horizontal"):
				return _hold("missing_axis")
			lens[1] = item.horizontal if left else -item.horizontal
		else:
			if player and not item.has("player_distance"):
				return _hold("missing_axis")
			var d: float = item.player_distance if player else item.distance
			lens[1] = -d if far else d
		var cost := lens[1]
		if cost < best:
			second = best
			best = cost
			id = item.id
		elif cost < second:
			second = cost
	if id == "" or second - best <= (0.00100012 if gaze else 0.001) or gaze and best > -lens[0]:
		return _hold("ambiguous")
	if common:
		var winner := 0.0
		for item: Dictionary in scope:
			if not item.has("player_distance"):
				return _hold("missing_axis")
			if item.id == id:
				lens[1] = item.player_distance
				winner = lens[1]
		for item: Dictionary in scope:
			if item.id == id:
				continue
			lens[1] = item.player_distance
			if (winner - lens[1] if far else lens[1] - winner) <= 0.001:
				return _hold("viewpoints_disagree")
	if tag == "" and endpoint and not marked and principal < 2 and not bearing.get_string().contains("most"):
		for item: Dictionary in frame.items:
			if item.id == id:
				continue
			if not item.has("horizontal"):
				return _hold("unverified_category")
			lens[1] = item.horizontal if left else -item.horizontal
			if lens[1] - best <= 0.001:
				return _hold("unverified_category")
	if not edge and (bearing.get_start("left") >= 0 or bearing.get_start("right") >= 0):
		if best >= 0:
			return _hold("unverified_axis")
		if second < 0:
			return _hold("ambiguous")
	if tag != "":
		return _bind_edit_pair(op, id, "spatial_tag", text, frame, tick, scene)
	if prior.route == "preview" and prior.target == id and prior.verb == op:
		return prior
	return _bind_edit_pair(op, id, "spatial_group", text, frame, tick, scene)
