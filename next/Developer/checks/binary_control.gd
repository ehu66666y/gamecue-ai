extends SceneTree
## Synthetic CPU vectors through the public specialist callback. No native model or service.

const Client := preload("res://addons/gamecue_ai/client.gd")
const Classifier := preload("res://addons/gamecue_ai/specialists.gd")
var failed := false
var checked := 0


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, label: String) -> void:
	checked += 1
	if not ok:
		failed = true
		push_error(label)


static func _encode(text: String, slots: PackedInt32Array, _expiry: int) -> Array:
	if slots.size() != 1 or slots[0] != 0:
		return []
	if text == "Uncertain":
		return [[0.0, 1.0]]
	return [[1.0, 0.0]] if "gate" in text or "门" in text else [[-1.0, 0.0]]


func _run() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://gamecue/profile.json"))
	var task: Dictionary = data.tasks["yard.gate"]
	_check(task.labels == ["rest", "approach"], "fallback ID independent of authored order")
	_check(task.heads[0].keys() == ["direct"], "one calibrated head")
	var client := Client.new()
	root.add_child(client)
	var configured := client.configure_specialists(data, data.models, _encode)
	_check(configured, "configure binary profile")
	if not configured:
		quit(1)
		return
	for item: Array in [
		["en", "Walk over to the gate.", "auto", "approach", "ok"],
		["en", "Hold your position.", "auto", "rest", "lowConfidence"],
		["en", "Uncertain", "auto", "rest", "lowConfidence"],
		["en", "STOP, forget the gate.", "auto", "rest", "halted"],
		["en", "Not now, walk to the gate.", "auto", "rest", "halted"],
		["en", "Walk to the gate.", "review", "rest", "reviewUnavailable"],
		["zh-CN", "请往院门方向走。", "auto", "approach", "ok"],
		["zh-CN", "停下，别去院门了。", "auto", "rest", "halted"],
		["zh-CN", "先别走到门口。", "auto", "rest", "halted"],
		["zh-CN", "留在原地。", "auto", "rest", "lowConfidence"],
		["zh-CN", "去院门。", "fast", "approach", "ok"]]:
		var request: Dictionary = task.plans[item[0]].binding.duplicate(true)
		request.merge({"id":"yard.gate", "language":item[0], "input":item[1],
			"fallback":"rest", "revision":checked})
		var reply: Dictionary = await client.specialize(request, item[2], 1500)
		var active: bool = item[3] == "approach"
		_check(reply.get("choiceId") == item[3] and reply.get("reason") == item[4], str(item) + str(reply))
		_check(reply.get("requiresConfirmation") == active, "must retain host confirmation")
		_check(reply.get("action") == ("walk" if active else "idle"), "authored action")
		_check(reply.get("targetId") == ("gate" if active else null), "authored target")
	for fault in ["answer", "extra_head", "moving_fallback", "no_fallback", "policy"]:
		var bad: Dictionary = data.duplicate(true)
		var altered: Dictionary = bad.tasks["yard.gate"]
		match fault:
			"answer": altered.kind = "answer"
			"extra_head": altered.heads[0].gate = altered.heads[0].direct
			"moving_fallback": altered.plans.en.binding.options[1].action = "walk"
			"no_fallback": altered.plans.en.binding.options[1].id = "other"
			"policy": altered.plans.en.policy = "recover"
		_check(not Classifier.new().load_profile(bad, data.models), "refuse " + fault)
	var multi: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://multi.json"))
	_check(Classifier.new().load_profile(multi, multi.models), "legacy multi-option profile")
	var mixed: Dictionary = data.duplicate(true)
	mixed.tasks.merge(multi.tasks)
	_check(Classifier.new().load_profile(mixed, mixed.models), "mixed task profile")
	client.queue_free()
	await process_frame
	if not failed:
		print("DIRECT_CONTROL_OK ", checked)
	quit(1 if failed else 0)
