extends Node
var ids := []
var revoke: Callable


func search(request: Dictionary, _cap: String) -> Dictionary:
	ids = request.entries.map(func(row): return row.id)
	await get_tree().process_frame
	if request.input=="revoke":
		revoke.call()
	return {"source":"model","matches":["rain"],"reason":"ok"}
