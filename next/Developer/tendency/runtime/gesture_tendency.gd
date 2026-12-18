extends RefCounted
## Optional, beat-local gate before GestureDirection. Never starts a pose.

const Direction := preload("gesture_direction.gd")


class Plan:
	extends RefCounted
	var reason: String
	var candidate: String
	var score: int
	var ttl_ms: int

	func _init(why: String, id := "", value := 0, ttl := 0) -> void:
		reason = why
		candidate = id
		score = value
		ttl_ms = ttl

	## Begin exactly once on this line. Even a skip retires earlier work.
	func begin(direction: Direction, worker: Direction.Worker, now_ms: int,
			frame: Direction.Frame, observation := "") -> Direction.Advisor.Ticket:
		if reason != "review":
			return direction.begin(null, now_ms, frame, {}, 1, observation)
		return direction.begin(worker, now_ms, frame, {candidate: score}, ttl_ms, observation)


static func _marker(id: Variant) -> bool:
	if not id is String or id.is_empty() or id.length() > 32 or id in ["still", "none"]:
		return false
	for c in id:
		if not (c >= "A" and c <= "Z" or c >= "a" and c <= "z" or c >= "0" and c <= "9"
				or c == "-" or c == "_" or c == "."):
			return false
	return true


static func _valid(ids: Array, scores: Variant) -> bool:
	if not scores is Dictionary or scores.size() > ids.size():
		return false
	for id in scores:
		var value: Variant = scores[id]
		if not id is String or id not in ids or not value is int or value < 0 or value > 1000:
			return false
	return true


## Oldest to newest confirmed receipts. Missing or zero priority forbids a pose.
static func choose(catalog: Variant, scores: Variant, priority: Variant, played: Variant,
		remaining_ms: Variant, reserve_ms: Variant, minimum_ms: Variant) -> Plan:
	if (not catalog is Array or catalog.is_empty() or catalog.size() > 8 or not played is Array
			or played.size() > 64 or not remaining_ms is int or remaining_ms < 0 or remaining_ms > 2147483647
			or not reserve_ms is int or reserve_ms < 0 or reserve_ms > 2147483647
			or not minimum_ms is int or minimum_ms < 1 or minimum_ms > 15000):
		return Plan.new("invalid")
	var last := {}
	for id in catalog:
		if not _marker(id) or last.has(id):
			return Plan.new("invalid")
		last[id] = 0
	if not _valid(catalog, scores) or not _valid(catalog, priority):
		return Plan.new("invalid")
	for j in played.size():
		var id: Variant = played[j]
		if not id is String:
			return Plan.new("invalid")
		if id == "none":
			continue
		if not last.has(id):
			return Plan.new("invalid")
		last[id] = j + 1

	var best := ""
	var tied := false
	var proposed := false
	for id: String in catalog:
		if scores.get(id, 0) <= 0:
			continue
		proposed = true
		if priority.get(id, 0) <= 0:
			continue
		var rank: int = 1 if best.is_empty() else scores[id] - scores[best]
		if rank == 0:
			rank = priority[id] - priority[best]
		if rank == 0:
			rank = last[best] - last[id]
		if rank > 0:
			best = id
			tied = false
		elif rank == 0:
			tied = true
	if best.is_empty():
		return Plan.new("blocked" if proposed else "no_candidate")
	if tied:
		return Plan.new("tie")
	var ttl := mini(15000, remaining_ms - reserve_ms)
	if ttl < minimum_ms:
		return Plan.new("budget")
	return Plan.new("review", best, scores[best], ttl)
