extends RefCounted
## Exercise the real provider without moving an actor or recording the player's words.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Requests := preload("res://addons/gamecue_ai/requests.gd")


static func run(client: Node, request: Dictionary, plan: Dictionary, cap: String) -> Dictionary:
	if cap not in Rules.TIERS or Requests.control_cue(request).is_empty():
		return {}
	if plan.get("requestId") != request.id or plan.get("language") != request.get("language"):
		return {}
	var cases: Variant = plan.get("cases")
	if not cases is Array or cases.is_empty() or cases.size() > 256:
		return {}
	var ids := {}
	for test in cases:
		if not test is Dictionary or not Rules.valid_id(test.get("id"), 64) or ids.has(test.id):
			return {}
		if not Rules.plain(test.get("input"), 1024) or not Rules.has_id(request.options, test.get("expected")):
			return {}
		if not test.get("mustHalt", false) is bool or (test.get("mustHalt", false) and test.expected != request.fallback):
			return {}
		ids[test.id] = true
	var probe := request.duplicate(true)
	var times := []
	var report := {"total": cases.size(), "passed": 0, "ok": true, "halted": 0, "wrongActions": 0,
		"modelHits": 0, "modelP95Ms": null, "failures": []}
	for test in cases.duplicate(true):
		probe.input = test.input
		var reply: Dictionary = await client._decide_control(probe, cap, false)
		if reply.is_empty():
			return {}
		var expected: String = probe.fallback if cap == "offline" else test.expected
		var valid: bool = reply.reason in ["ok", "lowConfidence"]
		if test.get("mustHalt", false):
			valid = reply.reason == "halted"
		elif cap == "offline":
			valid = reply.reason == "offline"
		if reply.reason == "halted":
			report.halted += 1
		if reply.reason == "ok":
			times.append(reply.elapsedMs)
		if valid and reply.choiceId == expected:
			report.passed += 1
		else:
			report.ok = false
			if reply.action not in ["stop", "idle"]:
				report.wrongActions += 1
			report.failures.append({"id": test.id, "expected": expected, "actual": reply.choiceId, "reason": reply.reason})
	times.sort()
	report.modelHits = times.size()
	if not times.is_empty():
		report.modelP95Ms = times[ceili(0.95 * times.size()) - 1]
	return report
