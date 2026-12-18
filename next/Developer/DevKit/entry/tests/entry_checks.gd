extends SceneTree

const Desk := preload("res://samples/label_desk.gd")
const Port := Desk.Port
const Reader := Port.Reader
const Scene := preload("res://samples/gamecue_desk.tscn")
const RACK := "Label the spool rack."
const SPOOL := "给线轴贴签。"

var checks := 0
var failed := 0
var mode := ""
var writes := 0
var current_port: Port


func _init() -> void:
	call_deferred("_run")


func _need(ok: bool, description: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error(description + " / " + mode)


func _desk_checks(head: Reader.Head) -> void:
	var desk := Desk.new()
	var port := desk.connect_actor(head)
	var other := desk.connect_actor(head, "partner")
	_need(port.ask(RACK, 1).route == "clarify" and port.pending().is_empty(), "absent rack")
	desk.toggle_rack()
	var shown := port.ask(RACK, 2)
	_need(shown.route == "preview" and shown.verb == "label" and shown.target == "rack", "rack visible")
	_need(not shown.has("token") and shown.is_read_only(), "private receipt")
	_need(not port.confirm(shown.duplicate(true), 2), "copied view")
	_need(not port.settle(shown, 2) and not port.is_running() and not desk.tagged("rack"), "premature effect")
	_need(port.confirm(shown, 3) and port.is_running() and not desk.tagged("rack"), "reserve only")
	_need(not port.confirm(shown, 3), "duplicate confirm")
	var competing := other.ask(RACK, 3)
	_need(competing.route == "preview" and not other.confirm(competing, 4), "race")
	port.stop()
	_need(not port.settle(shown, 4) and not desk.tagged("rack"), "withdraw reservation")
	var released := other.ask(RACK, 5)
	_need(other.confirm(released, 6), "claim released")
	_need(other.settle(released, 7) and desk.tagged("rack"), "verified effect")
	_need(not other.settle(released, 7) and other.pending().is_empty(), "no repeat")
	_need(not desk.tagged("spool") and not desk.tagged("lantern"), "no substitution")
	desk.replace_items()
	for text: String in ["Stop!", "明天早餐吃啥？", "", "取消。"]:
		var old := port.ask(SPOOL, 8)
		_need(port.confirm(old, 8), "begin before withdrawal")
		var reply := port.ask(text, 8)
		_need(reply.route == ("cancel" if text in ["Stop!", "取消。"] else "none") or
				(text == "" and reply.route != "preview"), "route after withdrawal")
		_need(not port.settle(old, 8) and not desk.tagged("spool") and port.pending().is_empty(), "no prior effect")
	var held := port.ask(SPOOL, 8)
	_need(port.confirm(held, 8), "reserve before long paste")
	_need(port.ask("Label the spool.".rpad(256) + "Stop!", 9).reason == "too_long", "no clipped input")
	_need(not port.settle(held, 9) and not desk.tagged("spool"), "long paste revokes")
	_need(port.ask("x".repeat(255) + String.chr(0x1f332), 9).reason == "too_long", "UTF-16 length")
	var first := port.ask(SPOOL, 10)
	var next := port.ask(SPOOL, 10)
	_need(not port.confirm(first, 11) and port.confirm(next, 11), "stale press")
	_need(not port.settle(first, 11) and port.is_running(), "stale completion")
	desk.toggle_permission()
	desk.toggle_permission()
	_need(not port.settle(next, 12) and not desk.tagged("spool"), "withdraw and restore")
	first = port.ask(SPOOL, 13)
	desk.replace_items()
	_need(not port.confirm(first, 14), "replacement")
	first = port.ask(SPOOL, 15)
	_need(not port.confirm(first, 15 + Desk.TTL_MS), "expiry")
	first = port.ask(SPOOL, 31000)
	_need(port.confirm(first, 31001) and not port.settle(first, 31000), "rollback")
	first = port.ask(SPOOL, 32000)
	_need(port.confirm(first, 32000) and not port.settle(first, 62000), "execution expiry")


func _observe() -> Dictionary:
	if mode == "stop_observe":
		current_port.stop()
	if mode == "missing":
		return {}
	var item := {"id":"v", "generation":2 if mode == "generation" else 1, "label":"vase",
		"verbs":["label"], "tags":[], "names":[], "distance":2.0 if mode == "distance" else 1.0, "alignment":0.0}
	return {"actor":"other" if mode == "actor" else "helper", "revision":1,
		"items":[] if mode == "hidden" else [item]}


func _check(_action: Dictionary) -> String:
	if mode == "stop_gate":
		current_port.stop()
	if mode == "nested":
		_need(current_port.ask("Stop!", 2).route == "stale", "nested ask")
	return "denied" if mode == "deny" else ""


func _apply(_action: Dictionary) -> bool:
	writes += 1
	if mode == "stop":
		current_port.stop()
	return mode != "unverified"


func _name_checks(head: Reader.Head) -> void:
	var terms := ["Willow", "Willow Pier", "Willow Garden", "柳湾", "柳湾花园", "柳湾码头"]
	var nicknames := ["WiLLOW", "柳湾"]
	var book := Reader.Glossary.new()
	_need(book.load_nouns(terms, nicknames), "configured nickname policy")
	nicknames.clear()
	var item := {"id":"garden", "generation":1, "label":"Willow Garden", "verbs":["label"],
		"tags":[], "names":["柳湾花园", "柳湾", "Willow"], "distance":1.0, "alignment":0.0}
	var frame := {"actor":"keeper", "revision":1, "items":[item]}
	var reader := Reader.new(head)
	var ledger := Reader.Live.Ledger.new()
	ledger.reset(1)
	_need(reader.configure({"label":["label", "贴签"]}, [], 300, ledger), "name policy reader")
	reader.set_glossary(book)
	var tick := 0
	for raw in ["Label Willow.", "给柳湾贴签。", "Label Willow Pier.", "给柳湾码头贴签。"]:
		tick += 1
		_need(book.missing(raw,frame), "nickname not sufficient")
		var held := reader.ask(raw,frame,tick)
		_need(not held.can_confirm and held.route != "preview", "nickname cannot grant a claim")
	for raw in ["Label Willow Garden.", "给柳湾花园贴签。"]:
		tick += 1
		_need(not book.missing(raw,frame), "full public name")
		var visible := reader.ask(raw,frame,tick)
		_need(visible.can_confirm and visible.target == "garden", "longer name wins")
	var empty := Reader.Glossary.new()
	for invalid in ["wil", "", "outside", "Willow\u2028"]:
		_need(not empty.load_nouns(terms, [invalid]), "unknown or invalid policy term")
	_need(empty.load_nouns(terms), "invalid policy remains atomic")
	reader.set_glossary(null)
	for raw in ["Label Willow Pier.", "给柳湾码头贴签。"]:
		tick += 1
		_need(not reader.ask(raw,frame,tick).can_confirm, "fragment without glossary")


func _boundary_checks(head: Reader.Head) -> void:
	for settling in [false, true]:
		for scenario: String in ["generation", "distance", "actor", "hidden", "reload",
				"missing", "stop_observe", "stop_gate", "deny", "nested"]:
			var ledger := Reader.Live.Ledger.new()
			ledger.reset(1)
			var reader := Reader.new(head)
			_need(reader.configure({"label":["label"]}, [], 300, ledger), "configure")
			writes = 0
			mode = ""
			current_port = Port.new(reader, _observe, _check, _apply)
			var view := current_port.ask("Label the vase.", 1)
			_need(view.route == "preview" and (not settling or current_port.confirm(view, 1)), "fixture")
			mode = scenario
			if mode == "reload":
				ledger.reset(2)
			var success := current_port.settle(view, 2) if settling else current_port.confirm(view, 2)
			_need(not success, "reject")
			_need(not current_port.settle(view, 2) and writes == 0 and current_port.pending().is_empty(), "retire")
			mode = ""
			var again := current_port.ask("Label the vase.", 3)
			_need(current_port.confirm(again, 4) and current_port.settle(again, 5) and writes == 1, "recovery")
	for outcome: String in ["unverified", "stop", "ok"]:
		mode = outcome
		writes = 0
		var reader := Reader.new(head)
		_need(reader.configure({"label":["label"]}), "configure effect")
		current_port = Port.new(reader, _observe, _check, _apply)
		var view := current_port.ask("Label the vase.", 1)
		_need(current_port.confirm(view, 2), "effect setup")
		_need(current_port.settle(view, 3) == (mode == "ok"), "effect status")
		_need(not current_port.settle(view, 4) and writes == 1 and current_port.pending().is_empty(), "no retry")
	mode = ""
	current_port = null


func _click(button: Button) -> void:
	_need(not button.disabled, "button enabled " + button.text)
	button.button_down.emit()
	button.button_up.emit()
	button.pressed.emit()


func _scene_checks(chinese: bool) -> void:
	var ui := Scene.instantiate()
	ui.chinese_ui = chinese
	root.add_child(ui)
	_need(ui.port != null and ui.confirm.disabled and ui.settle.disabled, "initial state")
	_click(ui.preview)
	_need(ui.confirm.disabled and ui._heading.text == "CLARIFY", "scene clarify")
	_click(ui.rack)
	_click(ui.preview)
	_need(not ui.confirm.disabled and ui.settle.disabled and ui._heading.text == "PREVIEW", "scene preview")
	ui.confirm.button_down.emit()
	_click(ui.preview)
	ui.confirm.pressed.emit()
	_need(not ui.port.is_running(), "late release")
	_click(ui.confirm)
	_need(ui.confirm.disabled and not ui.settle.disabled and not ui.desk.tagged("rack"), "scene reservation")
	_click(ui.permission)
	_need(ui.port.pending().is_empty() and ui.settle.disabled and not ui.desk.tagged("rack"), "scene revoke")
	_click(ui.permission)
	for action: String in ["edit", "focus", "hide", "stop", "escape", "timeout"]:
		_click(ui.preview)
		_click(ui.confirm)
		match action:
			"edit":
				ui.line.text_changed.emit("edited")
			"focus":
				ui.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
			"hide":
				ui.hide()
				ui.show()
			"stop":
				_click(ui.stop)
			"escape":
				var key := InputEventKey.new()
				key.keycode = KEY_ESCAPE
				key.pressed = true
				ui._input(key)
			"timeout":
				ui._deadline = 0
				ui._process(0.01)
		_need(ui.port.pending().is_empty() and ui.settle.disabled and not ui.desk.tagged("rack"), "scene " + action)
	_click(ui.preview)
	_click(ui.confirm)
	_click(ui.settle)
	_need(ui.desk.tagged("rack") and ui.settle.disabled and ui._heading.text == "VERIFIED", "scene verified")
	_click(ui.replace)
	_need(not ui.desk.tagged("rack"), "replace")
	ui.line.text = "Label the spool.".rpad(256) + "Stop!"
	_click(ui.preview)
	_need(ui._heading.text == "TOO LONG" and ui.confirm.disabled, "long paste stays intact")
	ui.line.text = "取消。" if chinese else "Stop!"
	_click(ui.preview)
	_need(ui._heading.text == "CANCEL" and ui.confirm.disabled, "scene cancel")
	ui.line.text = "明天早餐吃啥？" if chinese else "Do you have to label the spool every time?"
	_click(ui.preview)
	_need(ui._heading.text == "NONE" and ui.confirm.disabled, "scene none")
	ui.line.text = SPOOL
	ui.line.text_submitted.emit(SPOOL)
	_click(ui.confirm)
	var port: Port = ui.port
	ui.free()
	_need(port.pending().is_empty(), "scene exit")


func _mouse(viewport: SubViewport, control: Control, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.position = control.get_global_rect().get_center()
	event.button_index = MOUSE_BUTTON_LEFT
	event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	event.pressed = down
	viewport.push_input(event, true)


func _pointer_checks(dimensions: Vector2i) -> void:
	var viewport := SubViewport.new()
	viewport.size = dimensions
	root.add_child(viewport)
	var ui := Scene.instantiate()
	viewport.add_child(ui)
	await process_frame
	_need(ui.size == Vector2(dimensions), "viewport layout")
	for button: Button in [ui.rack, ui.preview, ui.confirm, ui.settle]:
		_need(Rect2(Vector2.ZERO, ui.size).encloses(button.get_global_rect()), "control in view")
		_mouse(viewport, button, true)
		_need(not ui.desk.tagged("rack"), "hold with no effect")
		_mouse(viewport, button, false)
	_need(ui.desk.tagged("rack"), "pointer verification")
	viewport.free()


func _run() -> void:
	var head := Reader.Head.new()
	if not head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		quit(1)
		return
	_name_checks(head)
	_desk_checks(head)
	_boundary_checks(head)
	_scene_checks(false)
	_scene_checks(true)
	await _pointer_checks(Vector2i(800, 474))
	await _pointer_checks(Vector2i(1280, 720))
	print("GAMECUE_ENTRY checks=", checks)
	quit(1 if failed else 0)
