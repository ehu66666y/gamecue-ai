extends RefCounted

const TASKS := ["dialogue", "bark", "hint", "recap", "custom", "choice", "intent"]
const TIERS := ["offline", "intent", "generate"]


static func units(value: String) -> int:
	return value.to_utf16_buffer().size() >> 1


static func valid_id(input: Variant, limit: int) -> bool:
	if not input is String:
		return false
	var value: String = input
	if value.is_empty() or value.length() > limit:
		return false
	if value.is_valid_ascii_identifier():
		return true
	for i in value.length():
		var code: int = value.unicode_at(i)
		if (code >= 48 and code <= 57) or (code >= 65 and code <= 90) or (code >= 97 and code <= 122):
			continue
		if code not in [45, 46, 95]:
			return false
	return true


const SEPARATOR_SPACES := "\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000"
static var _only_spaces := RegEx.create_from_string("^[ " + SEPARATOR_SPACES + "]+$")


static func plain(input: Variant, limit: int) -> bool:
	if not input is String:
		return false
	var value: String = input
	if value.strip_edges().is_empty() or value.length() > limit:
		return false
	if value.is_valid_ascii_identifier():
		return true
	var first: int = value.unicode_at(0)
	if (first == 32 or (first >= 0xa0 and first <= 0x3000)) and _only_spaces.search(value) != null:
		return false
	if value.length() * 2 > limit and units(value) > limit:
		return false
	if "<" in value or ">" in value or "```" in value:
		return false
	for i in value.length():
		var code: int = value.unicode_at(i)
		if code < 32 or (code >= 127 and code <= 159) or (code >= 0x2028 and code <= 0x202e) or (code >= 0x2066 and code <= 0x2069):
			return false
	return true


static func has_id(options: Array, value: Variant) -> bool:
	for item in options:
		if item.id == value:
			return true
	return false


static func valid_cue(cue: Variant) -> bool:
	if not cue is Dictionary or not valid_id(cue.get("id"), 64) or cue.get("kind") not in TASKS:
		return false
	if not plain(cue.get("fallback"), 384):
		return false
	var tag: Variant = cue.get("language")
	if tag != null:
		if not valid_id(tag, 35) or "_" in tag or "." in tag:
			return false
		for part in tag.split("-"):
			if part.is_empty() or part.length() > 8:
				return false
	var limits := {"input": 1024, "context": 4096, "persona": 384, "instruction": 384}
	for key in limits:
		var value: Variant = cue.get(key)
		if value != null and (not value is String or units(value) > limits[key]):
			return false
	if cue.kind == "intent" and (cue.get("input") == null or cue.input.strip_edges().is_empty()):
		return false
	if cue.kind == "custom" and (cue.get("instruction") == null or cue.instruction.strip_edges().is_empty()):
		return false
	var choice: bool = cue.kind in ["choice", "intent"]
	var candidates: Variant = cue.get("options" if choice else "routes")
	var extras: Variant = cue.get("routes" if choice else "options")
	if extras != null and (not extras is Array or not extras.is_empty()):
		return false
	if candidates == null or (candidates is Array and candidates.is_empty()):
		return not choice
	if not candidates is Array or candidates.size() < 2 or candidates.size() > 8:
		return false
	var seen := {}
	for item in candidates:
		if not item is Dictionary or not valid_id(item.get("id"), 16) or seen.has(item.id):
			return false
		if not plain(item.get("label"), 80) or (not choice and not plain(item.get("text"), 384)):
			return false
		seen[item.id] = true
	return not choice or seen.has(cue.fallback)


static func tier_limit(configured: String, requested: String) -> int:
	var limit := 2
	for cap in [configured, requested]:
		if cap != "auto":
			limit = mini(limit, TIERS.find(cap))
	return limit


static func result(cue: Dictionary, value: String, reason: String, tier := "offline") -> Dictionary:
	var choice: bool = cue.kind in ["choice", "intent"]
	return {
		"id": cue.id, "text": null if choice else value, "choiceId": value if choice else null,
		"source": "model" if reason == "ok" else "fallback", "reason": reason, "tier": tier,
		"routeId": null, "generationFailure": null, "elapsedMs": 0
	}


static func score_vectors(rows: Variant, items: Array) -> Dictionary:
	if not rows is Array or rows.size() != items.size() + 1:
		return {"reason": "backendError"}
	var vectors: Array[PackedFloat64Array] = []
	for row in rows:
		if not (row is Array or row is PackedFloat32Array or row is PackedFloat64Array):
			return {"reason": "backendError"}
		if row.is_empty() or row.size() > 2048 or row.size() != rows[0].size():
			return {"reason": "backendError"}
		var norm := 0.0
		for x in row:
			if not (x is float or x is int):
				return {"reason": "backendError"}
			norm += float(x) * float(x)
		if not is_finite(norm) or norm <= 0.0:
			return {"reason": "backendError"}
		var normalized := PackedFloat64Array(row)
		norm = sqrt(norm)
		for j in normalized.size():
			normalized[j] /= norm
		vectors.append(normalized)
	var scores := PackedFloat64Array()
	for i in items.size():
		var score := 0.0
		for j in vectors[0].size():
			score += vectors[0][j] * vectors[i + 1][j]
		scores.append(score)
	return {"reason": "ok", "scores": scores}


static func match_vectors(rows: Variant, items: Array, minimum: float, margin: float) -> Dictionary:
	var result := score_vectors(rows, items)
	if result.reason != "ok":
		return result
	var highest := -INF
	var second := -INF
	var winner := 0
	for i in items.size():
		var score: float = result.scores[i]
		if score > highest:
			second = highest
			highest = score
			winner = i
		else:
			second = maxf(score, second)
	if highest < minimum or highest <= second or highest - second < margin:
		return {"reason": "lowConfidence"}
	return {"reason": "ok", "item": items[winner]}
