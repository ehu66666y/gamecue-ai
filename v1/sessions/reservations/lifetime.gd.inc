# Do not make public operations reentrant. A different stream can still
# request Stop during a guard or effect. Only retire its original ticket.
var _withdrawals := {}


func _release_owned(actor: String, token: String) -> void:
	if _inside:
		_withdrawals[token] = actor
	else:
		cancel(actor, token, _now)


func _leave_callback() -> void:
	_inside = false
	for token: String in _withdrawals:
		var row := _get_row(_withdrawals[token], token)
		if not row.is_empty():
			_end(row, "cancelled", "cancelled")
	_withdrawals.clear()