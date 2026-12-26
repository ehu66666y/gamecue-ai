func _read_roles(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		subject: String, reply: Dictionary, scene: Dictionary) -> Dictionary:
	var line: String = u.line
	var a: int = u.actions.size()
	var n: int = u.names.size()
	if _cl_keep_state.search(line) != null:
		return _hold("preserve_state","cancel")
	if n == 1 and a <= 1 and not u.collision and _cl_time_reference.search(line) != null:
		var now := _prepare_now(u,text,frame,tick,reply,scene)
		if not now.is_empty():
			return now
	if a == 0:
		if n == 1 and offered != "" and reply.route != "cancel" and _cl_topic_observation.search(line) != null:
			return _hold("topic_observation","none")
		return {}
	var purpose: bool = a == 2 and n == 1 and _cl_purpose_noun.search(line) != null
	if ((a == 1 and (_cl_wrong_voice.search(line) != null or _cl_other_shift.search(line) != null))
			or (a == 2 and _cl_outside_team.search(line) != null)):
		return _hold("another_actor","none")
	if (a == 1 and offered == "" and subject == ""
			and (_cl_speaker_plan.search(line) != null or _cl_own_work.search(line) != null)):
		return _hold("speaker_plan","none")
	if not purpose and _cl_later_task.search(line) != null and _cl_later_use.search(line) == null:
		if reply.route == "cancel" and (subject != "" or reply.reason != "deferred"):
			return reply
		return _hold("future_task","none")
	if (n > 0 and _cl_background_hint.search(line) != null
			and ((a == 1 and _cl_new_statement.search(line) != null)
			or (a == 2 and n == 2 and _cl_revision_context.search(line) != null))):
		var action: Dictionary = u.actions[a-1]
		var ref: Dictionary = u.names[n-1]
		if (action.ids.size() != 1 or ref.ids.size() != 1 or _tone_stop.search(action.term) != null
				or u.get("invalid_role",false) or reply.reason in ["pending_authorization",
				"condition_unverified","unavailable","not_available","missing_selection"]):
			return _hold("unclear_assignment")
		return _bind_edit_pair(action.ids.keys()[0],ref.ids.keys()[0],"new_instruction",text,frame,tick,scene)
	if a == 1 and n == 2 and _cl_joint_objects.search(line) != null:
		return reply if reply.route == "cancel" else _hold("multiple_targets")
	if a == 1 and (_cl_other_task.search(line) != null or
			(_cl_speaker_task.search(line) != null and _intent_service.search(text) == null)):
		return reply if reply.route == "cancel" else _hold("another_actor","none")

	# Use the operation and object from the same complete instruction.
	var index := 0 if purpose else -1
	if a == 2 and n == 2:
		if _cl_your_part_first.search(line) != null:
			index = 0
		elif _cl_your_part_last.search(line) != null or _cl_new_job.search(line) != null:
			index = 1
	elif a == 1 and ((n == 1 and _cl_your_part_only.search(line) != null) or
			(n == 2 and (_cl_other_untouched.search(line) != null or _cl_your_part_first.search(line) != null))):
		index = 0
	if index < 0:
		return {}
	if (u.collision or (n == 2 and u.targets.size() != 2) or reply.reason in [
			"condition_unverified","pending_authorization","unavailable","not_available","missing_selection"]):
		return _hold("unclear_assignment")
	for op: Dictionary in u.actions:
		if op.ids.size() != 1 or _tone_stop.search(op.term) != null:
			return _hold("unclear_assignment")
	for item: Dictionary in u.names:
		if item.ids.size() != 1:
			return _hold("unclear_assignment")
	var verb: String = u.actions[index].ids.keys()[0]
	var target: String = u.names[index].ids.keys()[0]
	if reply.route == "preview" and reply.verb == verb and reply.target == target:
		return reply
	return _bind_edit_pair(verb,target,"assigned_action",text,frame,tick,scene)


func _prepare_now(u: Dictionary, text: String, frame: Dictionary, tick: int, reply: Dictionary,
		scene: Dictionary) -> Dictionary:
	if reply.reason in ["pending_authorization","condition_unverified","not_available","unavailable","missing_selection"]:
		return {}
	var op := ""
	if u.actions.size() == 1 and _cl_prepare_now.search(u.line) != null:
		if _tone_stop.search(u.actions[0].term) != null:
			return _hold("unverified_expression")
		op = u.actions[0].ids.keys()[0]
	else:
		var pair := _cl_prepare_particle.search(u.line)
		if pair == null:
			return {}
		var root: String = pair.get_string(1) if u.actions.is_empty() else u.actions[0].term
		var key := root + " " + pair.get_string(2)
		for row: Array in _vocabulary:
			if row[1] != key:
				continue
			if row[0] != Language.VERB or _tone_stop.search(key) != null or (op != "" and row[2] != op):
				return _hold("unresolved_particle")
			op = row[2]
		if op == "":
			return _hold("unresolved_particle")
	return _bind_edit_pair(op,u.names[0].ids.keys()[0],"prepare_now",text,frame,tick,scene)
