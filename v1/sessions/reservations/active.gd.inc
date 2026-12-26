func _owns(token: String) -> bool:
	if _snapshot.is_empty() or _ledger._epoch != _epoch or token != _current.get("token"):
		return false
	var row := _ledger._get_row(_snapshot.actor, token)
	return row.get("state") in ["preview", "running"]


func _limit_preview(token: String, until: int) -> bool:
	if _in_callback or _snapshot.is_empty() or _ledger._epoch != _epoch or token != _current.get("token"):
		return false
	var row := _ledger._get_row(_snapshot.actor, token)
	if row.get("state") != "preview" or until <= _ledger._now:
		return false
	row.frame.expires = mini(row.frame.expires, until)
	return true