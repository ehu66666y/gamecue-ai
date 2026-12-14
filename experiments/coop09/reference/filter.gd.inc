const Glossary := preload("speech_glossary.gd")
var _glossary: Glossary


func set_glossary(book: Glossary) -> void:
	invalidate()
	_glossary = book


func ask(text: String, frame: Dictionary, tick: int, offered_verb: String = "") -> Dictionary:
	var shown := _inspect(text, frame, tick, offered_verb)
	if shown.route not in ["preview","none","clarify"] or shown.reason in ["invalid","timeout","alias_collision"] or \
			text.strip_edges().is_empty() or text.length() > 256:
		return shown
	var folded := Language._normalize(text)
	if _head.has("EndTurn",folded) and not _head.has("NoOrder",folded) and \
			(shown.route != "preview" or _head.has("Terminal",folded)):
		_current = _hold("interruption","cancel")
	elif shown.route == "preview":
		if _head.has("StateOnly",folded) and not _head.has("ExplicitAsk",folded):
			_current = _hold("state","none")
		elif _glossary != null and _glossary.missing(text,frame):
			_current = _hold("check_reference")
	return current()
