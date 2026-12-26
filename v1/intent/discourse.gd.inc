# Keep the current item, registered prefix and shared noun separate. A
# removed neighbor must not make an ambiguous prefix suddenly unique.
func _resolve_chinese_ellipsis(frame: Dictionary, previous: String, prefix: String) -> String:
	var original := {}
	for item: Dictionary in frame.items:
		if item.id == previous:
			original = _visible_terms(item,_live._known_words)
			break
	if original.is_empty():
		return ""
	var owner := ""
	var chosen := ""
	var chosen_terms := {}
	for item: Dictionary in frame.items:
		var terms := _visible_terms(item,_live._known_words)
		for term: String in terms:
			if not term.begins_with(prefix):
				continue
			if item.id == previous or (owner != "" and item.id != owner):
				return ""
			owner = item.id
			var noun := term.substr(prefix.length())
			if noun != "" and terms.has(noun) and original.has(noun):
				chosen = item.id
				chosen_terms = terms
	if chosen == "" or not _glossary.confirms_prefix(prefix,chosen_terms):
		return ""
	return chosen


func _operation_contains(op: String, nominal: String) -> bool:
	var word := " "+nominal+" "
	var found := false
	for row: Array in _vocabulary:
		if not (" "+str(row[1])+" ").contains(word):
			continue
		if row[0] != Language.VERB or row[2] != op:
			return false
		found = true
	return found


func _resolve_particle(verb: String, noun: String, tail: String) -> String:
	var full := verb+" the "+noun
	var direct := full+" "+tail
	var short_form := verb+" "+noun+" "+tail
	var moved := verb+" "+tail+" the "+noun
	var op := ""
	var exact := false
	for row: Array in _vocabulary:
		if row[1] != direct and row[1] != moved and row[1] != short_form and row[1] != full:
			continue
		if row[0] != Language.VERB or (op != "" and row[2] != op) or _tone_stop.search(row[1]) != null:
			return ""
		op = row[2]
		if row[1] != full:
			exact = true
	if exact:
		return op
	if op == "":
		return ""
	var ending := " "+noun+" "+tail
	for row: Array in _vocabulary:
		if row[0] == Language.VERB and row[2] == op and row[1].ends_with(ending):
			return op
	return ""


func _resolve_subtype(frame: Dictionary, group: Dictionary, modifier: String) -> String:
	var prefix := modifier+" "
	var full: String = prefix+group.term
	var id := ""
	for item: Dictionary in frame.items:
		var terms := _visible_terms(item,_live._known_words)
		if not terms.has(full):
			continue
		if id != "" or not group.ids.has(item.id) or not _glossary.confirms_prefix(prefix,terms):
			return ""
		id = item.id
	return id


# Negative operands are checked on the same masked spans used for the
# positive decision. No unregistered verb or object is reconstructed.
# Resolve the positive side independently. Never infer an operation from
# the one registered token on the denied side.
func _guard_predicate(u: Dictionary, text: String, frame: Dictionary, tick: int,
		reply: Dictionary, scene: Dictionary) -> Dictionary:
	var cut := _cl_mode_veto.search(u.line)
	var veto_only: bool = cut == null or u.names.is_empty()
	if veto_only and _cl_mode_block.search(u.line) == null:
		return {}
	if _cl_mode_question.search(u.line) != null:
		return _hold("information","none")
	if veto_only:
		return _hold("denied_predicate","cancel") if reply.route == "preview" else reply
	if reply.route == "none" and reply.reason in ["reported","observed"]:
		return reply
	if (u.collision or u.names.size() != 1 or u.actions.size() > 2
			or u.names[0].position >= cut.get_start() or reply.reason == "condition_unverified"):
		return _hold("denied_predicate","cancel")
	var stem: String = u.line.left(cut.get_start())
	var op := ""
	if u.actions.size() == 2 and _cl_mode_direct.search(stem) != null:
		op = u.actions[0].ids.keys()[0]
	else:
		if u.actions.size() == 2:
			var token: Dictionary = u.actions[0]
			stem = stem.left(token.position) + token.term + stem.substr(token.position+1)
		var positive := _cl_mode_split.search(stem)
		if positive != null:
			op = _resolve_split(positive.get_string(1),positive.get_string(2),"")
		if u.actions.size() == 2 and not u.actions[0].ids.has(op):
			op = ""
	if op == "" or u.actions[-1].ids.has(op):
		return _hold("denied_predicate","cancel")
	return _bind_edit_pair(op,u.names[0].ids.keys()[0],"positive_predicate",text,frame,tick,scene)


func _operand_guard(text: String, frame: Dictionary, tick: int, offered: String,
		reply: Dictionary, u: Dictionary, scene: Dictionary) -> Dictionary:
	if u.names.is_empty() and u.actions.is_empty():
		return {}
	var line: String = u.line
	if (u.names.size() == 2 and u.actions.size() == 2 and not u.collision
			and u.verbs.size() == 2 and _cl_fresh_pair.search(line) != null):
		return _bind_edit_pair(u.actions[1].ids.keys()[0],u.names[1].ids.keys()[0],"replacement_instruction",text,frame,tick,scene)
	if _cl_exception.search(line) != null:
		return _hold("excluded_operand")
	if _cl_declined_edit.search(line) != null:
		return _hold("declined_correction","cancel")
	if u.names.size() == 2 and u.actions.size() <= 2 and _cl_affirmed_only.search(line) != null:
		if u.collision or u.targets.size() != 2:
			return _hold("conflicting_operand","cancel")
		var op: String = offered if u.actions.is_empty() else u.actions[0].ids.keys()[0]
		var keep: String = u.names[0].ids.keys()[0]
		if reply.route == "preview" and reply.target == keep and reply.verb == op:
			return reply
		if op == "" or (_glossary == null and u.actions.is_empty()) or reply.reason == "condition_unverified":
			return _hold("unresolved_contrast")
		return _bind_edit_pair(op,keep,"positive_operand",text,frame,tick,scene)
	var denial := _cl_refusal.search(line)
	if denial != null:
		if (reply.route == "none" and reply.reason in ["reported","observed"]
				and (not u.actions.is_empty() or line.contains("问"))):
			return reply
		if (not u.collision and u.names.size() >= 2 and reply.route == "preview"
				and u.names[-1].position >= denial.get_start() and not u.names[-1].ids.has(reply.target)
				and _cl_joint_denial.search(line) == null):
			for hit: Dictionary in u.names:
				if hit.position < denial.get_start() and hit.ids.has(reply.target):
					return reply
		if (u.names.is_empty() and not u.collision and u.actions.size() == 2 and u.verbs.size() == 2
				and reply.route == "preview" and u.actions[0].ids.has(reply.verb) and _cl_retained_op.search(line) != null):
			return reply
		return _hold("rejected_operand","cancel")
	return {}


func _read_scope(text: String, frame: Dictionary, tick: int, offered: String, subject: String,
		reply: Dictionary, parsed: Dictionary, scene: Dictionary) -> Dictionary:
	var u: Dictionary = parsed if not parsed.is_empty() else _mark(text,frame.items)
	var line: String = u.line
	var n: int = u.names.size()
	var a: int = u.actions.size()
	if _cl_narrated.search(line) != null:
		return _hold("quotation","none")
	if _cl_retract.search(line) != null:
		return _hold("spoken_retraction","cancel")
	if a > 0 and _cl_future.search(line) != null:
		return reply if reply.route == "cancel" else _hold("unmet_condition")
	if n > 0 and _cl_reported.search(line) != null:
		return _hold("observed_event","none")
	var exchange := _exchange(u,text,frame,tick,offered,subject,reply,scene)
	if not exchange.is_empty():
		return exchange
	if n > 0 and _cl_confusable.search(line) != null:
		if a == 1 and n == 2 and not u.collision and u.targets.size() == 2 and _cl_exclude.search(line) != null:
			return _bind_edit_pair(u.actions[0].ids.keys()[0],u.names[0].ids.keys()[0],
					"positive_operand",text,frame,tick,scene)
		if n < 2 or (reply.route == "preview" and (u.names[-1].ids.has(reply.target)
				or u.names[0].ids.size() != 1 or not u.names[0].ids.has(reply.target))):
			return _hold("unresolved_contrast")
	if n == 0 and subject != "" and text.contains(" "):
		var pair := _cl_particle.search(text)
		if pair != null:
			var op := _resolve_particle(pair.get_string(1),pair.get_string(2),pair.get_string(3))
			if op == "" or u.collision:
				return _hold("unresolved_particle")
			return _bind_edit_pair(op,subject,"principal_verb",text,frame,tick,scene)
	if n == 1 and a <= 1:
		var en := _cl_alt_en.search(line)
		var zh := _cl_alt_zh.search(line) if en == null else null
		if en != null or zh != null:
			if u.collision:
				return _hold("ambiguous_alternative")
			var op: String = u.actions[0].ids.keys()[0] if a > 0 else offered
			if op == "" or (en != null and en.get_start(1) >= 0 and not _operation_contains(op,en.get_string(1))):
				return _hold("unresolved_operation")
			var previous: String = u.names[0].ids.keys()[0]
			var id := (_rebase_one(frame,previous,en.get_string(2),{}) if en != null
					else _resolve_chinese_ellipsis(frame,previous,zh.get_string(1)+zh.get_string(2)))
			if id == "":
				return _hold("incomplete_alternative")
			return _bind_edit_pair(op,id,"qualified_alternative",text,frame,tick,scene)
	if a > 0 and (u.collision or n == 0 or line.contains("“")) and _cl_uncertain.search(line) != null:
		return _hold("description_needs_selection")
	if n == 1 and a == 0 and offered != "":
		var subtype := _cl_subtype.search(line)
		if subtype != null:
			var selected := _resolve_subtype(frame,u.names[0],subtype.get_string(1))
			if selected == "":
				return _hold("unobserved_subtype")
			return _bind_edit_pair(offered,selected,"qualified_subtype",text,frame,tick,scene)
	if (reply.route == "preview" or u.collision or a > 2 or n > 2 or reply.reason in [
			"final_withdrawal", "withdrawn_tail", "last_sentence", "group_withdrawal", "closing_withdrawal",
			"pending_authorization", "unavailable", "not_available", "unseen_landmark",
			"missing_selection", "condition_unverified"]):
		return {}

	if n == 1 and line.contains(" "):
		var filled := _read_slots(u,text,frame,tick,scene)
		if not filled.is_empty():
			return filled

	var reason := ""
	if n == 1 and a > 0:
		if a == 2 and u.verbs.size() == 1 and (_cl_interrupted.search(line) != null or _cl_resume.search(line) != null):
			reason = "restated_request"
		elif u.verbs.size() == 1 and _cl_title.search(line) != null:
			reason = "named_title"
		elif a == 1 and _cl_purpose.search(line) != null:
			reason = "request_with_reason"
		elif a == 1 and _cl_explicit.search(line) != null:
			reason = "explicit_alternative"
		elif a == 2 and _cl_new_op.search(line) != null:
			reason = "revised_predicate"
		elif a == 2 and _cl_attribute.search(line) != null:
			reason = "modified_object"
	elif n == 1 and a == 0 and line.contains(" ") and _cl_supplement.search(line) != null:
		var tail := _cl_supplement.search(line).get_string(1)
		var op := _rebase_form("put"," "+tail,false,"")
		if op != "":
			return _bind_edit_pair(op,u.names[0].ids.keys()[0],"registered_destination",text,frame,tick,scene)
		return _hold("unresolved_destination")
	elif n == 1 and offered != "":
		if subject != "" and _cl_redirect.search(line) != null:
			reason = "revised_topic"
		elif ((_cl_precaution.search(line) != null or _cl_part.search(line) != null)
				and _v1_supported(u,offered,subject)):
			reason = "qualified_choice"
	elif n == 2 and a > 0 and _cl_corrected.search(line) != null:
		reason = "amended_reference"
	elif (n == 0 and a == 2 and subject != "" and u.verbs.size() == 2 and u.actions[0].ids.has(offered)
			and _cl_switch_op.search(line) != null):
		reason = "changed_operation"
	elif n == 0 and a == 1 and subject != "" and _cl_topic.search(line) != null:
		reason = "retained_topic"
	if reason != "":
		var verb: String = offered if a == 0 else u.actions[a-1].ids.keys()[0]
		var item: String = subject if n == 0 else u.names[n-1].ids.keys()[0]
		return _bind_edit_pair(verb,item,reason,text,frame,tick,scene)
	return _complement(u,text,frame,tick,offered,scene)


func _resolve_split(start: String, middle: String, tail: String) -> String:
	var op := ""
	var qualifier := ""
	var whole := false
	var predicate := start+" "+middle
	var pronominal := start+" it "+middle
	for row: Array in _vocabulary:
		if row[0] != Language.VERB:
			continue
		var term: String = row[1]
		var exact := term == predicate+tail or term == pronominal+tail
		if start == "get":
			exact = (exact or (middle in ["some","a","an"] and tail != "" and term == "give it "+middle+tail)
					or (middle == "awake" and tail == "" and term == "awaken"))
		if exact or term == predicate or term == pronominal:
			if (op != "" and op != row[2]) or _tone_stop.search(term) != null:
				return ""
			op = row[2]
			whole = whole or exact
		if tail != "" and term.ends_with(tail):
			if qualifier != "" and qualifier != row[2]:
				return ""
			qualifier = row[2]
	return op if whole or qualifier == op else ""


func _scoped_axis(axis: int, op: String, kind: String, text: String, frame: Dictionary,
		tick: int, scene: Dictionary) -> Dictionary:
	if op == "" or _missing_scene(text,frame,scene):
		return _hold("missing_selection")
	var hit := _live.ask(QUERIES[axis],frame,tick,op)
	if hit.route != "preview" or hit.verb != op or hit.reason != REASONS[axis]:
		return _hold("unresolved_direction")
	if kind != "":
		var verified := false
		for item: Dictionary in frame.items:
			if item.id != hit.target:
				continue
			for term: String in _visible_terms(item,_live._known_words):
				if term == kind or term.ends_with(" "+kind):
					verified = true
					break
		if not verified:
			return _hold("unverified_category")
	hit.reason = "qualified_direction"
	return hit


func _complement(u: Dictionary, text: String, frame: Dictionary, tick: int,
		offered: String, scene: Dictionary) -> Dictionary:
	var n: int = u.names.size()
	var a: int = u.actions.size()
	var line: String = u.line
	if n == 1 and a <= 1:
		if a == 1:
			var span: Dictionary = u.actions[0]
			line = line.substr(0,span.position)+span.term+line.substr(span.position+1)
		var split := _cl_split.search(line)
		var op := ""
		if split != null:
			op = _resolve_split(split.get_string(1),split.get_string(2),split.get_string(3))
		else:
			var joined := _cl_join.search(line)
			if joined == null:
				return {}
			var term := joined.get_string(1)+joined.get_string(2)
			for row: Array in _vocabulary:
				if row[1] != term:
					continue
				if row[0] != Language.VERB or (op != "" and op != row[2]) or _tone_stop.search(term) != null:
					return _hold("conflicting_expression")
				op = row[2]
		if op != "" and (a == 0 or u.verbs.has(op)):
			return _bind_edit_pair(op,u.names[0].ids.keys()[0],"separated_expression",text,frame,tick,scene)
	if n != 0 or a > 1 or (a == 0 and offered == ""):
		return {}
	var verb: String = offered if a == 0 else u.actions[0].ids.keys()[0]
	if a > 0:
		var kind := _cl_op_axis.search(line)
		if kind != null:
			return _scoped_axis(6,verb,kind.get_string(1),text,frame,tick,scene)
	else:
		if _cl_point_axis.search(line) != null:
			return _scoped_axis(6,verb,"",text,frame,tick,scene)
		var side := _cl_side_axis.search(line)
		if side != null:
			return _scoped_axis(0 if side.get_string(1) == "left" else 1,verb,"",text,frame,tick,scene)
	var relative := _cl_direct_axis.search(line)
	if relative == null:
		return {}
	var first := relative.get_string(1)
	if first != "" and first != Language.VERB and first not in ["找","选","挑"]:
		if a != 0 or "别不莫勿甭等停取消禁没未".contains(first):
			return {}
		var found := false
		for row: Array in _vocabulary:
			if row[1].begins_with(first):
				if row[0] != Language.VERB or row[2] != offered:
					return {}
				found = true
		if not found:
			return {}
	var direction := (2 if relative.get_string(2) == "你" else 4) + (0 if relative.get_string(3) == "近" else 1)
	return _scoped_axis(direction,verb,"",text,frame,tick,scene)
