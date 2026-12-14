extends SceneTree
## Each request is local to a probe. No coordinator, transport, model or effect is present.
const Binding := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Advisor := preload("res://addons/gamecue_ai/attribute_evidence.gd")

var _serial := 0
var _failed := false


func _snapshots(trial: Dictionary, current: Dictionary, rows: Array, nouns: Array, ballot: Dictionary) -> Array:
	var foreign := current.duplicate()
	foreign.make_read_only()
	var shorter := rows.slice(0, rows.size() - 1)
	var duplicate := rows.duplicate()
	duplicate[0] = rows[1]
	var missing := rows.duplicate()
	missing[0] = {}
	var zeros := []
	zeros.resize(rows.size())
	zeros.fill(0)
	var same_family := Plan.vote(current, "scene_reference", zeros, 1, 1)
	var unbound := []
	for i in rows.size():
		var cell: Dictionary = trial.items[i]
		unbound.append({"rank": i + 1, "features": cell.features, "x": cell.x, "y": cell.y})
	return [
		Advisor.vote(foreign, rows, nouns, trial.prefixes).is_empty(),
		Advisor.vote(current, shorter, nouns, trial.prefixes).is_empty(),
		Advisor.vote(current, duplicate, nouns, trial.prefixes).is_empty(),
		Advisor.vote(current, unbound, nouns, trial.prefixes).is_empty(),
		Advisor.vote(current, missing, nouns, trial.prefixes).is_empty(),
		ballot.is_empty() or Plan.combine(foreign, [ballot], 1).is_empty(),
		ballot.is_empty() or (ballot.family == same_family.family and Plan.combine(current, [same_family, ballot]).is_empty()),
	]


func _probe(trial: Dictionary, output: Dictionary) -> int:
	var size: int = trial.items.size()
	var offers := []
	for i in size:
		var rank := size - i if trial.wire else i + 1
		var offer := {"id": "c%d" % (i + 1), "label": trial.items[rank - 1].label,
				"kind": trial.kind, "rank": rank}
		offer.make_read_only()
		offers.append(offer)
	offers.make_read_only()
	_serial += 1
	var current := {"id": "%032x" % _serial, "revision": _serial, "text": trial.text,
			"lang": trial.lang, "deadlineMs": 1000, "choices": offers}
	current.make_read_only()
	var rows := []
	rows.resize(size)
	for offer in offers:
		var cell: Dictionary = trial.items[offer.rank - 1]
		rows[offer.rank - 1] = Binding.publish(current, offer, cell.features, cell.x, cell.y)
	if not trial.valid:
		rows[0] = {}
	var nouns := [trial.noun]
	var ballot: Dictionary = Advisor.vote(current, rows, nouns, trial.prefixes)
	var slot := -1
	if not ballot.is_empty():
		var plan := Plan.combine(current, [ballot], 1)
		if plan.is_empty() or not trial.valid:
			_failed = true
		if plan.get("next") == "preview":
			for option in offers:
				if option.id == plan.choice_id:
					slot = option.rank - 1
			if slot < 0:
				_failed = true
	if output.is_empty():
		return slot

	var result: Dictionary = Advisor.resolve(trial.text, rows, nouns, trial.prefixes) if trial.valid else {}
	output.slot = slot
	output.resolved = result.get("index", -1)
	output.reason = result.get("reason", "no_evidence" if trial.valid else "invalid_layout")
	output.relation = result.get("relation", "")
	output.clues = result.get("clues", 0)
	output.matches = result.get("matches", 0)
	output.immediate = result.get("immediate", false)
	output.corrected = result.get("corrected", false)
	output.floor = ballot.get("floor", 0)
	output.margin = ballot.get("margin", 0)
	output.scores = []
	if not ballot.is_empty():
		output.scores.resize(size)
		for i in size:
			output.scores[offers[i].rank - 1] = ballot.scores[i]
	output.checks = _snapshots(trial, current, rows, nouns, ballot) if trial.timed else []
	return slot


func _initialize() -> void:
	var batch: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tasks.json"))
	var observations := []
	for trial in batch.tasks:
		for cell in trial.items:
			if cell.x != null:
				cell.x = int(cell.x)
				cell.y = int(cell.y)
		var row := {"us": []}
		var slot := _probe(trial, row)
		if trial.timed:
			for p in int(batch.passes):
				var start := Time.get_ticks_usec()
				var index := _probe(trial, {})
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
