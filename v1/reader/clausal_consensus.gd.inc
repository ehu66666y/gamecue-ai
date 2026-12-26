static func _v1_request_vote(scores: PackedFloat64Array) -> bool:
	return scores[0] >= maxf(scores[1], maxf(scores[2], scores[3])) + 0.20


func _v1_supported(u: Dictionary, offered: String, subject: String) -> bool:
	var phase := 2 if subject != "" else (1 if offered != "" else 0)
	var votes := 1 if _v1_request_vote(_intent_scores(u.line, phase, false)) else 0
	if _v1_request_vote(_act_head.scores(u.line, phase, false)):
		votes += 1
	if votes == 2:
		return true
	var prior := _head.scores(u.line, offered != "", true)
	if prior.size() < 10:
		return false
	if prior[0] >= _other(prior,0) + 0.20:
		votes += 1
	if prior[5] >= _other(prior,5) + 0.20:
		votes += 1
	return votes >= 2


func _v1_second_reading(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		subject: String, scene: Dictionary) -> Dictionary:
	var line: String = u.line
	var a: int = u.actions.size()
	var n: int = u.names.size()
	if (u.collision or n > 2 or a > 2 or line.length() > 112 or line.length() < 4
			or (line.length() > 56 and line.to_utf16_buffer().size() > 224)
			or (a == 0 and offered == "") or (n == 0 and a == 0 and line.length() < 6)):
		return {}
	var direct: bool = n > 0 and a > 0 and u.targets.size() == 1 and u.verbs.size() == 1 and _v1_direct.search(line) != null
	var select: bool = n == 1 and a == 0 and offered != "" and _v1_selection.search(line) != null
	var axis := n == 0 and a <= 1 and _v1_point.search(line) != null
	var amend := not direct and not select and not axis and (n > 0 or subject != "") and _v1_amend.search(line) != null
	if not direct and not select and not axis and not amend:
		return {}
	if (_v1_indirect.search(line) != null or _v1_danger.search(line) != null
			or _missing_scene(text,frame,scene) or not _v1_supported(u,offered,subject)):
		return {}
	var op: String = offered if a == 0 else u.actions[a-1].ids.keys()[0]
	if axis:
		var direction := _intent_direction(line)
		if direction < 0:
			return {}
		var fresh := _live.ask(QUERIES[direction], frame, tick, op)
		if fresh.route == "preview" and fresh.verb == op and fresh.reason == REASONS[direction]:
			fresh.reason = "scoped_direction"
			return fresh
		return _hold("unresolved_direction")
	var target: String = subject if n == 0 else u.names[n-1].ids.keys()[0]
	if amend and n > 0:
		if a == 1 and n == 2 and _v1_exclude_last.search(line) != null:
			target = u.names[0].ids.keys()[0]
		elif a > 0 and n == 1 and _v1_rejected_name.search(line) != null:
			return {}
	if target == "" or op == "":
		return {}
	var reason := "scoped_request" if direct else ("scoped_choice" if select else "scoped_revision")
	return _bind_edit_pair(op, target, reason, text, frame, tick, scene)
