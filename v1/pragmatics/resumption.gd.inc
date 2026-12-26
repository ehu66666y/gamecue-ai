# Only the carried operand comes from the pending dialogue. All new
# references and operations are checked against the current frame.
func _resume_request(u: Dictionary, text: String, frame: Dictionary, tick: int,
		offered: String, subject: String, reply: Dictionary, scene: Dictionary) -> Dictionary:
	if (_glossary == null or u.collision or u.get("invalid_role",false)
			or reply.reason in ["condition_unverified","pending_authorization","not_available",
				"unavailable","missing_selection","alias_collision"]):
		return {}
	var n: int = u.names.size()
	var a: int = u.actions.size()
	var live_pair := offered != "" and subject != ""
	if n > 1 or a > 2 or (n == 0 and not live_pair):
		return {}
	var line: String = u.line
	if n == 0 and a == 2:
		var old: int
		if _cl_operator_shift.search(line) != null:
			old = 0
		elif _cl_defer_prior_operator.search(line) != null:
			old = 1
		else:
			return {}
		if (u.verbs.size() != 2 or not u.actions[old].ids.has(offered)
				or _tone_stop.search(u.actions[0].term) != null or _tone_stop.search(u.actions[1].term) != null):
			return _hold("conflicting_revision")
		return _bind_edit_pair(u.actions[1-old].ids.keys()[0],subject,"replace_operator",text,frame,tick,scene)
	if n == 0 and a == 1 and _cl_state_revision.search(line) != null:
		if u.verbs.has(offered) or _tone_stop.search(u.actions[0].term) != null:
			return _hold("conflicting_revision")
		return _bind_edit_pair(u.verbs.keys()[0],subject,"updated_request",text,frame,tick,scene)
	if a == 0:
		if n == 1 and live_pair:
			var repeat_request := _cl_unit_reuse.search(line)
			if repeat_request != null:
				var unit := repeat_request.get_string(1)
				for row: Array in _vocabulary:
					if row[0] == Language.VERB and row[2] == offered and row[1].contains(unit):
						return _bind_edit_pair(offered,u.targets.keys()[0],"continued_unit",text,frame,tick,scene)
				return _hold("unverified_unit")
		var parts := _cl_split_han.search(line)
		if parts == null:
			return {}
		var item: String = subject if n == 0 else u.targets.keys()[0]
		var kind := parts.get_string(1)
		if kind != "":
			var seen := false
			for candidate: Dictionary in frame.items:
				if candidate.id == item:
					for term: String in _visible_terms(candidate,_live._known_words):
						if term.ends_with(kind):
							seen = true
							break
					break
			if not seen:
				return _hold("unverified_category")
		var action := parts.get_string(2) + parts.get_string(3)
		if _tone_stop.search(action) != null:
			return {}
		var id := ""
		for row: Array in _vocabulary:
			if row[1] != action:
				continue
			if row[0] != Language.VERB or (id != "" and id != row[2]):
				return _hold("ambiguous_action")
			id = row[2]
		if id == "":
			return {}
		return _bind_edit_pair(id,item,"interrupted_action",text,frame,tick,scene)
	if a != 1 or n != 1 or _tone_stop.search(u.actions[0].term) != null:
		return {}
	var verb: String = u.verbs.keys()[0]
	var excluded := _cl_forbid_other.search(line)
	if excluded != null:
		var fragment := excluded.get_string(3)
		var deny := excluded.get_string(1) + excluded.get_string(2) + excluded.get_string(4)
		if _cl_global_veto.search(deny) != null or (fragment != "" and not fragment.begins_with(deny)):
			return _hold("contradictory_request","cancel")
		var supported := fragment == ""
		for row: Array in _vocabulary:
			if row[0] != Language.VERB:
				continue
			if row[2] == verb and (row[1].begins_with(deny) or deny.contains(row[1])):
				return _hold("contradictory_request","cancel")
			if not supported and row[1].begins_with(fragment):
				supported = true
		if not supported:
			return _hold("contradictory_request","cancel")
		return _bind_edit_pair(verb,u.targets.keys()[0],"alternative_action",text,frame,tick,scene)
	var mode := _cl_prescribed_mode.search(line)
	if mode == null:
		return {}
	var suffix: String = " " + mode.get_string(1) + " " + u.actions[0].term
	var matches_mode := false
	for row: Array in _vocabulary:
		if not row[1].ends_with(suffix):
			continue
		if row[0] != Language.VERB or row[2] != verb:
			return _hold("ambiguous_mode")
		matches_mode = true
	if not matches_mode:
		return {}
	return _bind_edit_pair(verb,u.targets.keys()[0],"registered_mode",text,frame,tick,scene)
