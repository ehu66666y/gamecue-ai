const OUTCOME_ALIASES := # ALIASES

# Resolve by independent public aliases. An operation ID carries no meaning.
func _outcome_owner(pair: int) -> String:
	var owner := ""
	var found := 0
	for row: Array in _vocabulary:
		var bit: int = OUTCOME_ALIASES.get(row[1],0)
		if (bit & pair) == 0:
			continue
		if row[0] != Language.VERB or (owner != "" and row[2] != owner):
			return ""
		owner = row[2]
		found |= bit
	if found != pair:
		return ""
	for row: Array in _vocabulary:
		if row[0] == Language.VERB and row[2] == owner and (int(OUTCOME_ALIASES.get(row[1],0)) & ~pair) != 0:
			return ""
	return owner


func _outcome_request(u: Dictionary, text: String, frame: Dictionary, tick: int,
		reply: Dictionary, scene: Dictionary, waiting: bool) -> Dictionary:
	if (u.collision or u.get("invalid_role",false) or u.targets.size() != 1
			or u.names.is_empty() or u.names.size() > 2 or u.actions.size() > 1
			or reply.reason in ["condition_unverified","pending_authorization","not_available",
				"unavailable","missing_selection","alias_collision"]):
		return {}
	for noun: Dictionary in u.names:
		if _tone_stop.search(noun.term) != null:
			return {}
	var line: String = u.line
	var pair: int
	if not u.actions.is_empty():
		if (waiting or u.verbs.size() != 1 or _cl_outcome_oppose.search(line) == null
				or _outcome_owner($alone) != u.verbs.keys()[0]):
			return {}
		pair = $quiet
	elif _cl_outcome_duration.search(line) != null:
		pair = $cycle
	elif waiting:
		return {}
	elif _cl_outcome_cycle.search(line) != null:
		pair = $cycle
	elif _cl_outcome_back.search(line) != null:
		pair = $back
	elif _cl_outcome_quiet.search(line) != null:
		pair = $quiet
	elif _cl_outcome_alone.search(line) != null:
		pair = $alone
	else:
		return {}
	var verb := _outcome_owner(pair)
	if verb == "":
		return _hold("uncertain_capability") if reply.route == "preview" else {}
	var target: String = u.targets.keys()[0]
	if reply.route == "preview":
		return reply if reply.verb == verb and reply.target == target else _hold("conflicting_operation")
	return _bind_edit_pair(verb,target,"requested_outcome",text,frame,tick,scene)
