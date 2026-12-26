func _read_slots(u: Dictionary, text: String, frame: Dictionary, tick: int, scene: Dictionary) -> Dictionary:
	var sentence: String = u.line
	if u.actions.size() == 1 and _cl_invitation.search(sentence) != null:
		return _bind_edit_pair(u.actions[0].ids.keys()[0],u.names[0].ids.keys()[0],"nominal_request",text,frame,tick,scene)
	if _cl_valence.search(text) == null:
		return {}
	for i in range(u.actions.size()-1,-1,-1):
		var hit: Dictionary = u.actions[i]
		sentence = sentence.left(hit.position)+hit.term+sentence.substr(hit.position+1)
	var slot: RegExMatch
	var stems: Array
# GENERATED
	else:
		return {}
	if _cl_valence_block.search(sentence) != null:
		return _hold("qualified_slot")
	var phrase := slot.get_string(1)
	var forms := {}
	for stem: String in stems:
		forms[stem.replace("%",phrase)] = true
	var op := ""
	for row: Array in _vocabulary:
		if not forms.has(row[1]):
			continue
		if row[0] != Language.VERB or (op != "" and row[2] != op) or _tone_stop.search(row[1]) != null:
			return _hold("conflicting_slot")
		op = row[2]
	if op == "":
		return {}
	for registered: String in u.verbs:
		if registered != op:
			return _hold("conflicting_slot")
	return _bind_edit_pair(op,u.names[0].ids.keys()[0],"reordered_request",text,frame,tick,scene)
