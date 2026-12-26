# EXPRESSIONS
const FORM_ROOTS := {
# IRREGULAR
}


func _form_literal(ids: Dictionary, candidate: String) -> void:
	if _pv_index.has("l"+candidate):
		_pv_vote(ids,"e"+_pv_key("l"+candidate))


# The grammar licenses a single spelling change. Only a complete registered
# phrase can vote, and conflicting owners (including empty owners) veto it.
func _form_owner(word: String, tail: String, part: String, ending: int, fragment := false) -> String:
	var roots: Array[String] = []
	if ending == 0:
		roots.append(word)
	elif ending == 2 and FORM_ROOTS.has(word):
		roots.append(FORM_ROOTS[word])
	else:
		var stem := word.left(word.length()-ending)
		var i := stem.length()-1
		roots.append(stem)
		roots.append(stem+"e")
		if i > 1 and stem[i] == stem[i-1]:
			roots.append(stem.left(i))
		if ending == 2 and stem[i] == "i":
			roots.append(stem.left(i)+"y")
		if ending == 3 and stem[i] == "y":
			roots.append(stem.left(i)+"ie")
	var ids := {}
	for root: String in roots:
		var term := root+tail
		if _tone_stop.search(term) != null or _form_restricted.search(term) != null:
			continue
		if fragment:
			_pv_vote(ids,"w"+root)
			continue
		_form_literal(ids,term)
		if tail != "":
			_form_literal(ids,root+" it"+tail)
		var purpose := tail.find(" to ")
		if purpose > 0 and tail.find(" ",1) == purpose:
			var left := root+tail.left(purpose)
			var right := root+tail.substr(purpose)
			if _pv_index.has("l"+left) and _pv_index.has("l"+right):
				_form_literal(ids,left)
				_form_literal(ids,right)
		if part != "":
			_form_literal(ids,root+" "+part+tail)
			_form_literal(ids,root+" the "+part+tail)
	if ids.size() != 1:
		return ""
	var id: String = ids.keys()[0]
	return id if part == "" or _pv_key("w"+part) == id else ""


func _read_action_form(u: Dictionary, text: String, frame: Dictionary, tick: int, offered: String,
		reply: Dictionary, scene: Dictionary) -> Dictionary:
	var line: String = u.line
	if reply.reason in ["pending_authorization","condition_unverified","final_withdrawal","withdrawn_tail",
			"last_sentence","group_withdrawal","closing_withdrawal","missing_selection","unavailable","not_available"]:
		return {}
	var progressive := line.contains("ing ")
	var passive := (line.contains("get ") or line.contains("have ") or line.contains("need ")
			or line.contains("want ") or line.contains("like "))
	var split: bool = (not u.names.is_empty() and u.names[0].position+3 < line.length()
			and line[u.names[0].position+1] == " ")
	var carried: bool = reply.route == "preview" and offered != "" and offered == reply.verb
	var compound: bool = reply.route == "preview" and u.actions.size() == 1 and u.actions[0].term.contains(" ")
	if not progressive and not passive and not split and not carried and not compound:
		return {}
	if (reply.route == "preview" and not u.names.is_empty() and (_form_unresolved.search(line) != null
			or ((carried or progressive or passive) and _form_paused.search(line) != null))):
		return _hold("unresolved_action_form")
	if not progressive and not passive and not split:
		return {}
	if u.names.size() != 1 or u.collision or u.names[0].ids.size() != 1:
		if carried and _form_introduced.search(line) != null:
			return _hold("unresolved_action_form")
		return {}
	var words := _guard15_words(line,u,0)
	if reply.route != "cancel" and words.find(" ") > 0:
		var topic := _form_topic.search(words)
		if topic != null and _form_restricted.search(words) == null:
			var direct := _form_owner(topic.get_string(1),topic.get_string(2),"",0)
			if direct == "" or u.verbs.size() > 1 or (u.verbs.size() == 1 and not u.verbs.has(direct)):
				return _hold("unresolved_topic_form")
			return _bind_edit_pair(direct,u.names[0].ids.keys()[0],"topic_action_form",text,frame,tick,scene)
	var word := ""
	var part := ""
	var tail := ""
	var dismissed := ""
	var ending := 0
	var edit := false
	if passive:
		var recognized := _form_passive.search(words)
		if recognized != null:
			dismissed = recognized.get_string(1)
			part = recognized.get_string(2)
			word = recognized.get_string(3)
			tail = recognized.get_string(4)
			ending = 2
			if dismissed != "":
				if offered == "" or recognized.get_start(5) < 0 or _form_owner(dismissed,"","",3) != offered:
					return _hold("unverified_withdrawal","cancel")
				edit = true
	if word == "" and progressive:
		var recognized := _form_gerund.search(words)
		if recognized != null:
			edit = recognized.get_start(1) >= 0
			word = recognized.get_string(2)
			tail = recognized.get_string(3)+recognized.get_string(4)
			ending = 3
	if word == "" and split and (reply.route != "preview" or (carried and u.actions.is_empty())):
		var recognized := _form_split.search(words)
		if recognized != null and recognized.get_start(2) >= 0:
			word = recognized.get_string(1)
			tail = recognized.get_string(2)
	if word == "" or _form_restricted.search(words) != null or (reply.route == "cancel" and not edit):
		if carried and _form_introduced.search(words) != null:
			return _hold("unresolved_action_form")
		return {}
	var op := _form_owner(word,tail,part,ending)
	var nested: bool = (u.actions.size() == 1 and u.actions[0].position > u.names[0].position
			and tail.ends_with(" to "+u.actions[0].term))
	if (op == "" or u.verbs.size() > 1 or (u.verbs.size() == 1 and not u.verbs.has(op) and not nested)
			or (dismissed != "" and op == offered)):
		if dismissed != "":
			return _hold("unverified_withdrawal","cancel")
		if ending == 0:
			if carried and word != "get" and word != "have" and _pv_index.has("w"+word):
				return _hold("unresolved_action_form")
			return {}
		if (reply.route == "cancel" or (part != "" and offered == "" and u.actions.size() == 1
				and u.actions[0].term == word) or (tail == "" and part == "" and offered != ""
				and _form_owner(word,"","",ending,true) == offered)):
			return {}
		return _hold("unresolved_action_form")
	var target: String = u.names[0].ids.keys()[0]
	if reply.route == "preview" and reply.verb == op and reply.target == target:
		return reply
	return _bind_edit_pair(op,target,"registered_action_form",text,frame,tick,scene)
