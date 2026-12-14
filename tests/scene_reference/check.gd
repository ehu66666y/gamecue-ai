extends SceneTree

const Attributes := preload("res://addons/gamecue_ai/attribute_evidence.gd")
const Ref := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Shelf := preload("res://shelf.gd")

var _failed := false


func _require(ok: bool, message: String) -> void:
	if not ok:
		_failed = true
		push_error(message)


func _request(item: Dictionary, offers := []) -> Dictionary:
	if offers.is_empty():
		for i in item.rows.size():
			var choice := {"id": "c%d" % (i + 1), "label": "Public sample %d" % (i + 1),
					"kind": "inspect", "rank": item.rows.size() - i}
			choice.make_read_only()
			offers.append(choice)
		offers.make_read_only()
	var request := {"id": "0123456789abcdef0123456789abcdef", "revision": 7, "text": item.text,
			"lang": "zh-CN", "deadlineMs": 500, "choices": offers}
	request.make_read_only()
	return request


func _publish(item: Dictionary, current: Dictionary) -> Array:
	var rows := []
	for row in item.rows:
		rows.append(Ref.publish(current, current.choices[item.rows.size() - row.rank], row.features, row.x, row.y))
	return rows


func _run(item: Dictionary) -> Array:
	for row in item.rows:
		row.rank = int(row.rank)
		if row.x != null:
			row.x = int(row.x)
			row.y = int(row.y)
	var current := _request(item)
	var ranked := _publish(item, current)
	var read := func(rows: Array) -> Dictionary:
		return Attributes.resolve(item.text, rows, item.nouns, item.prefixes, item.anchors) if item.evidence else Ref.resolve(item.text, rows, item.nouns, item.prefixes)
	var vote := func(request: Dictionary, rows: Array) -> Dictionary:
		return Attributes.vote(request, rows, item.nouns, item.prefixes, item.anchors) if item.evidence else Ref.vote(request, rows, item.nouns, item.prefixes)
	var result: Dictionary = read.call(ranked)
	var fields := [result.index, result.reason, result.relation, result.clues,
			result.matches, result.immediate, result.corrected]
	_require(result.size() == 7 and result.is_read_only(), "Unexpected diagnostic fields")
	_require(result == read.call(item.rows), "Unbound diagnostics changed")
	_require(vote.call(current, item.rows).is_empty(), "Unbound vote")
	var ballot: Dictionary = vote.call(current, ranked)
	if result.index < 0:
		_require(ballot.is_empty(), "Abstention cast a vote")
		return fields
	var slot: int = ranked.size() - 1 - result.index
	var scores := []
	scores.resize(ranked.size())
	scores.fill(0)
	scores[slot] = 10000
	_require(not ballot.is_empty() and is_same(ballot.request, current) and ballot.family == "scene_reference" and \
			ballot.scores == scores and ballot.floor == 10000 and ballot.margin == 10000, "Choice mapping failed")
	_require(Plan.combine(current, [ballot]).next == "review", "Quorum bypass")
	_require(Plan.combine(current, [ballot, ballot]).is_empty(), "Repeated family")
	var second := Plan.vote(current, "independent", scores, 10000, 10000)
	var plan := Plan.combine(current, [ballot, second])
	if scores.size() == 1:
		_require(plan.next == "review", "Singleton became decisive")
	else:
		_require(plan.next == "preview" and plan.choice_id == current.choices[slot].id, "Wrong preview")
		scores[slot] = 0
		scores[(slot + 1) % scores.size()] = 10000
		var opposing := Plan.vote(current, "conflicting", scores, 10000, 10000)
		_require(Plan.combine(current, [ballot, opposing]).disagreement, "Disagreement lost")
		ranked.reverse()
		_require(vote.call(current, ranked).is_empty(), "Unsorted vote")
		ranked.reverse()
	var later := _request(item, current.choices)
	_require(vote.call(later, ranked).is_empty(), "Reused observation")
	_require(Plan.combine(later, [ballot]).is_empty(), "Reused ballot")
	return fields


func _invalid_inputs(item: Dictionary) -> void:
	var current := _request(item)
	var rows := _publish(item, current)
	var words := [["ochre", "赭石"]]
	var snapshot := Ref.publish(current, current.choices[-1], words)
	words[0][0] = "changed"
	_require(Ref.resolve("ochre", [snapshot], []).index == 0, "Mutable alias group")
	_require(snapshot.is_read_only() and snapshot.features.is_read_only() and snapshot.features[0].is_read_only(),
			"Publication can change")
	for invalid in [[], [null], [snapshot, snapshot], [1], [{"rank": 1, "features": null}],
			[{"rank": 1, "features": [[]]}], [{"rank": 1, "features": [null]}],
			[{"rank": 1, "features": [["ochre", "bad\nterm"]]}],
			[{"rank": 1, "features": [["ochre", "the"]]}], [{"rank": 1, "features": [["ochre", 7]]}],
			[{"rank": 1, "features": [["ochre", "z".repeat(49)]]}],
			[{"rank": 1, "features": [["ochre"]], "y": 3}],
			[{"rank": 1, "features": [["ochre"]], "x": 1.5, "y": 3}],
			[{"rank": 1, "features": [["ochre"]], "x": -32768, "y": 0}],
			[{"rank": 1, "features": [["ochre"]], "extra": true}]]:
		_require(Ref.resolve("ochre", invalid, []).index == -1, "Invalid row succeeded")
	_require(Ref.resolve(" ".repeat(256) + "ochre", [snapshot], []).reason == "invalid_text", "Text overflow")
	_require(Ref.publish(current, _request(item).choices[0], words).is_empty(), "Foreign choice")
	_require(Ref.publish(current, current.choices[0], words, 1).is_empty(), "Partial coordinates")
	_require(Ref.publish(current, current.choices[0], [[]]).is_empty(), "Empty group")
	_require(Ref.publish(current, current.choices[0], [[null]]).is_empty(), "Null alias")
	var altered: Dictionary = rows[0].duplicate()
	altered.features = altered.features.duplicate(true)
	altered.make_read_only()
	var tampered := rows.duplicate()
	tampered[0] = altered
	_require(Ref.vote(current, tampered, item.nouns, item.prefixes).is_empty(), "Mutable feature groups")
	_require(Ref.publish(current.duplicate(), current.choices[0], words).is_empty(), "Mutable observation")
	var mutable := current.duplicate()
	mutable.choices = current.choices.duplicate()
	mutable.make_read_only()
	_require(Ref.publish(mutable, mutable.choices[0], words).is_empty(), "Mutable choices")
	var malformed := current.duplicate()
	malformed.id = "wrong-id"
	malformed.make_read_only()
	_require(Ref.vote(malformed, _publish(item, malformed), item.nouns, item.prefixes).is_empty(),
			"Invalid wire request")
	var invalid_ranks: Array = current.choices.duplicate()
	invalid_ranks[0] = {"id": "c1", "label": "Public sample", "kind": "inspect", "rank": 0}
	invalid_ranks[0].make_read_only()
	invalid_ranks.make_read_only()
	var bad_rank := _request(item, invalid_ranks)
	_require(Ref.vote(bad_rank, _publish(item, bad_rank), item.nouns, item.prefixes).is_empty(),
			"Invalid choice rank")
	var excessive := []
	for i in 9:
		excessive.append(["ochre"])
	_require(Ref.resolve("ochre", [{"rank": 1, "features": excessive}], []).index == -1, "Too many groups")
	_require(Ref.resolve("ochre", [{"rank": 1, "features": [Array("ochre ".repeat(9).split(" ", false))]}], [])
			.index == -1, "Too many aliases")
	_require(Ref.vote(current, rows.slice(1), item.nouns, item.prefixes).is_empty(), "Omission")
	rows[0] = rows[1]
	_require(Ref.vote(current, rows, item.nouns, item.prefixes).is_empty(), "Duplicate vote row")


func _time(action: Callable) -> float:
	for i in 32:
		action.call()
	var start := Time.get_ticks_usec()
	for i in 512:
		action.call()
	return (Time.get_ticks_usec() - start) / 512.0


func _shelf_example() -> void:
	var brass_disk := {"id": "c1", "label": "Brass disk", "kind": "inspect", "rank": 2}
	var glass_ring := {"id": "c2", "label": "Glass ring", "kind": "inspect", "rank": 3}
	var glass_disk := {"id": "c3", "label": "Glass disk", "kind": "inspect", "rank": 1}
	var offers := [glass_ring, glass_disk, brass_disk]
	for offer in offers:
		offer.make_read_only()
	offers.make_read_only()
	for text in ["Inspect the one immediately above the brass disk", "检查黄铜圆片正上方的那个"]:
		var current := _request({"text": text}, offers)
		var vote := Shelf.propose(current, brass_disk, glass_ring, glass_disk)
		_require(vote.scores == [10000, 0, 0], "Shelf proposed the wrong sample")
		_require(Shelf.propose(current, brass_disk, glass_ring, {}).is_empty(), "Incomplete shelf")


func _initialize() -> void:
	var items: Array = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	var results := []
	for item in items:
		results.append(_run(item))
		if _failed:
			quit(1)
			return
	var sample: Dictionary = items[0]
	_invalid_inputs(sample)
	_shelf_example()
	var current := _request(sample)
	var rows := _publish(sample, current)
	var resolve_us := _time(func(): Ref.resolve(sample.text, rows, sample.nouns, sample.prefixes))
	var vote_us := _time(func(): Ref.vote(current, rows, sample.nouns, sample.prefixes))
	var output := FileAccess.open("res://godot.json", FileAccess.WRITE)
	var publish_vote_us := _time(func(): Ref.vote(current, _publish(sample, current), sample.nouns, sample.prefixes))
	output.store_string(JSON.stringify({"results": results, "resolve_us": resolve_us, "vote_us": vote_us,
			"publish_vote_us": publish_vote_us}))
	output.close()
	quit(1 if _failed else 0)
