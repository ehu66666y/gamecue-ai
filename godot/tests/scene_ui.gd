extends SceneTree
## Godot 4.8 --headless --script res://tests/scene_ui.gd [-- --scene-turns]
## Exercise the live room controls and Studio without saving a room or a trace.
const Room := preload("res://demo/cabin.gd")
const Studio := preload("res://addons/gamecue_ai/studio.gd")
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")
var cabin := preload("res://demo/cabin.tscn").instantiate() as Room
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", reason)


func _menu_selection(expected: int) -> void:
	cabin.menu.about_to_popup.emit()
	var popup := cabin.menu.get_popup()
	for id in [6, 7, 8, 9]:
		var index := popup.get_item_index(id)
		_check(index >= 0 and popup.is_item_checked(index) == (id == expected),
			"Rain House menu item %d, selection %d" % [id, expected])


func _select(id: int) -> void:
	cabin.menu.get_popup().id_pressed.emit(id)


func _ask(text: String) -> void:
	cabin.input.text = text
	cabin.input.text_submitted.emit(text)
	await process_frame


func _preview(target: String) -> bool:
	return cabin.w.current.get("state") == "preview" and cabin.w.current.get("target") == target \
		and not cabin.controls.go.disabled and not cabin.w.moving


func _room() -> Dictionary:
	var from_flag := "--scene-turns" in OS.get_cmdline_user_args()
	_check(cabin.scene_turns == from_flag and (cabin.turns.planner is SceneTurns) == from_flag,
		"Scene requires a flag or explicit menu selection")
	_menu_selection(9 if from_flag else -1)
	if from_flag:
		_select(9)
	if not cabin.en:
		cabin.controls.language.pressed.emit()
	await _ask("Bring the red umbrella")
	_check(_preview("cabin.red") and cabin._turn_record().policy == "refined", "standard remains the default")
	var previous: String = cabin.w.current.get("token", "")
	cabin.controls.go.button_down.emit()
	_select(9)
	_menu_selection(9)
	_check(cabin.turns.planner is SceneTurns and cabin.turns.trace.is_empty() and cabin.controls.go.disabled,
		"switch into Scene clears the old preview and trace")
	await _ask("Bring the blue umbrella")
	cabin.controls.go.pressed.emit()
	_check(_preview("cabin.blue") and previous != cabin.w.current.get("token"), "old press cannot confirm Scene")
	var trace := cabin._turn_record()
	_check(trace.get("policy") == "scene" and trace.get("requires_confirmation") == true and
		trace.get("target") == "cabin.blue", "export labels the Scene preview")
	cabin.controls.go.button_down.emit()
	cabin.input.text = ""
	cabin.input.text_changed.emit("")
	cabin.controls.go.pressed.emit()
	_check(not cabin.turns.can_confirm() and not cabin.w.moving, "erasing the line revokes consent")
	await _ask("Bring the red umbrella")
	_check(_preview("cabin.red"), "fresh preview after erasing")
	cabin.controls.go.button_down.emit()
	for tick in 901:
		cabin.w.step(1.0 / 60)
	cabin._physics_process(1.0 / 60)
	cabin.controls.go.pressed.emit()
	_check(cabin.w.current.get("reason") == "expired" and cabin.controls.go.disabled and
		cabin.w.inventory.is_empty(), "expired press cannot act")
	await _ask("Bring the red umbrella")
	_check(_preview("cabin.red"), "next input works after expiration")
	cabin.controls.go.button_down.emit()
	_select(9)
	_menu_selection(-1)
	await _ask("Bring the blue umbrella")
	cabin.controls.go.pressed.emit()
	_check(_preview("cabin.blue"), "release across Scene to standard cannot act")
	_select(9)
	cabin.controls.language.pressed.emit()
	_menu_selection(9)
	var popup := cabin.menu.get_popup()
	_check("场景理解" in popup.get_item_text(popup.get_item_index(9)), "localized Scene item")
	await _ask("把红伞递给我")
	_check(_preview("cabin.red"), "localized Scene preview")
	cabin.controls.go.button_down.emit()
	cabin.controls.go.pressed.emit()
	_check(cabin.w.current.get("state") == "running", "fresh press starts the requested action")
	_select(8)
	_menu_selection(8)
	_check(not cabin.w.moving and cabin.w.inventory.is_empty() and not cabin.scene_turns,
		"switching to Grounded stops a running action")
	await _ask("把红伞递给我")
	_check(cabin._turn_record().policy == "grounded" and trace.policy == "scene", "old trace remains independent")
	_select(9)
	cabin.controls.reset.pressed.emit()
	cabin.controls.camp.pressed.emit()
	for tick in 210:
		cabin._physics_process(1.0 / 60)
	_check(cabin.camp.path.state == "boundary" and not cabin.controls.go.disabled, "delivery awaits consent")
	cabin.controls.go.pressed.emit()
	_check(cabin.camp.path.state == "boundary", "delivery requires a fresh press")
	cabin.controls.go.button_down.emit()
	cabin.input.text_changed.emit("换")
	cabin.controls.go.pressed.emit()
	_check(not cabin.camp.active() and not cabin.camp.delivered, "typing revokes the delivery press")
	return trace


func _click(button: Button) -> void:
	await process_frame
	_check(button.is_visible_in_tree() and not button.disabled, "accessible control " + str(button.name))
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = button.get_global_rect().get_center()
		event.global_position = event.position
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)
		await process_frame


func _studio(record: Dictionary) -> void:
	var panel := Studio.new()
	panel.zh = false
	root.add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	await process_frame
	_check(panel._policy() == "refined", "Studio default unchanged")
	var loaded := panel.load_trace_json(JSON.stringify(record, "", true, true))
	_check(loaded and panel._policy() == "scene" and panel.runtime is SceneTurns, "Studio imports Scene as Scene")
	if not loaded:
		return
	panel.replay()
	_check(panel.comparison.get("target") == "cabin.blue" and panel.comparison.get("policy") == "scene"
		and "Scene" in panel.summary.text, "local replay preserves Scene and the visible target")
	for box in [panel.experimental, panel.scoped, panel.grounded, panel.scene_turns]:
		await _click(box)
		var selected := 0
		for option in [panel.experimental, panel.scoped, panel.grounded, panel.scene_turns]:
			selected += int(option.button_pressed)
		_check(selected == 1 and box.button_pressed and panel.comparison.get("policy") == panel._policy(),
			"Studio policy is exclusive and replays " + str(box.name))
		_check(panel.reuse_votes.disabled == (box != panel.scene_turns), "no cross-policy votes")
	panel._locale()
	_check("场景理解" in panel.summary.text and "场景理解" in panel.scene_turns.text, "localized Scene summary")
	var invalid := record.duplicate(true)
	invalid.context.offered = "yes"
	_check(not panel.load_trace_json(JSON.stringify(invalid)) and panel.original.policy == "scene",
		"malformed Scene context rejected without replacing the trace")
	panel.prompt.text = "Bring the red umbrella"
	panel.prompt.text_changed.emit(panel.prompt.text)
	_check(panel.find_child("Save", true, false).disabled, "edited input cannot export the old Scene result")
	await _click(panel.find_child("Inspect", true, false))
	_check(panel.original.policy == "scene" and panel.original.target == "cabin.red", "inspect the edited Scene input")
	await _click(panel.scene_turns)
	_check(panel._policy() == "refined" and panel.comparison.get("policy") == "refined", "opt back out")


func _draft_and_single_target() -> void:
	# The menu, settings and dialogue share a room. None of them owns text
	# composition. These cases also guard old policies in existing projects.
	for mode in 5:
		cabin._reset()
		cabin._set_policy(mode == 1, mode == 2, mode == 3, mode == 4)
		if cabin.en:
			cabin._language()
		cabin.controls.preset0.pressed.emit()
		cabin.controls.preset3.pressed.emit()
		_check(_preview("cabin.red"), "Chinese shortcut must use the player's position, policy %d" % mode)
		cabin.controls.go.button_down.emit()
		cabin.input.text = "带我去门口"
		cabin.input.text_changed.emit(cabin.input.text)
		_select(0)
		_check(cabin.controls.go.disabled and cabin.turns.composing, "menu preserves the draft %d" % mode)
		cabin._toggle(1)
		cabin.controls.go.pressed.emit()
		_check(cabin.controls.go.disabled and not cabin.w.moving and cabin.w.inventory.is_empty(),
			"menu and settings cannot restore old consent %d" % mode)
		cabin._reset()
		cabin.controls.preset0.pressed.emit()
		cabin.controls.preset0.pressed.emit()
		_check(_preview("cabin.blue"), "Chinese shortcut must use the companion's position %d" % mode)
		cabin.controls.go.pressed.emit()
		_check(_preview("cabin.blue"), "unpaired release discarded %d" % mode)
		cabin.controls.go.button_down.emit()
		cabin.controls.go.pressed.emit()
		for tick in 240:
			cabin._physics_process(1.0 / 60.0)
		_check(cabin.w.inventory == ["cabin.blue"], "confirmed single delivery %d" % mode)
		if mode >= 3:
			cabin.controls.preset0.pressed.emit()
			_check(cabin.w.current.get("state") == "clarify" and cabin.controls.go.disabled,
				"single remaining item is selectable after clarification %d" % mode)
			cabin.controls.object0.pressed.emit()
			_check(_preview("cabin.red"), "fresh pointing selects the remaining object %d" % mode)
	cabin._reset()


func _renewal() -> void:
	cabin._reset()
	cabin._set_policy(false, false, false, true)
	cabin.controls.preset0.pressed.emit()
	var offer: String = cabin.w.current.token
	for i in 880:
		cabin.w.step(1.0 / 60.0)
	cabin.controls.object0.pressed.emit()
	_check(_preview("cabin.red") and offer != cabin.w.current.token, "late answer gets a fresh ticket")
	_check(cabin.w.book.receipt("mei", offer).get("state") == "cancelled", "old offer is closed")
	cabin.controls.go.button_down.emit()
	cabin.controls.go.pressed.emit()
	for i in 240:
		cabin._physics_process(1.0 / 60.0)
	_check(cabin.w.inventory == ["cabin.red"], "answer on the last second has time to finish")
	cabin._reset()
	cabin.controls.preset0.pressed.emit()
	cabin.w.step(1.0 / 60.0)
	cabin.w.objects["cabin.red"].generation += 1
	cabin.controls.object0.pressed.emit()
	_check(not cabin.turns.can_confirm(), "renewal cannot select a replacement")
	cabin._reset()
	cabin._camp()
	for i in 210:
		cabin._physics_process(1.0 / 60.0)
	cabin.controls.go.button_down.emit()
	cabin.controls.go.pressed.emit()
	for i in 70:
		cabin._physics_process(1.0 / 60.0)
	cabin._language()
	_check(cabin.camp.delivered, "language keeps the current delivery")
	cabin._reset()
	cabin._language()
	cabin._camp()
	_check(cabin.camp.active() and not cabin.camp.delivered, "reset clears delivery even across locales")
	cabin._stop()
	cabin._reset()
	cabin.w.tick = 3600
	cabin._camp()
	cabin._stop()
	cabin._language()
	cabin._camp()
	_check(cabin.camp.active(), "a new clock cannot inherit a future cooldown")
	cabin._reset()


func _run() -> void:
	root.content_scale_size = Vector2i(1000, 600)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.add_child(cabin)
	await process_frame
	var trace := await _room()
	_draft_and_single_target()
	_renewal()
	cabin.queue_free()
	await process_frame
	if not trace.get("context", {}).is_empty():
		await _studio(trace)
	else:
		_check(false, "missing room trace for Studio")
	print("GAMECUE_SCENE_UI checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)
