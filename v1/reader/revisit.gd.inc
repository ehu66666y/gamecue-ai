func _revisit_preview(frame: Dictionary, tick: int, op: String, target: String) -> Dictionary:
	for item: Dictionary in frame.items:
		if item.id != target or not item.verbs.has(op):
			continue
		var fresh := _live.ask(item.label, frame, tick, op)
		if fresh.route == "preview" and fresh.verb == op and fresh.target == target:
			fresh.reason = "revisit_choice"
			_current = fresh
			return current()
		if fresh.route == "stale" or fresh.reason == "timeout":
			_current = fresh
			return current()
		break
	_current = _hold("choice_changed")
	return current()
