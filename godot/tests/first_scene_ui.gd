extends SceneTree
## Godot 4.8 --headless --script res://tests/first_scene_ui.gd
## Use real GUI events. Clicking a canopy leaves focus on the confirm button.
const FirstScene := preload("res://addons/gamecue_ai/examples/first_scene/first_scene.gd")
var scene := preload("res://addons/gamecue_ai/examples/first_scene/first_scene.tscn").instantiate() as FirstScene
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", reason)


func _click(name: String) -> void:
	var button: Button = scene.buttons[name]
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = button.get_global_rect().get_center()
		event.global_position = event.position
		event.pressed = down
		root.push_input(event, true)


func _key(code: Key, down: bool, shift := false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.shift_pressed = shift
	event.pressed = down
	root.push_input(event, true)


func _accept(code: Key, down: bool) -> void:
	if code != KEY_NONE:
		_key(code, down)
		return
	var event := InputEventJoypadButton.new()
	event.button_index = JOY_BUTTON_A
	event.pressed = down
	root.push_input(event, true)


func _run() -> void:
	root.add_child(scene)
	await process_frame
	# A host may map a gamepad to ui_accept. Keep any existing bindings.
	var pad := InputEventJoypadButton.new()
	pad.button_index = JOY_BUTTON_A
	var added := not InputMap.action_has_event("ui_accept", pad)
	if added:
		InputMap.action_add_event("ui_accept", pad)
	for code in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_NONE]:
		_click("reset")
		_click("red")
		for i in 2:
			_key(KEY_TAB, true, true)
			_key(KEY_TAB, false, true)
		_check(scene.buttons.confirm.has_focus() and scene.order.target == "red", "focus on red preview")
		var original: String = scene.order.token
		_accept(code, true)
		await process_frame
		_click("blue_canopy")
		_check(scene.order.token != original and scene.order.target == "blue" and
			scene.buttons.confirm.has_focus(), "canopy replaces preview without moving focus")
		await process_frame
		_accept(code, false)
		_check(scene.held == "" and scene.order.state == "preview", "old press confirmed replacement %s" % code)
		_accept(code, true)
		_accept(code, false)
		_check(scene.held == "blue" and scene.order.state == "succeeded", "fresh confirmation %s" % code)
	if added:
		InputMap.action_erase_event("ui_accept", pad)
	_click("reset")
	_click("red")
	scene.buttons.confirm.grab_focus()
	_key(KEY_ENTER, true)
	_click("red_canopy")
	_key(KEY_ENTER, false)
	_check(scene.held == "" and scene.order.state == "preview", "reselecting red still needs fresh consent")
	_key(KEY_ENTER, true)
	_key(KEY_ESCAPE, true)
	_key(KEY_ESCAPE, false)
	_key(KEY_ENTER, false)
	_check(scene.held == "" and scene.order.state == "cancelled", "Escape while confirming")
	_click("reset")
	_click("near")
	_click("breakfast")
	_click("swap")
	_click("confirm")
	_check(scene.held == "" and scene.order.reason == "moved", "movement guard")
	_click("near")
	_click("confirm")
	_check(scene.held == "blue" and scene.order.state == "succeeded", "mouse confirmation")
	print("GAMECUE_FIRST_SCENE_UI checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
