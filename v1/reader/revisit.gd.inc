func _revisit_preview(frame: Dictionary, tick: int, op: String, target: String) -> Dictionary:
	# Revalidate the exact pair in the matching topic. Never use a display
	# label as player speech or depend on it being unique in the room.
	if _live._language == null or _live._ledger == null or _live._in_callback:
		_current = _hold("choice_changed")
	else:
		var view := Live._view(frame, _live._prepared, Live.EMPTY, _live._known_words)
		_current = _live._issue({"verb":op, "target":target, "reason":"revisit_choice"}, view, tick)
	return current()
