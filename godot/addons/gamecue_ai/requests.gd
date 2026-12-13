extends RefCounted
## Wire validation and projection onto the game's own action and asset tables.

const Rules := preload("res://addons/gamecue_ai/rules.gd")
const CONTROL_KEYS := ["id", "actorId", "revision", "language", "context", "input", "options", "fallback", "haltOn"]
const OPTION_KEYS := ["id", "label", "action", "targetId", "pace"]
const MEDIA_KEYS := ["id", "kind", "prompt", "width", "height", "seed", "inputAssetId", "frames", "fps", "fallbackAssetId"]


static func _only(data: Dictionary, keys: Array) -> bool:
	for key in data:
		if key not in keys:
			return false
	return true


static func _integer(value: Variant, minimum: int, maximum: int) -> bool:
	return (value is int or value is float) and value >= minimum and value <= maximum and int(value) == value


static func should_halt(request: Dictionary) -> bool:
	if request.get("haltOn") != null and request.get("input") != null:
		for phrase in request.haltOn:
			if request.input.findn(phrase) >= 0:
				return true
	return false


static func control_cue(request: Dictionary) -> Dictionary:
	if not _only(request, CONTROL_KEYS) or not Rules.valid_id(request.get("actorId"), 64):
		return {}
	if not _integer(request.get("revision", 0), 0, 2147483647):
		return {}
	if request.get("haltOn") != null:
		if not request.haltOn is Array or request.haltOn.size() > 32:
			return {}
		for phrase in request.haltOn:
			if not Rules.plain(phrase, 48):
				return {}
	var items: Variant = request.get("options")
	if not items is Array or items.size() < 2 or items.size() > 8:
		return {}
	var choices := []
	for option in items:
		if not option is Dictionary or not _only(option, OPTION_KEYS):
			return {}
		var action: Variant = option.get("action")
		var moving: bool = action in ["walk", "run", "follow"]
		var stopped: bool = action in ["stop", "idle"]
		if not moving and not stopped and action not in ["face", "interact"]:
			return {}
		if option.get("id") == request.get("fallback") and not stopped:
			return {}
		var pace: Variant = option.get("pace", 0)
		if not (pace is int or pace is float) or not is_finite(pace):
			return {}
		if (moving and not (pace > 0 and pace <= 1)) or (not moving and pace != 0):
			return {}
		if stopped and option.get("targetId") != null:
			return {}
		if not stopped and not Rules.valid_id(option.get("targetId"), 64):
			return {}
		choices.append({"id": option.get("id"), "label": option.get("label")})
	var cue := {"id": request.get("id"), "kind": "choice", "options": choices, "fallback": request.get("fallback")}
	for key in ["context", "input", "language"]:
		if request.get(key) != null:
			cue[key] = request[key]
	return cue if Rules.valid_cue(cue) else {}


static func control_reply(request: Dictionary, decision: Dictionary) -> Dictionary:
	for option in request.options:
		if option.id == decision.choiceId:
			return {"id": request.id, "actorId": request.actorId, "revision": int(request.get("revision", 0)),
				"choiceId": option.id, "action": option.action, "targetId": option.get("targetId"),
				"pace": float(option.get("pace", 0)), "source": decision.source, "tier": decision.tier,
				"reason": decision.reason, "generationFailure": decision.get("generationFailure"),
				"elapsedMs": decision.get("elapsedMs", 0)}
	return {}


static func valid_search(request: Dictionary) -> bool:
	if not _only(request, ["id", "input", "entries", "limit"]) or not Rules.valid_id(request.get("id"), 64):
		return false
	if not Rules.plain(request.get("input"), 256) or not _integer(request.get("limit", 3), 1, 8):
		return false
	var entries: Variant = request.get("entries")
	if not entries is Array or entries.is_empty() or entries.size() > 32:
		return false
	var seen := {}
	for entry in entries:
		if not entry is Dictionary or not _only(entry, ["id", "label"]):
			return false
		if not Rules.valid_id(entry.get("id"), 64) or not Rules.plain(entry.get("label"), 128) or seen.has(entry.id):
			return false
		seen[entry.id] = true
	return true


static func search_reply(request: Dictionary, reason: String, matches: Array = []) -> Dictionary:
	if reason != "ok":
		matches = []
		for entry in request.entries:
			if entry.label.findn(request.input.strip_edges()) >= 0:
				matches.append(entry.id)
				if matches.size() == request.limit:
					break
	return {"id": request.id, "matches": matches, "source": "model" if reason == "ok" else "literal",
		"tier": "intent" if reason == "ok" else "offline", "reason": reason, "elapsedMs": 0}


static func ranked(request: Dictionary, rows: Variant, minimum: float) -> Dictionary:
	var result := Rules.score_vectors(rows, request.entries)
	if result.reason != "ok":
		return search_reply(request, result.reason)
	var indices := []
	for i in request.entries.size():
		if result.scores[i] >= minimum:
			indices.append(i)
	if indices.is_empty():
		return search_reply(request, "lowConfidence")
	indices.sort_custom(func(a: int, b: int) -> bool:
		return a < b if result.scores[a] == result.scores[b] else result.scores[a] > result.scores[b])
	var ids := []
	for i in mini(request.limit, indices.size()):
		ids.append(request.entries[indices[i]].id)
	return search_reply(request, "ok", ids)


static func asset_id(value: Variant) -> bool:
	return Rules.valid_id(value, 64) and value not in [".", ".."]


static func valid_media(request: Dictionary) -> bool:
	if not _only(request, MEDIA_KEYS) or not Rules.valid_id(request.get("id"), 64):
		return false
	if not Rules.plain(request.get("prompt"), 1024) or not asset_id(request.get("fallbackAssetId")):
		return false
	if request.get("inputAssetId") != null and not asset_id(request.inputAssetId):
		return false
	if not _integer(request.get("width"), 1, 4096) or not _integer(request.get("height"), 1, 4096):
		return false
	if not _integer(request.get("seed", 0), 0, 2147483647):
		return false
	var frames: Variant = request.get("frames", 0)
	var fps: Variant = request.get("fps", 0)
	if request.get("kind") == "image":
		return _integer(frames, 0, 0) and _integer(fps, 0, 0)
	return request.get("kind") == "video" and _integer(fps, 1, 60) and _integer(frames, 2, 600) and frames <= 30 * fps


static func media_reply(request: Dictionary, reason: String, asset: Variant = null) -> Dictionary:
	var ok := reason == "ok"
	return {"id": request.id, "kind": request.kind, "assetId": asset if ok else request.fallbackAssetId,
		"tier": "generate" if ok else "offline", "source": "model" if ok else "fallback",
		"reason": reason, "elapsedMs": 0}
