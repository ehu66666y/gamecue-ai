# A class used as a replacement revokes the inherited subject. It is
# never affirmative evidence for choosing the only surviving member.
func _recognized_class(frame: Dictionary, kind: String, english: bool) -> bool:
	var suffix := " "+kind if english else kind
	var singular := kind.left(-1) if english and kind.length() > 3 and kind.ends_with("s") else kind
	for item: Dictionary in frame.items:
		for term: String in _visible_terms(item,_live._known_words):
			if (term == kind or term.ends_with(suffix) or
					(singular != kind and (term == singular or term.ends_with(" "+singular)))):
				return true
	return false


static func _head_known(words: Dictionary, noun: String, separator: String = " ") -> bool:
	for word: String in words:
		if word == noun or word.ends_with(separator+noun):
			return true
	return false


func _corrected_noun(frame: Dictionary, previous: String, kind: String, qualifier: String, prefix: String) -> String:
	var original := {}
	for item: Dictionary in frame.items:
		if item.id == previous:
			original = _visible_terms(item,_live._known_words)
			break
	if original.is_empty() or _glossary == null:
		return ""
	var relative := not qualifier.is_empty()
	var separator := "" if not relative and prefix != "" and prefix.unicode_at(0) >= 0x3400 else " "
	var head := kind+" with " if relative else prefix+separator
	if relative and not _head_known(original,kind):
		return ""
	var selected := ""
	var chosen := {}
	for item: Dictionary in frame.items:
		var terms := _visible_terms(item,_live._known_words)
		for term: String in terms:
			if not term.begins_with(head):
				continue
			var tail := term.substr(head.length())
			if relative:
				if tail not in [qualifier,"the "+qualifier,"a "+qualifier,"an "+qualifier]:
					continue
			elif tail == "" or not _head_known(original,tail,separator):
				continue
			if item.id == previous or (selected != "" and selected != item.id):
				return ""
			selected = item.id
			chosen = terms
	if selected == "":
		return ""
	if not relative:
		return selected if _glossary.confirms_prefix(head,chosen) else ""
	for article: String in ["","the ","a ","an "]:
		var full := head+article+qualifier
		if chosen.has(full) and _glossary.confirms_prefix(full,chosen):
			return selected
	return ""


func _reconsider(text: String, frame: Dictionary, tick: int, offered: String, _subject: String,
		reply: Dictionary, u: Dictionary, scene: Dictionary) -> Dictionary:
	var line: String = u.line
	var n: int = u.names.size()
	var a: int = u.actions.size()
	if n > 0 and a > 0 and _cl_past_zh.search(line) != null:
		return _hold("recalled_event","none")
	if a > 0 and _cl_postponement.search(line) != null:
		if n == 1 and a == 2 and not u.collision and u.verbs.size() == 2 and _cl_present_first.search(line) != null:
			if _glossary == null and reply.route != "preview":
				return _hold("deferred_action")
			return _bind_edit_pair(u.actions[0].ids.keys()[0],u.names[0].ids.keys()[0],"present_instruction",text,frame,tick,scene)
		if reply.route == "preview" and u.actions[-1].ids.has(reply.verb):
			return _hold("deferred_action")
	if n > 0 and line.contains("wrong ") and _cl_disavow.search(line) != null:
		var choice := _cl_disavow_choice.search(line)
		if (not u.collision and n == 1 and choice != null and a <= 1 and
				(a == 0 or choice.get_start(2) >= 0)):
			var op: String = offered if a == 0 else u.actions[0].ids.keys()[0]
			if op != "":
				var id := _corrected_noun(frame,u.names[0].ids.keys()[0],choice.get_string(1),choice.get_string(3),choice.get_string(4))
				if id != "":
					return _bind_edit_pair(op,id,"corrected_reference",text,frame,tick,scene)
		if (n == 1 and reply.route != "cancel") or (reply.route == "preview" and u.names[0].ids.has(reply.target)):
			return _hold("disavowed_reference")
	if n == 0:
		var group := _cl_new_class_zh.search(line)
		if group == null and offered != "":
			group = _cl_class_choice_zh.search(line)
		if group != null and _recognized_class(frame,group.get_string(1),false):
			return _hold("class_needs_member")
	if (n == 0 or (n == 1 and line.contains("one of "))) and line.contains(" "):
		var group := _cl_new_class_en.search(line)
		if group != null and _recognized_class(frame,group.get_string(1),true):
			return _hold("class_needs_member")
	return {}
