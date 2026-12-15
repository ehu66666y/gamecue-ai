extends RefCounted
## Combine local measurements without averaging incompatible scores.
## All thresholds and scores use fixed point. Cosine 0.65 becomes 6500.
const Wire := preload("res://addons/gamecue_ai/review_wire.gd")


static func vote(request: Dictionary, family: String, scores: Array, floor_score: int, margin: int) -> Dictionary:
	if scores.is_empty() or scores.size() > 8:
		return {}
	var copy := scores.duplicate()
	copy.make_read_only()
	var result := {"request": request, "family": family, "scores": copy, "floor": floor_score, "margin": margin}
	result.make_read_only()
	return result


static func _vector(value: Variant) -> bool:
	return (value is PackedFloat32Array or value is PackedFloat64Array or value is Array) and \
			value.size() > 0 and value.size() <= 16384


static func cosines(request: Dictionary, family: String, query: Variant, labels: Array,
		floor_score: int, margin: int) -> Dictionary:
	if not Wire.valid_request(request) or labels.size() != request.choices.size() or not _vector(query):
		return {}
	var scores := []
	for vector in labels:
		if not _vector(vector) or vector.size() != query.size():
			return {}
		var qa := 0.0
		var qb := 0.0
		var dot := 0.0
		for j in query.size():
			if not (query[j] is float or query[j] is int) or not (vector[j] is float or vector[j] is int):
				return {}
			var a := float(query[j])
			var b := float(vector[j])
			qa += a * a
			qb += b * b
			dot += a * b
		if not qa > 0.0 or not qb > 0.0:
			return {}
		var norm := sqrt(qa * qb)
		if not is_finite(norm) or norm <= 0.0:
			return {}
		var value := dot / norm
		if not is_finite(value) or absf(value) > 1.000001:
			return {}
		scores.append(roundi(value * 10000.0))
	var result := vote(request, family, scores, floor_score, margin)
	return result if _valid(request, result) else {}


static func _valid(request: Dictionary, ballot: Variant) -> bool:
	if not ballot is Dictionary or ballot.size() != 5 or not is_same(request, ballot.get("request")) or \
			not ballot.get("family") is String or ballot.family.is_empty() or ballot.family.length() > 64 or \
			not ballot.get("scores") is Array or ballot.scores.size() != request.choices.size() or \
			not ballot.get("floor") is int or ballot.floor < -10000 or ballot.floor > 10000 or \
			not ballot.get("margin") is int or ballot.margin < 1 or ballot.margin > 20000:
		return false
	for c in ballot.family:
		if "abcdefghijklmnopqrstuvwxyz0123456789_-".find(c) < 0:
			return false
	for score in ballot.scores:
		if not score is int or score < -10000 or score > 10000:
			return false
	return true


## One entry per family. Repeating the same family, using a different
## observation or omitting a candidate invalidates the whole plan.
static func combine(request: Dictionary, votes: Array, quorum := 2) -> Dictionary:
	if not Wire.valid_request(request) or votes.is_empty() or votes.size() > 16 or quorum < 1 or quorum > 16:
		return {}
	var n: int = request.choices.size()
	var families := {}
	var wins := PackedInt32Array()
	wins.resize(n)
	var decisive := 0
	var preferred := -1
	var conflict := false
	for ballot in votes:
		if not _valid(request, ballot) or families.has(ballot.family):
			return {}
		families[ballot.family] = true
		var winner := -1
		var best := -10001
		var runner_up := -10001
		for i in n:
			var score: int = ballot.scores[i]
			if score > best:
				runner_up = best
				best = score
				winner = i
			elif score > runner_up:
				runner_up = score
			for j in n:
				if score > ballot.scores[j]:
					wins[i] += 1
		if n < 2 or best < ballot.floor or best - runner_up < ballot.margin:
			continue
		decisive += 1
		if preferred >= 0 and preferred != winner:
			conflict = true
		preferred = winner
	var update := request.duplicate()
	var choices := []
	for i in n:
		var option: Dictionary = request.choices[i].duplicate()
		var rank := 1
		for j in n:
			if wins[j] > wins[i] or (wins[j] == wins[i] and request.choices[j].rank < option.rank):
				rank += 1
		option.rank = rank
		option.make_read_only()
		choices.append(option)
	choices.make_read_only()
	update.choices = choices
	update.make_read_only()
	var agree := not conflict and decisive == votes.size() and decisive >= quorum
	var reason := "consensus" if agree else "disagreement" if conflict else \
			"uncertain" if decisive < votes.size() else "quorum"
	var result := {"next": "preview" if agree else "review", "reason": reason, "request": update,
			"choice_id": request.choices[preferred].id if agree else "", "decisive": decisive,
			"families": votes.size(), "disagreement": conflict}
	result.make_read_only()
	return result
