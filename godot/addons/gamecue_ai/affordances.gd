extends RefCounted
## Cold start from developer data. A verb never implies that an action may run.
const Rules := preload("res://addons/gamecue_ai/rules.gd")


static func _word(ch: String) -> bool:
	return not ch.is_empty() and ("abcdefghijklmnopqrstuvwxyz0123456789_".contains(ch))


static func has_term(text: String, term: String) -> bool:
	var t := term.to_lower().strip_edges()
	if t.is_empty():
		return false
	var pos := text.find(t)
	while pos >= 0:
		var end := pos + t.length()
		if (pos == 0 or not _word(t[0]) or not _word(text[pos - 1])) and (end == text.length() or not _word(t[-1]) or not _word(text[end])):
			return true
		pos = text.find(t, pos + 1)
	return false


static func _any(text: String, phrases: Array) -> bool:
	for phrase in phrases:
		if has_term(text, phrase):
			return true
	return false


static func _terms(value: Variant) -> bool:
	if not value is Array or value.size() > 64:
		return false
	for phrase in value:
		if not Rules.plain(phrase, 64):
			return false
	return true


static func valid(recipe: Dictionary) -> bool:
	if recipe.get("version") != 1:
		return false
	for key in ["verbs", "concepts"]:
		if not recipe.get(key) is Dictionary or recipe[key].size() > 128:
			return false
		for label in recipe[key]:
			if not Rules.valid_id(label, 64) or not _terms(recipe[key][label]):
				return false
	for field in ["stop", "questions", "point"]:
		if not _terms(recipe.get(field)) or recipe[field].is_empty():
			return false
	return not recipe.verbs.is_empty()


static func resolve(frame: Dictionary, input: String, recipe: Dictionary) -> Dictionary:
	var reject := {"state": "none", "reason": "unknown"}
	if not valid(recipe) or not Rules.plain(input, 256) or not frame.has("objects"):
		return reject
	var text := input.strip_edges().to_lower().replace("’", "'")
	if _any(text, recipe.stop):
		return {"state": "none", "reason": "stop"}
	if _any(text, recipe.questions):
		return {"state": "none", "reason": "question"}
	var verb := ""
	for key in recipe.verbs:
		if _any(text, recipe.verbs[key]):
			if not verb.is_empty():
				return reject
			verb = key
	if verb.is_empty():
		return reject
	var tags := []
	for tag in recipe.concepts:
		if _any(text, recipe.concepts[tag]):
			tags.append(tag)
	var point := _any(text, recipe.point)
	var named := []
	for obj in frame.objects.values():
		if _any(text, obj.names) or has_term(text, obj.label):
			named.append(obj.id)
	var choices := []
	var lead := ""
	var best := -INF
	var second := -INF
	var focus := 0.0
	for obj in frame.objects.values():
		if verb not in obj.verbs or (not named.is_empty() and obj.id not in named):
			continue
		var fits := true
		for tag in tags:
			if tag not in obj.tags:
				fits = false
		if not fits:
			continue
		choices.append(obj.id)
		var score: float = obj.alignment + 0.08 / (1.0 + obj.distance)
		if score > best:
			second = best
			best = score
			lead = obj.id
			focus = obj.alignment
		else:
			second = maxf(second, score)
	if choices.is_empty() or choices.size() > 32:
		return reject
	# A model can shortlist descriptions. It cannot authorize an unknown reference.
	if tags.is_empty() and named.is_empty() and not point:
		return {"state": "search", "verb": verb, "ids": choices}
	if point and focus >= 0.8 and best - second >= 0.2:
		choices = [lead]
	return {"state": "match", "verb": verb, "ids": choices}


## Optional model hook. Pass the existing GameCueAI autoload or another local search provider.
static func shortlist(frame: Dictionary, input: String, plan: Dictionary, client: Node) -> Array:
	var entries := []
	for id in plan.ids:
		entries.append({"id": id, "label": frame.objects[id].search})
	var response: Dictionary = await client.search({"id": "objects", "entries": entries, "input": input, "limit": mini(3, entries.size())}, "intent")
	if response.get("source") != "model" or response.get("reason") != "ok":
		return []
	var ids := []
	for id in response.matches:
		if id not in plan.ids or id in ids:
			return []
		ids.append(id)
	return ids
