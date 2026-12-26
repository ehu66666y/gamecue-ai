# Fast path only for a complete, already-authorized first read.
static func _v1_closed_form(shown: Dictionary, u: Dictionary, offered: String, subject: String) -> bool:
	if u.is_empty() or u.collision or u.line.length() > 96 or not shown.can_confirm:
		return false
	var a: int = u.actions.size()
	var n: int = u.names.size()
	if (a > 2 or n > 2 or (a == 0 and n == 0) or (u.line.length() > 48 and u.line.to_utf16_buffer().size() > 192)
			or (offered != shown.verb if a == 0 else not u.actions[a-1].ids.has(shown.verb))
			or (subject != shown.target if n == 0 else not u.names[n-1].ids.has(shown.target))):
		return false
	if a > 1 or n > 1:
		return _v1_correction.search(u.line) != null or _cl_correction_end.search(u.line) != null
	if a == 0:
		return _v1_choice.search(u.line) != null
	if n == 0:
		return _v1_pronoun.search(u.line) != null
	return _v1_simple.search(u.line) != null
