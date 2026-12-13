extends RefCounted
## Check the original winner against the live world. Never promote a runner-up.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Requests := preload("res://addons/gamecue_ai/requests.gd")


## access(choice_id, target_id) returns "" for available, a reason ID for blocked, or null for unknown.
## The result intentionally has no action or pace field. Recheck the world at confirmation time.
static func assess(request: Dictionary, proposal: Dictionary, access: Callable) -> Dictionary:
	var cue := Requests.control_cue(request)
	if cue.is_empty() or not access.is_valid():
		return {}
	if proposal.get("id") != cue.id or proposal.get("actorId") != request.actorId:
		return {}
	if proposal.get("revision") != request.get("revision", 0):
		return {}
	if proposal.get("reason") != "ok" or proposal.get("choiceId") == cue.fallback or Requests.should_halt(request):
		return {"state": "none"}
	for option in request.options:
		if option.id != proposal.get("choiceId"):
			continue
		if option.action != proposal.get("action") or option.get("targetId") != proposal.get("targetId"):
			return {}
		if option.action in ["stop", "idle"]:
			return {"state": "none"}
		var id: String = option.id
		var target: String = option.targetId
		var reason: Variant = access.call(id, target)
		if reason == "":
			return {"state": "preview", "choiceId": id, "targetId": target}
		return {"state": "blocked", "choiceId": id, "targetId": target,
			"blockReasonId": reason if Rules.valid_id(reason, 64) else "unavailable"}
	return {}
