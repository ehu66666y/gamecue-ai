extends SceneTree
## Exercise the scene, real 2D blockers, native controls and host effects.
const Shelter := preload("res://demo/lookout.tscn")
const Room := preload("res://demo/lookout_room.gd")
var demo
var w: Room
var checks := 0
var failures := 0
var report := {}


func _initialize() -> void:
	_run.call_deferred()


func check(value: bool, description: String) -> void:
	checks += 1
	if not value:
		failures += 1
		printerr("LOOKOUT FAIL  ", description)


func _wait(steps := 2) -> void:
	for i in steps:
		await physics_frame


func _key(code: Key, echo := false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	event.echo = echo
	root.push_input(event, true)


func _press_at(control: Control, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = control.get_global_rect().get_center()
	event.global_position = event.position
	event.pressed = down
	event.button_index = MOUSE_BUTTON_LEFT
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	root.push_input(event, true)


func _mouse(id: String, down: bool) -> void:
	_press_at(demo.buttons[id], down)


func _click(id: String) -> void:
	_mouse(id, true)
	_mouse(id, false)


func _layout() -> void:
	var placed := []
	for item in demo.buttons.values() + demo.labels.values():
		if not item.visible:
			continue
		var rect: Rect2 = item.get_global_rect()
		var ok: bool = demo.get_global_rect().grow(1).encloses(rect)
		for earlier in placed:
			ok = ok and not earlier.intersects(rect.grow(-1))
		var available := rect.size.x
		if item is Button:
			var style: StyleBox = item.get_theme_stylebox("normal")
			available -= style.get_margin(SIDE_LEFT) + style.get_margin(SIDE_RIGHT)
		var font: Font = item.get_theme_font("font")
		var px: int = item.get_theme_font_size("font_size")
		var used := font.get_string_size(item.text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		check(ok and used <= available + 1, "Visible, unclipped control %s at %s (%d / %d px)" %
			[item.name, demo.size, used, available])
		placed.append(rect)


func _responsive() -> void:
	var original: Vector2 = demo.size
	for dimensions in [Vector2(1000,600), Vector2(1067,600), Vector2(760,735), Vector2(600,810)]:
		demo.size = dimensions
		_layout()
		demo._press("language")
		_layout()
		demo._press("language")
	demo.size = original


func _raise() -> void:
	_key(KEY_R)
	await _wait(3)
	_key(KEY_W)
	await _wait(36)
	check(w.can_preview(), "Fresh sight after raising")


func _evidence() -> void:
	var ray := PhysicsRayQueryParameters2D.create(w.eye.global_position, w.umbrella.global_position, Room.BLOCKERS)
	var hit := w.get_world_2d().direct_space_state.intersect_ray(ray)
	check(hit.get("collider") == w.screen, "A real screen intercepts the sight ray")
	check(w.frame.items.is_empty() and w.heard.next == "listen" and w.heard.items.is_empty(), "Sound has no target")
	check(w.heard.cues[0].size() == 3 and w.heard.direction == "unknown", "Occluded sound is anonymous")
	check("umbrella" not in JSON.stringify(w.heard) and "bag" not in JSON.stringify(w.heard), "No names in audio")
	var blocked: int = w.heard.confidence
	report.blocked_sound = blocked
	_key(KEY_P)
	_key(KEY_C)
	_key(KEY_W, true)
	await _wait()
	check(not w.raised and w.ticket.is_empty() and w.applied == 0, "No auto-repeat or blind action")
	_click("screen")
	await _wait(36)
	check(w.get_world_2d().direct_space_state.intersect_ray(ray).is_empty(), "Raised screen clears ray")
	check(w.can_preview() and w.frame.items[0].id == Room.TARGET, "Sight creates one option")
	report.sight = w.frame.confidence
	var old := w.frame
	_key(KEY_L)
	await _wait()
	check(not w.current(old) and w.current(w.frame), "Earlier observation cannot serve as current proof")
	check(w.heard.next == "listen" and w.heard.confidence > blocked and w.heard.items.is_empty(),
		"A visible umbrella is never identified as a chime")
	check(w.heard.direction == "front" and w.heard.cues[0].size() == 3 and Room.TARGET not in JSON.stringify(w.heard),
		"Unobstructed chime supplies a coarse direction only")
	_key(KEY_A)
	await _wait(24)
	check(w.frame.reason == "glimpse" and w.frame.items.is_empty() and not w.can_preview(), "Far silhouette")
	_key(KEY_P)
	await _wait()
	check(w.ticket.is_empty(), "Glimpse cannot nominate a target")
	for i in 3:
		_key(KEY_D)
		await _wait(24)
	var sample: Dictionary = w.bag.sample(w.eye.global_position, Vector2.RIGHT, w.eye.sight_range)
	var sight := w.eye.see(sample, w.bag.global_position, true)
	check(not sight.is_empty() and not sight.item.is_empty(), "Private satchel is physically clear")
	check(w.frame.items.size() == 1 and "private_bag" not in JSON.stringify(w.frame),
		"The host excludes the private point even from a clear view")
	_key(KEY_F)
	await _wait()
	check(w.frame.reason == "last_seen" and w.frame.items.is_empty() and w.frame.memory_count == 1,
		"Looking away leaves only history")
	var start: int = w.frame.confidence
	_key(KEY_P)
	await _wait(96)
	check(w.ticket.is_empty() and w.frame.confidence < start and w.frame.confidence > 0,
		"Memory fades and cannot act")
	check(Room.TARGET not in JSON.stringify(w.frame), "History contains no remembered ID")
	_key(KEY_T)
	await _wait()
	check(w.frame.next == "abstain" and w.frame.memory_count == 0, "Expired history is forgotten")
	_key(KEY_F)
	await _wait()
	var revision := w.revision
	_key(KEY_H)
	await _wait()
	check(w.revision > revision and w.frame.items.is_empty() and w.frame.memory_count == 0, "Permission boundary")
	_key(KEY_H)
	await _wait()
	check(w.can_preview(), "Reauthorization requires a new live scan")


func _press_lifetime() -> void:
	await _raise()
	_click("preview")
	await _wait()
	check(w.ticket.get("state") == "preview" and w.applied == 0, "Native preview button has no effect")
	var old_token: String = w.ticket.get("token", "")
	var old_generation := w.umbrella.generation
	var old_revision := w.revision
	_mouse("confirm", true)
	_key(KEY_X)
	await _wait()
	check(w.umbrella.generation != old_generation and w.revision == old_revision and w.ticket.is_empty(),
		"Same public ID and revision cannot hide a placement change")
	_key(KEY_P)
	await _wait()
	_mouse("confirm", false)
	w.request("confirm", old_token)
	await _wait()
	check(w.ticket.get("state") == "preview" and w.ticket.get("token") != old_token and w.applied == 0,
		"A held press and an old token cannot confirm a replacement")
	_key(KEY_ESCAPE)
	await _wait()
	check(w.ticket.is_empty() and w.notice == "cancelled", "Esc withdraws preview")
	_key(KEY_P)
	await _wait(620)
	check(w.ticket.is_empty() and w.notice == "expired" and not w.opened, "Unconfirmed preview times out naturally")
	_key(KEY_P)
	await _wait(490)
	check(w.ticket.get("state") == "preview", "Late preview is still pending")
	_key(KEY_C)
	await _wait(155)
	check(w.ticket.is_empty() and w.notice == "expired" and not w.opened, "Confirmation cannot extend stale evidence")
	_key(KEY_P)
	await _wait()
	_key(KEY_C)
	await _wait()
	demo.notification(Node.NOTIFICATION_WM_WINDOW_FOCUS_OUT)
	await _wait(150)
	check(w.applied == 0 and w.notice == "cancelled", "Window focus loss withdraws pending action")


func _interruptions() -> void:
	var outcomes := []
	for key in [KEY_F, KEY_W, KEY_X, KEY_H, KEY_T, KEY_ESCAPE, KEY_R]:
		await _raise()
		_key(KEY_P)
		await _wait()
		var token: String = w.ticket.get("token", "")
		var epoch := w.epoch
		_key(KEY_C)
		await _wait(12)
		check(w.ticket.get("state") == "running" and not w.opened, "Confirmation leaves an interruption window")
		_key(key)
		w.request("confirm", token)
		await _wait(150)
		check(not w.opened and w.applied == 0 and w.ticket.is_empty(), "No delayed action after " + OS.get_keycode_string(key))
		if key == KEY_R:
			check(w.epoch > epoch and w.frame.memory_count == 0, "New save discards old permission and history")
		else:
			check(w.ledger.receipt(Room.ACTOR, token).get("state") in ["cancelled","failed"], "Closed receipt")
		outcomes.append(w.notice if key != KEY_R else "reset")
	report.interruptions = outcomes


func _revalidate() -> void:
	# Change the world out of band, between observation and button-down.
	await _raise()
	_key(KEY_P)
	await _wait()
	w.umbrella.hide()
	_key(KEY_C)
	await _wait()
	check(w.ticket.is_empty() and not w.opened and w.result.get("state") in ["blocked", "cancelled"],
		"Confirmation checks live visibility")
	await _raise()
	_key(KEY_P)
	await _wait()
	w.umbrella.position.x += 4
	_key(KEY_C)
	await _wait()
	check(w.ticket.is_empty() and w.applied == 0 and w.frame.items.size() == 1,
		"A moved but still visible target needs a fresh preview")
	await _raise()
	_key(KEY_P)
	await _wait()
	var old_generation := w.umbrella.generation
	w._replace()
	w.umbrella.generation = old_generation
	_key(KEY_C)
	await _wait()
	check(w.ticket.is_empty() and not w.opened and w.notice == "replaced",
		"Even reuse of the same ID and generation cannot transfer a press to a different object")
	await _raise()
	_key(KEY_P)
	await _wait()
	_key(KEY_C)
	await _wait(30)
	w.umbrella.verbs.clear()
	await _wait(145)
	check(w.applied == 0 and w.result.get("state") == "failed", "A removed verb prevents settlement")
	await _raise()
	_key(KEY_P)
	await _wait()
	_key(KEY_C)
	await _wait()
	var step := float(Room.TICKS) / Engine.physics_ticks_per_second
	for i in 160:
		if w.ticket.is_empty() or w.tick + 1 == w.ticket.due and w._fraction + step >= 1.0:
			break
		await physics_frame
	var due: int = w.ticket.get("due", -1)
	_key(KEY_ESCAPE)
	await _wait(3)
	check(w.applied == 0 and w.result.get("state") == "cancelled" and w.result.tick == due,
		"Esc wins on the settlement tick")


func _success() -> void:
	await _raise()
	_click("preview")
	await _wait(25)
	check(w.ticket.get("state") == "preview" and w.applied == 0, "Wait for the player")
	var token: String = w.ticket.get("token", "")
	_click("confirm")
	await _wait()
	w.request("confirm", token)
	await _wait(166)
	_key(KEY_C)
	_key(KEY_P)
	await _wait()
	check(w.opened and w.applied == 1 and not w.umbrella.enabled, "Exactly one host effect")
	check(w.result.get("state") == "succeeded" and w.ledger.receipt(Room.ACTOR, token) == w.result, "Verified receipt")
	check(w.frame.items.is_empty() and w.frame.memory_count == 0, "Spent target removed")
	report.effects = w.applied


func _round_trip() -> void:
	var cabin := preload("res://demo/cabin.tscn").instantiate()
	root.add_child(cabin)
	await _wait()
	cabin._menu(9)
	cabin._toggle(1)
	for attempt in 2:
		if attempt == 0:
			cabin.controls.preset3.pressed.emit()
			await _wait()
			cabin.controls.go.button_down.emit()
			check(cabin.turns.can_confirm(), "Start with a pending Rain House preview")
		else:
			cabin.controls.language.pressed.emit()
			cabin.input.text = "draft"
			cabin.input.text_changed.emit("draft")
		var line: String = cabin.input.text
		var epoch: int = cabin.w.epoch
		var tick: int = cabin.w.tick
		_press_at(cabin.controls.lookout, true)
		_press_at(cabin.controls.lookout, false)
		await _wait()
		demo = cabin.find_child("RainShelter", true, false)
		check(is_instance_valid(demo) and demo.is_visible_in_tree() and demo.en == cabin.en,
			"Launch Rain Shelter from the cabin button in the cabin language")
		if not is_instance_valid(demo):
			break
		w = demo.room
		_key(KEY_W)
		await _wait(36)
		_key(KEY_P)
		await _wait()
		_key(KEY_C)
		await _wait()
		check(w.ticket.get("state") == "running" and not cabin.turns.can_confirm() and cabin.w.tick == tick,
			"Cabin clock and controls suspended while the shelter is live")
		_click("home")
		check(w.ticket.is_empty() and w.applied == 0 and w.notice == "cancelled",
			"Leaving immediately withdraws an in-flight action")
		await _wait(4)
		check(not is_instance_valid(demo) and cabin.is_visible_in_tree() and cabin.w.tick > tick,
			"Return to the same live room, with no second shelter")
		cabin.controls.go.pressed.emit()
		check(cabin.w.epoch == epoch and not cabin.w.wet and cabin.scene_turns and cabin.input.text == line and
			not cabin.w.moving and cabin.w.inventory.is_empty() and not cabin.turns.can_confirm(),
			"No old press or new save across navigation, and the room, draft and policy survive")
	cabin.free()


func _run() -> void:
	var previous_size := root.content_scale_size
	var previous_aspect := root.content_scale_aspect
	demo = Shelter.instantiate()
	root.add_child(demo)
	w = demo.room
	await _wait()
	_layout()
	var english: bool = demo.en
	_click("language")
	check(demo.en != english, "Language button")
	_layout()
	_click("language")
	_responsive()
	await _evidence()
	await _press_lifetime()
	await _interruptions()
	await _revalidate()
	await _success()
	demo.free()
	await _round_trip()
	check(root.content_scale_size == previous_size and root.content_scale_aspect == previous_aspect, "Window settings restored")
	report.checks = checks
	report.failures = failures
	print("GAMECUE_LOOKOUT ", JSON.stringify(report))
	quit(1 if failures else 0)
