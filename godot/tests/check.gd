extends SceneTree

var client: Node
var failures := 0
var checks := 0
var callbacks := 0


func _initialize() -> void:
	_run.call_deferred()


func verify(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		printerr("FAIL: " + message)


func _run() -> void:
	client = root.get_node_or_null("GameCueAI")
	verify(client != null, "Plugin autoload is missing")
	if client == null:
		quit(1)
		return
	verify(client.load_pack("res://data/ferry.json") == OK, "Read content pack")
	verify(client.load_pack("res://missing.json") != OK, "Missing file rejected")
	var cue: Dictionary = client.get_cue("ferry.ask")
	verify(cue.size() > 0, "Failed loads preserve the previous content")
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		await _test_bridge(cue, args)
	else:
		await _test_local(cue)
	await process_frame
	print("GAMECUE_GODOT checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)


func _test_local(cue: Dictionary) -> void:
	var output: Dictionary = await client.run_cue(cue)
	verify(output.tier == "offline" and output.text == cue.fallback, "Default with no provider")
	client.configure_local(_generate, _embed)
	output = await client.run_cue(cue)
	verify(output.tier == "generate" and output.text == "五点。", "Auto selected generator")
	output = await client.run_cue(cue, "intent")
	verify(output.tier == "intent" and output.routeId == "time", "Manual intent ceiling")
	client.tier = "offline"
	output = await client.run_cue(cue, "generate")
	verify(output.tier == "offline", "A caller cannot raise the deployment tier")
	client.tier = "auto"
	client.configure_local(_unsafe, _embed)
	output = await client.run_cue(cue)
	verify(output.tier == "intent" and output.generationFailure == "invalidOutput", "Reject markup")
	verify(output.text == cue.routes[0].text, "Reviewed line comes from game data")
	client.configure_local(Callable(), _ambiguous)
	output = await client.run_cue(cue)
	verify(output.tier == "offline" and output.reason == "lowConfidence", "Refuse ties")
	client.configure_local(_unsafe)
	var action := {"id": "act", "kind": "choice", "options": [
		{"id": "wait", "label": "等待"}, {"id": "go", "label": "上船"}], "fallback": "wait"}
	output = await client.run_cue(action)
	verify(output.choiceId == "wait" and output.text == null, "Whitelisted actions only")
	action.options[1].id = "wait"
	output = await client.run_cue(action)
	verify(output.is_empty(), "Reject duplicate choices")
	var broken := cue.duplicate(true)
	broken.routes[0].text = "<bad>"
	output = await client.run_cue(broken)
	verify(output.is_empty(), "Invalid reviewed content")
	var untouched: Dictionary = client.get_cue("ferry.ask")
	verify(untouched.routes[0].text == cue.routes[0].text, "Pack snapshot")
	client.configure_local(_stall, _embed)
	client.timeout_ms = 500
	output = await client.run_cue(cue)
	verify(output.generationFailure == "timeout" and output.tier == "intent", "Single-deadline fallback")
	client.configure_local(_stall)
	client.reply_ready.connect(_on_reply)
	_cancel_and_test_busy(cue)
	output = await client.run_cue(cue)
	verify(output.is_empty() and callbacks == 0, "No cancelled result emitted")
	client.configure_local(_generate)
	output = await client.run_cue(cue)
	verify(callbacks == 1 and output.text == "五点。", "Reuse after cancellation")
	client.configure_local()
	var scene := load("res://demo/ferry.tscn") as PackedScene
	var ferry := scene.instantiate()
	root.add_child(ferry)
	await process_frame
	var buttons := ferry.find_children("*", "Button", false, false)
	verify(buttons.size() == 6, "Five ferry controls and a cabin switch")
	if buttons.size() == 6:
		ferry.call("_language", false)
		verify(buttons[5].text == "雨夜小屋" and buttons[5].pressed.is_connected(ferry._open_cabin), "Return to Rain House")
		buttons[0].pressed.emit()
		await process_frame
		verify(ferry.get("_answer").text == cue.routes[0].text and "预设问题" in ferry.get("_status").text,
			"Button selects the authored first-boat line without a provider")
		await ferry.call("_ask", "头班船几点开？还是别说了")
		verify(ferry.get("_answer").text == cue.fallback, "No partial match for an edited question")
		buttons[4].pressed.emit()
		await process_frame
		buttons[1].pressed.emit()
		await process_frame
		verify(ferry.get("_answer").text == client.get_cue("ferry.ask").routes[1].text and "Authored" in ferry.get("_status").text,
			"Language switch binds the English fare line")
		await ferry.call("_ask", "过河多少钱？")
		verify(ferry.get("_answer").text == client.get_cue("ferry.ask").fallback, "Old language binding is gone")
		verify(client.get_cue("ferry.ask").language == "en", "Localized pack was loaded")
		var bad := cue.duplicate(true)
		bad.language = "en\nBad"
		verify((await client.run_cue(bad)).is_empty(), "Reject invalid language tag")
	ferry.queue_free()


func _cancel_and_test_busy(cue: Dictionary) -> void:
	await process_frame
	var second: Dictionary = await client.run_cue(cue)
	verify(second.reason == "busy", "Concurrent calls do not queue")
	client.cancel_current()


func _on_reply(_value: Dictionary) -> void:
	callbacks += 1


func _generate(query: Dictionary, deliver: Callable) -> void:
	verify(not query.has("routes") and not query.has("fallback") and query.max_tokens == 48, "Private content omitted")
	deliver.call("五点。")


func _unsafe(_query: Dictionary, deliver: Callable) -> void:
	deliver.call("<think>discard</think>")


func _stall(_query: Dictionary, _deliver: Callable) -> void:
	pass


func _embed(texts: PackedStringArray, deliver: Callable) -> void:
	verify(texts.size() == 4, "Input plus three labels")
	deliver.call([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]])


func _ambiguous(_texts: PackedStringArray, deliver: Callable) -> void:
	deliver.call([[1, 0], [1, 0], [1, 0], [0, 1]])


func _test_bridge(cue: Dictionary, args: PackedStringArray) -> void:
	verify(client.configure_bridge(int(args[0]), OS.get_environment("GAMEAI_TOKEN")), "Configure bridge")
	var output: Dictionary = await client.run_cue(cue)
	verify(output.tier == args[1], "Bridge expected %s, got %s" % [args[1], str(output)])
	if args[1] == "generate":
		verify(output.text == "船随潮走。", "UTF-8 round trip")
		output = await client.run_cue(cue, "intent")
		verify(output.tier == "intent" and output.text == cue.routes[0].text, "Force intent tier")
	elif args[1] == "intent":
		verify(output.text == cue.routes[0].text, "Routed response")
	else:
		verify(output.text == cue.fallback and output.reason == args[2], "Bridge failure returned " + str(output))
		if args[2] == "unavailable":
			verify(output.elapsedMs < 1100, "Offline service must not consume the generation budget")
			print("Missing bridge fallback in ", output.elapsedMs, " ms")
	output = await client.run_cue(cue, "offline")
	verify(output.tier == "offline" and output.text == cue.fallback, "No HTTP when offline")
