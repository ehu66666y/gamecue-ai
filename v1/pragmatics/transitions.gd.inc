# Only a pending selection on the same live topic can supply an operand.
func _change_choice(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		subject: String, reply: Dictionary, scene: Dictionary) -> Dictionary:
	var line: String = u.line
	var a: int = u.actions.size()
	var n: int = u.names.size()
	if u.get("invalid_role",false) or reply.reason in ["condition_unverified","pending_authorization",
			"not_available","unavailable","missing_selection"]:
		return {}
	if a == 0 and n == 0 and _cl_keep_choice.search(line) != null:
		return _revisit_preview(frame,tick,offered,subject)
	if a == 0 and n <= 1 and _cl_other_choice.search(line) != null:
		var other := ""
		var has_previous := false
		for item: Dictionary in frame.items:
			if n == 1 and not u.names[0].ids.has(item.id):
				continue
			if item.id == subject:
				has_previous = true
			elif other != "":
				return _hold("which_object")
			else:
				other = item.id
		if not has_previous or other == "":
			return _hold("which_object")
		return _bind_edit_pair(offered,other,"other_member",text,frame,tick,scene)
	if u.collision or a > 2 or n > 1:
		return {}
	if a <= 1 and n == 1 and _cl_replace_after_reason.search(line) != null:
		if a == 1 and (not u.actions[0].ids.has(offered) or _tone_stop.search(u.actions[0].term) != null):
			return _hold("unclear_assignment")
		return _bind_edit_pair(offered,u.names[0].ids.keys()[0],"change_object",text,frame,tick,scene)
	if n == 0 and a > 0 and _cl_reassign_after_reason.search(line) != null:
		if a > 1 and not u.actions[0].ids.has(offered):
			return _hold("unclear_assignment")
		for op: Dictionary in u.actions:
			if _tone_stop.search(op.term) != null:
				return _hold("unclear_assignment")
		return _bind_edit_pair(u.actions[a-1].ids.keys()[0],subject,"change_operation",text,frame,tick,scene)
	return {}


func _after_quote(u: Dictionary, text: String, frame: Dictionary, tick: int, reply: Dictionary,
		scene: Dictionary) -> Dictionary:
	if _cl_quote_cancel.search(u.line) != null:
		return _hold("closing_withdrawal","cancel")
	if (u.actions.is_empty() or u.names.is_empty() or u.collision or reply.reason in [
			"condition_unverified","pending_authorization","not_available","unavailable","missing_selection"]
			or _cl_post_quote.search(u.line) == null):
		return {}
	var action: Dictionary = u.actions[-1]
	var item: Dictionary = u.names[-1]
	if _tone_stop.search(action.term) != null:
		return _hold("unverified_expression")
	return _bind_edit_pair(action.ids.keys()[0],item.ids.keys()[0],"after_quotation",text,frame,tick,scene)
