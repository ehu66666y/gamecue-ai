extends SceneTree

const Scene := preload("res://samples/umbrella_counter.tscn")
const Counter := preload("res://samples/umbrella_counter.gd")
var checks := 0
var failed := false
var vp: SubViewport
var ui: Counter


func _init() -> void:
	_run.call_deferred()


func need(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		push_error(label)
		failed = true


func _mouse(button: Button, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = button.get_global_rect().get_center()
	event.button_index = MOUSE_BUTTON_LEFT
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	event.pressed = down
	vp.push_input(event, true)


func click(key: String) -> void:
	var button: Button = ui.buttons[key]
	need(not button.disabled, "enabled " + key + " in " + ui.world.state)
	var writes := ui.world.writes
	_mouse(button, true)
	need(ui.world.writes == writes, "no write on press " + key)
	_mouse(button, false)


func _geometry() -> void:
	var bounds := Rect2(Vector2.ZERO, Vector2(vp.size)).grow(0.5)
	var regions: Array[Rect2] = []
	var detail := ui.world.state + " " + str(vp.size)
	for key: String in Counter.Layout.BOXES:
		if key == "street":
			continue
		var node: Control = ui.line if key == "input" else ui.buttons.get(key, ui.labels.get(key))
		var box := ui._box(key)
		var actual := node.get_rect()
		need(box.grow(0.5).encloses(actual), "%s %s %s vs %s" % [detail, key, box, actual])
		need(bounds.encloses(node.get_global_rect()), "outside " + key)
		for other: Rect2 in regions:
			if other.intersects(actual):
				need(false, "overlap " + key)
		regions.append(actual)
	var visible: Array[Rect2] = []
	for id: String in ui.captions:
		var label: Label = ui.captions[id]
		if not label.visible:
			need(label.text.is_empty() and not ui.sprites[id].visible, "clear hidden name " + id)
			continue
		need(ui._box("street").encloses(label.get_rect()), "caption inside counter " + id)
		need(label.get_combined_minimum_size().x <= 156, "caption fits " + id)
		for old: Rect2 in visible:
			need(not old.intersects(label.get_rect()), "disjoint caption " + id)
		visible.append(label.get_rect())
		if ui.sprites[id].visible:
			var sprite: Sprite2D = ui.sprites[id]
			need(is_equal_approx(sprite.position.x, label.get_rect().get_center().x), "spatial alignment " + id)
			need(ui._box("street").encloses(Rect2(sprite.position - sprite.region_rect.size / 2,
					sprite.region_rect.size)), "sprite in bounds " + id)


func _exercise() -> void:
	var world := ui.world
	need(world.state == "ready" and ui.buttons.first.disabled and ui.buttons.second.disabled, "initial")
	_geometry()
	click("ask")
	need(world.state == "which_reference" and world.pending().options.size() == 2, "which reference")
	_geometry()
	_mouse(ui.buttons.first, true)
	ui._action("ask")
	_mouse(ui.buttons.first, false)
	need(world.state == "which_reference" and not world.running(), "old release ignored")
	click("first")
	need(world.state == "preview" and world.pending().target == "red", "left marker")
	_geometry()
	click("first")
	need(world.state == "reserved" and world.hand == "" and world.on_rack("red"), "reservation only")
	_geometry()
	click("swap")
	need(world.can_replay() and world.pending().is_empty(), "retired")
	_geometry()
	click("replay")
	need(world.state == "rejected" and world.writes == 0, "stale settle")
	_geometry()
	click("ask")
	need(world.pending().options[world.choice_index(0)] == "b" and ui.buttons.first.text == ui._word("b"),
			"buttons follow markers")
	click("b")
	click("replay")
	need(world.state == "rejected" and world.writes == 0, "stale choice")
	var sample := world.observe()
	need("b" not in sample.references and sample.frame.items.all(func(row: Dictionary) -> bool:
			return row.id != "b" and row.label != "tree"), "hidden name omitted")
	click("ask")
	need(world.state == "preview" and world.pending().target == "blue", "swapped anchor")
	click("a")
	click("replay")
	need(world.state == "rejected" and world.writes == 0, "stale confirm")
	click("ask")
	need(world.state == "missing_reference" and world.pending().is_empty() and ui.buttons.first.disabled, "no guess")
	_geometry()
	click("tie")
	click("ask")
	need(world.state == "which_object" and ui.buttons.second.text == ui._word("blue"), "tie")
	_geometry()
	click("second")
	click("first")
	click("second")
	need(world.state == "verified" and world.hand == "blue" and not world.on_rack("blue") and
			world.on_rack("red") and ui.buttons.second.disabled and world.writes == 1, "one delivery")
	need(ui._stamp.visible and not ui.sprites.blue.visible and ui.sprites.red.visible, "delivery receipt")
	_geometry()
	click("reset")
	need(world.hand == "" and world.on_rack("blue") and world.a and world.b, "restock")
	click("b")
	for key: String in ["stop", "edit", "focus", "hide", "escape", "timeout"]:
		click("ask")
		click("first")
		var old := world.pending()
		match key:
			"stop": click("stop")
			"edit": ui.line.text_changed.emit("edit")
			"focus": ui.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
			"hide":
				ui.hide()
				ui.show()
			"escape":
				var escape := InputEventKey.new()
				escape.pressed = true
				escape.keycode = KEY_ESCAPE
				vp.push_input(escape, true)
			"timeout":
				world.expire(world.deadline())
				ui._refresh()
		world.hand_over(old, Time.get_ticks_msec())
		need(world.pending().is_empty() and world.writes == 1 and ui.buttons.second.disabled, "cancel " + key)
	ui.line.text = "x".repeat(257)
	click("ask")
	need(world.state == "too_long" and world.pending().is_empty(), "reject whole input")
	ui.line.text = "取消。" if ui.chinese_ui else "Stop!"
	ui.line.text_submitted.emit(ui.line.text)
	need(world.state == "cancel" and world.writes == 1, "withdrawal")
	click("reset")
	click("ask")
	click("language")
	need(world.pending().is_empty() and ui.line.text ==
			(Counter.World.CHINESE if ui.chinese_ui else Counter.World.ENGLISH), "language cancels")
	click("ask")
	need(world.state == "which_reference", "new language")
	_geometry()


func _run() -> void:
	for size: Vector2i in [Vector2i(800, 474), Vector2i(1280, 720), Vector2i(900, 900)]:
		vp = SubViewport.new()
		vp.size = size
		root.add_child(vp)
		ui = Scene.instantiate()
		ui.chinese_ui = size.x == 1280
		vp.add_child(ui)
		await process_frame
		need(ui.size == Vector2(size) and ui._ready_to_read, "scene loaded")
		_exercise()
		var world := ui.world
		vp.free()
		need(world.pending().is_empty(), "exit stops work")
		if failed:
			quit(1)
			return
	print("RAIN_COUNTER checks=", checks)
	quit()
