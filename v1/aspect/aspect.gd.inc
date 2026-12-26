const ASPECT_BRANCHES := # POSITIONS


static func _aspect_forms(word: String) -> Array[String]:
	var forms: Array[String] = [word]
	var counted := _aspect_measure.search(word)
	if counted != null:
		var head := counted.get_string(1)
		var tail := counted.get_string(2)
		if tail != "" or word == head + "一下" or word == head + "一次" or word == head + "一遍":
			forms.append(head + tail)
		if word == head + "一个" + tail:
			forms.append(head + "个" + tail)
		if word == head + "下" + tail:
			forms.append(head + "一下" + tail)
		if head.length() == 1 and word == head + "一下":
			forms.append(head + "一" + head)
			forms.append(head + head)
	var short_form := _aspect_contract.search(word)
	if short_form != null:
		forms.append(word.insert(1, "一"))
	if counted == null and word.length() >= 2 and word.length() <= 7:
		forms.append(word.insert(1, "个"))
		forms.append(word.insert(1, "一下"))
	var repeated := _aspect_repeat.search(word)
	if repeated != null:
		var head := repeated.get_string(1)
		var tail := repeated.get_string(2)
		forms.append(head + tail)
		forms.append(head + "一下" + tail)
		forms.append(head + "一" + head + tail)
		forms.append(head + head + tail)
	if word.length() == 4 and word.left(2) == word.substr(2):
		forms.append(word.left(2))
	if word.length() >= 3 and word.ends_with("点"):
		forms.append(word.left(-1))
	var nominal := _aspect_nominal.search(word)
	if nominal != null:
		forms.append(nominal.get_string(1))
	return forms


func _aspect_action(word: String, u: Dictionary) -> Variant:
	var op := ""
	for form: String in _aspect_forms(word):
		var id := ""
		if form.length() == 1:
			for hit: Dictionary in u.actions:
				if hit.term == form:
					id = hit.ids.keys()[0]
					break
			if id == "":
				continue
		elif not _pv_index.has("c"+form):
			continue
		elif _pv_ambiguous(form):
			return null
		else:
			id = _pv_key("c"+form)
		var nouns := {}
		_glossary.mark_absent(form,nouns)
		if (id == "" or (op != "" and op != id) or (nouns.has(0) and nouns[0].term == form)
				or (not u.verbs.is_empty() and not u.verbs.has(id))):
			return null
		for i in range(_vocabulary.size()-1, -1, -1):
			if _vocabulary[i][0] != Language.ADDRESS:
				break
			if _vocabulary[i][1] == form:
				return null
		op = id
	return op


func _read_aspect(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		subject: String, reply: Dictionary, scene: Dictionary) -> Dictionary:
	var n: int = u.names.size()
	if (_glossary == null or u.collision or n > 2 or
			u.verbs.size() > 1 or u.actions.size() > 2 or text.length() > 96 or text.contains(" ") or
			(n == 0 and (subject == "" or offered == "" or not u.line.contains("它")))):
		return {}
	if reply.reason in ["final_withdrawal", "withdrawn_tail", "last_sentence", "group_withdrawal",
			"closing_withdrawal", "pending_authorization", "unavailable", "not_available",
			"unseen_landmark", "missing_selection", "condition_unverified", "alias_collision"]:
		return {}

	var line := text
	if u.line.begins_with(Language.ADDRESS):
		var width := 0
		for row: Array in _vocabulary:
			if row[0] == Language.ADDRESS and row[1].length() > width and line.begins_with(row[1]):
				width = row[1].length()
		if width == 0:
			return {}
		line = Language.ADDRESS + line.substr(width)
	var start := 0
	for i in maxi(1,n):
		var term: String = "它" if n == 0 else u.names[i].term
		var at := line.find(term)
		if at < start or at != line.rfind(term):
			return {}
		line = line.left(at) + Language.NOUN + line.substr(at + term.length())
		start = at + 1
	var indirect := _aspect_indirect.search(line)
	var parsed := _aspect_clause.search(indirect.get_string(1) if indirect != null else line)
	if parsed == null:
		return {}
	for branch: Array in ASPECT_BRANCHES:
		if parsed.get_start(branch[0]) < 0:
			continue
		var kind: String = branch[2]
		if ((n == 2) != (kind == "repair") or (n == 2 and u.targets.size() != 2)
				or (kind == "switch" and subject == "") or (kind == "restart" and n != 0)
				or (kind == "caution" and (n != 1 or u.actions.size() != 1))
				or (reply.route == "cancel" and not (((kind in ["restart", "edit"] or
					(kind == "reason" and u.actions.size() == 1)) and reply.reason == "withdrawn")
					or (kind == "caution" and reply.reason == "negated_request")))):
			return {}
		var word := parsed.get_string(branch[0])
		if branch[1] != 0:
			word += parsed.get_string(branch[1])
		if kind == "causative":
			word = "让它" + word
		if _aspect_risk.search(word) != null:
			return {}
		var op: Variant = _aspect_action(word,u)
		if op == null:
			return {} if reply.route == "cancel" else _hold("conflicting_expression")
		if op == "":
			return {}
		if indirect != null:
			return _hold("indirect_predicate","none")
		if kind == "question":
			return _hold("unconfirmed_question")
		if subject == "" and offered != "" and offered != op:
			return _hold("unresolved_operation") if kind == "named" and _pv_key("c"+word) == "" else {}
		if reply.route == "preview":
			return {}
		var id: String = subject if n == 0 else u.names[-1].ids.keys()[0]
		return _bind_edit_pair(op,id,"registered_predicate",text,frame,tick,scene)
	return {}
