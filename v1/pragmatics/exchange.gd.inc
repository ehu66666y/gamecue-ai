static func _unqualified(found: RegExMatch) -> bool:
	if found == null:
		return false
	for i in range(1,found.get_group_count()+1):
		if found.get_start(i) >= 0 and _cl_unsafe_aside.search(found.get_string(i)) != null:
			return false
	return true


func _placement_verb(offered: String) -> bool:
	for row: Array in _vocabulary:
		if row[0] == Language.VERB and row[2] == offered and _cl_attached_action.search(row[1]) != null:
			return true
	return false


func _exchange(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		subject: String, reply: Dictionary, scene: Dictionary) -> Dictionary:
	if reply.route == "preview" or text.length() > 128 or (text.length() > 64 and text.to_utf16_buffer().size() > 256):
		return {}
	var n: int = u.names.size()
	var a: int = u.actions.size()
	var line: String = u.line
	if n <= 1 and a <= 1 and _cl_observed_habit.search(line) != null:
		return _hold("background_event","none")
	if (offered != "" or a > 0) and _cl_ambivalent.search(line) != null:
		return _hold("unresolved_qualifier")
	if (u.collision or n > 2 or a > 2 or reply.reason in ["condition_unverified", "pending_authorization",
			"unavailable", "not_available", "unseen_landmark", "missing_selection", "group_withdrawal",
			"withdrawn_tail", "closing_withdrawal", "final_withdrawal", "last_sentence"]):
		return {}
	var target := ""
	var verb := ""
	if a == 0 and offered != "":
		if n == 1:
			if (_cl_replace_name.search(line) == null and
					not (_unqualified(_cl_spoken_selection.search(line)) and _v1_supported(u,offered,subject)) and
					not (subject != "" and _unqualified(_cl_possessive_switch.search(line)) and
					_placement_verb(offered))):
				return {}
			target = u.names[0].ids.keys()[0]
		elif n == 2 and u.targets.size() == 2 and _cl_rejected_name.search(line) != null:
			target = u.names[1].ids.keys()[0]
		elif n == 0 and subject != "":
			var hint := _cl_prefix_name_en.search(line)
			if hint == null:
				hint = _cl_prefix_name_zh.search(line)
			if not _unqualified(hint):
				return {}
			target = _corrected_noun(frame,subject,"","",hint.get_string(1))
			if target == "":
				return _hold("unresolved_alternative")
		verb = offered
	elif a == 1 and n == 1 and _unqualified(_cl_explicit_instruction.search(line)):
		target = u.names[0].ids.keys()[0]
		verb = u.actions[0].ids.keys()[0]
	elif (a == 2 and n == 1 and ((u.verbs.size() == 2 and _cl_contrast_operation.search(line) != null)
			or (u.verbs.size() == 1 and _cl_preparatory_tool.search(line) != null))):
		target = u.names[0].ids.keys()[0]
		verb = u.actions[1].ids.keys()[0]
	elif (n == 0 and a > 0 and subject != "" and offered != "" and
			(a == 1 or u.actions[0].ids.has(offered)) and _unqualified(_cl_renewed_request.search(line))):
		target = subject
		verb = u.actions[a-1].ids.keys()[0]
	if target == "" or verb == "":
		return {}
	for action: Dictionary in u.actions:
		if _tone_stop.search(action.term) != null:
			return _hold("unverified_expression")
	return _bind_edit_pair(verb,target,"conversational_repair",text,frame,tick,scene)
