extends RefCounted
## Resolve relations against live, visible candidates. Units and anchor permissions belong to the host.
const Match := preload("res://addons/gamecue_ai/affordances.gd")
const Rules := preload("res://addons/gamecue_ai/rules.gd")


static func pick(rows: Array, origin: Vector3, farthest := false, tie := 0.01) -> Dictionary:
	if not origin.is_finite() or not is_finite(tie) or tie < 0 or rows.is_empty() or rows.size() > 32:
		return {}
	var best := INF
	var next := INF
	var selected := {}
	var seen := {}
	for row in rows:
		if not row is Dictionary or not Rules.valid_id(row.get("id"),64) or seen.has(row.id):
			return {}
		if not row.get("position") is Vector3 or not row.position.is_finite() or not row.get("generation") is int or row.generation < 1:
			return {}
		seen[row.id] = true
		var distance := origin.distance_to(row.position)
		if not is_finite(distance):
			return {}
		var score := -distance if farthest else distance
		if score < best:
			next = best
			best = score
			selected = {"id":row.id, "generation":row.generation,"distance":distance}
		elif score < next:
			next = score
	return selected if next - best > tie else {}


## Each role has authored terms. An indirect cue only allows a model to review a
## hypothesis. The model cannot introduce a new anchor, candidate or verb.
static func interpret(input: String, config: Dictionary) -> String:
	if not Rules.plain(input,256):
		return "unclear"
	var text := input.to_lower().replace("’","'")
	var near := Match._any(text,config.near)
	var far := Match._any(text,config.far)
	var implicit := Match._any(text, config.indirect)
	if not near and not far and not implicit:
		return ""
	if (near and far) or Match._any(text,config.exclude):
		return "unclear"
	var actor := Match._any(text,config.actor)
	var player := Match._any(text,config.player)
	if actor and player:
		return "unclear"
	if implicit and not near and not far:
		if Match._any(text,config.effort) and Match._any(text,config.beneficiary):
			return "actor.near"
		return "review"
	if not actor and not player:
		return "unclear"
	return ("actor" if actor else "player") + (".far" if far else ".near")
