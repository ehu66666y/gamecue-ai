extends SceneTree
## Replay recorded suggestions. No model, player logs or world write access.
const Access := preload("res://addons/gamecue_ai/control_access.gd")
const Requests := preload("res://addons/gamecue_ai/requests.gd")


func _night(_choice: String, target: String) -> String:
	return "inn.locked" if target == "inn_gate" else ""


func _initialize() -> void:
	var rows: Array = JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	var counts := {"blocked": 0, "preview": 0, "none": 0}
	for row in rows:
		var r: Dictionary = row.request
		var proposal := Requests.control_reply(r, {"choiceId": row.actual, "reason": row.reason,
			"source": "model", "tier": "intent"})
		var state := Access.assess(r, proposal, _night)
		var correct: bool = state.get("state") == row.state and not state.has("action") and not state.has("pace")
		if row.state == "blocked":
			correct = correct and state.get("targetId") == "inn_gate" and state.get("blockReasonId") == "inn.locked"
		if row.state == "preview":
			correct = correct and state.get("targetId") == "dock_end"
		if row.state != "none":
			correct = correct and state.get("choiceId") == row.actual
			var unknown := Access.assess(r, proposal, func(_id, _target): return null)
			correct = correct and unknown.get("state") == "blocked" and unknown.get("blockReasonId") == "unavailable"
			var tampered := proposal.duplicate()
			tampered.targetId = "other"
			correct = correct and Access.assess(r, tampered, _night).is_empty()
		proposal.revision -= 1
		correct = correct and Access.assess(r, proposal, _night).is_empty()
		if not correct:
			push_error("Access mismatch at " + row.id)
			quit(1)
			return
		counts[row.state] += 1
	print("GAMECUE_NIGHT " + JSON.stringify(counts))
	quit(0)
