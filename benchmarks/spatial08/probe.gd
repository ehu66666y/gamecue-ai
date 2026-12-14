extends SceneTree
## Isolated off-line measurement. No coordinator, transport or world is installed.
const Ref := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")

var _serial := 0
var _failed := false


func _probe(trial: Dictionary, reversed: bool, evidence: Dictionary) -> int:
	var size: int = trial.items.size()
	var offers := []
	for i in size:
		var cell: Dictionary = trial.items[size - 1 - i if reversed else i]
		var offer := {"id": "c%d" % (i + 1), "label": cell.label, "kind": trial.kind, "rank": i + 1}
		offer.make_read_only()
		offers.append(offer)
	offers.make_read_only()
	_serial += 1
	var current := {"id": "%032x" % _serial, "revision": _serial, "text": trial.text,
			"lang": trial.lang, "deadlineMs": 1000, "choices": offers}
	current.make_read_only()
	var rows := []
	for i in size:
		var cell: Dictionary = trial.items[size - 1 - i if reversed else i]
		rows.append(Ref.publish(current, offers[i], cell.features, cell.x, cell.y))
	if not trial.valid:
		return -1
	var nouns := [trial.noun]
	var ballot := Ref.vote(current, rows, nouns, trial.prefixes)
	var index := -1
	if not ballot.is_empty():
		# Explicitly measure a single local family in this isolated worker.
		var plan := Plan.combine(current, [ballot], 1)
		if plan.get("next") == "preview":
			index = offers.find_custom(func(offer): return offer.id == plan.choice_id)
		if index < 0:
			_failed = true
	if not evidence.is_empty():
		var result := Ref.resolve(current.text, rows, nouns, trial.prefixes)
		if result.index != index:
			_failed = true
		for key in evidence:
			evidence[key] = result[key]
	return index


func _initialize() -> void:
	var batch: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tasks.json"))
	var observations := []
	for trial in batch.tasks:
		for cell in trial.items:
			if cell.x != null:
				cell.x = int(cell.x)
				cell.y = int(cell.y)
		var row := {"reason": "invalid_layout", "relation": "", "clues": 0,
				"matches": 0, "immediate": false, "corrected": false}
		var slot := _probe(trial, false, row)
		row.slot = slot
		row.reverse = _probe(trial, true, {})
		row.us = []
		for pass_index in int(batch.passes):
			var start := Time.get_ticks_usec()
			var index := _probe(trial, false, {})
			row.us.append(Time.get_ticks_usec() - start)
			if index != slot:
				_failed = true
		if _failed:
			quit(1)
			return
		observations.append(row)
	var output := FileAccess.open("res://godot.json", FileAccess.WRITE)
	output.store_string(JSON.stringify(observations))
	output.close()
	quit()
