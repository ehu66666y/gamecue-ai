extends RefCounted
## Optional, stateless local classification. Run jobs on a worker, deliver on the main thread.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const NATIVE := "GameCueNative"
var _worker := Thread.new()
var _expires := 0
var _discard := false


static func score(prompt: String, text: String, ids: Array, budget_ms: int, cached := true) -> Dictionary:
	if not ClassDB.class_exists(NATIVE) or not Rules.plain(text, 256) or not Rules.plain(prompt, 2048) or ids.size() < 2 or ids.size() > 8 or budget_ms < 1:
		return {}
	for id in ids:
		if not Rules.valid_id(id, 64) or ids.count(id) != 1:
			return {}
	var raw: String = ClassDB.class_call_static(NATIVE,"dispatch","rank" if cached else "rank_cold",prompt,text,str(ids.size()),str(budget_ms))
	if raw.is_empty():
		return {}
	var row: Variant = JSON.parse_string(raw)
	if not row is Dictionary or not row.get("scores") is Array or row.scores.size() != ids.size():
		return {}
	var values: Array = row.scores.duplicate()
	values.sort()
	row.id = ids[row.scores.find(values[-1])]
	row.margin = values[-1] - values[-2]
	return row


func start(prompt: String, text: String, ids: Array, budget_ms := 200) -> bool:
	if _worker.is_started() or budget_ms < 1 or budget_ms > 3000 or not ClassDB.class_exists(NATIVE):
		return false
	_discard = false
	_expires = Time.get_ticks_usec() + budget_ms*1000
	return _worker.start(score.bind(prompt,text,ids.duplicate(),budget_ms)) == OK


func cancel() -> void:
	_discard = true


func poll() -> Dictionary:
	if not _worker.is_started():
		return {}
	var late := Time.get_ticks_usec() >= _expires
	if _worker.is_alive():
		if late and not _discard:
			_discard = true
			return {"reason":"timeout"}
		return {}
	var result: Dictionary = _worker.wait_to_finish()
	if _discard:
		return {}
	if late or result.is_empty():
		return {"reason":"timeout" if late else "unavailable"}
	result.reason = "ok"
	return result


func close() -> void:
	cancel()
	if _worker.is_started():
		_worker.wait_to_finish()
