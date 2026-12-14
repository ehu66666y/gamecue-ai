extends Control
## F6 in a new project. The scene owns the rack, the bag and permission to move an item.
const Dialogue := preload("res://addons/gamecue_ai/side_dialogue.gd")
const Spatial := preload("res://addons/gamecue_ai/spatial_choice.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Ferry := preload("res://addons/gamecue_ai/examples/first_scene/ferry_art.gd")
const BOARD := Vector2(1280, 720)
const ACTOR := "mei"
const PACK := {
	"version": 1,
	"stops": ["Stop", "停下"], "uncertain": [],
	"fallback": ["Which one?", "哪一把？"],
	"facts": [{
		"id": "breakfast", "phrases": ["What’s for breakfast?", "早餐吃什么？"],
		"anchors": ["breakfast", "早餐"], "exclude": [],
		"labels": ["Breakfast", "早餐"],
		"answers": ["Hot rice porridge and pickled radish. I saved you a bowl.", "白粥配萝卜干。锅里还热着，给你留了一碗。"]
	}],
	"choices": [
		{"id": "ask", "phrases": ["May I borrow an umbrella?", "借我一把伞吧。"]},
		{"id": "near", "phrases": ["The one closer to you.", "离你近的。"]},
		{"id": "red", "phrases": ["Vermilion", "朱红伞"]},
		{"id": "blue", "phrases": ["Indigo", "靛蓝伞"]}
	]
}
const RELATION := {
	"near":["closer", "近"], "far":["farther", "远"], "actor":["you", "你"],
	"player":["me", "我"], "exclude":[], "indirect":[], "effort":[], "beneficiary":[]
}
const INK := Color("213b3f")
const MUTED := Color("586661")
const GREEN := Color("205a54")
const CINNABAR := Color("a23c2e")
const PAPER := Color("f7f1df")
const GOLD := Color("e4b47a")

var book := Ledger.new()
var dialogue := Dialogue.new()
var epoch := 0
var tick := 0
var generation := 1
var swapped := false
var held := ""
var order := {}
var zh := false
var stage := Control.new()
var ferry := Ferry.new()
var face := SystemFont.new()
var title_face := SystemFont.new()
var buttons := {}
var labels := {}
var _line := "welcome"
var _breakfast := ""
var _pressed_token := ""


func _ready() -> void:
	zh = "--zh" in OS.get_cmdline_user_args()
	face.font_names = PackedStringArray(["Segoe UI", "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC"])
	title_face.font_names = PackedStringArray(["Georgia", "Songti SC", "SimSun", "Noto Serif CJK SC"])
	stage.name = "Stage"
	stage.size = BOARD
	stage.clip_contents = true
	add_child(stage)
	ferry.size = BOARD
	ferry.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage.add_child(ferry)
	_build_ui()
	resized.connect(_layout)
	_layout()
	_reset()


func _layout() -> void:
	var factor := minf(size.x / BOARD.x, size.y / BOARD.y)
	stage.scale = Vector2.ONE * factor
	stage.position = (size - BOARD * factor) * 0.5
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("10292e"))


func _reset() -> void:
	epoch += 1
	book.reset(epoch)
	tick = 0
	generation = 1
	swapped = false
	held = ""
	order = {}
	_pressed_token = ""
	_line = "welcome"
	_language()


func _language() -> void:
	if not dialogue.configure(PACK, int(zh)):
		push_error("Invalid first scene dialogue")
		return
	if _line == "breakfast":
		_breakfast = dialogue.turn(_phrase("breakfast"), "ferry").text
	_refresh()


func _phrase(key: String) -> String:
	if key == "breakfast":
		return PACK.facts[0].phrases[int(zh)]
	for choice in PACK.choices:
		if choice.id == key:
			return choice.phrases[int(zh)]
	return ""


func _slot(id: String) -> int:
	return int((id == "blue") != swapped)


func _rows() -> Array:
	var rows := []
	for id in ["red", "blue"]:
		if id == held:
			continue
		var distance := Ferry.distance_to_mei(_slot(id))
		rows.append({"id":id, "generation":generation, "label":_phrase(id), "verbs":["lend"],
			"names":[_phrase(id)], "tags":["umbrella"], "distance":distance, "alignment":1.0,
			"position":Vector3(distance, 0, 0)})
	return rows


func _cancel() -> void:
	if not order.is_empty():
		order = book.cancel(ACTOR, order.token, tick)


func _start(rows: Array) -> void:
	_cancel()
	var frame := book.observe(ACTOR, tick, rows)
	var ids := []
	for row in rows:
		ids.append(row.id)
	order = book.propose(ACTOR, frame.token, tick, "lend", ids, true)
	_line = "ask"


func _talk(key: String) -> void:
	var input := PACK.stops[int(zh)] as String if key == "stop" else _phrase(key)
	var reply := dialogue.turn(input, "ferry")
	if reply.route == "cancel":
		_cancel()
		_line = "stop"
	elif reply.get("fact") == "breakfast":
		_breakfast = reply.text
		_line = "breakfast"
	elif reply.route == "choice" and held.is_empty():
		var rows := _rows()
		if reply.choice == "ask" or order.get("state") != "clarify":
			_start(rows)
		if reply.choice == "ask":
			return
		var id: String = reply.choice
		if id == "near":
			if Spatial.interpret(input, RELATION) != "actor.near":
				return
			var candidate := Spatial.pick(rows, Vector3.ZERO)
			if candidate.is_empty():
				return
			id = candidate.id
		order = book.choose(ACTOR, order.token, tick, id)
		_line = "near" if reply.choice == "near" else "picked"


func _guard(command: Dictionary) -> String:
	if command.actor != ACTOR or command.verb != "lend" or not held.is_empty():
		return "unavailable"
	if command.generation != generation:
		return "moved"
	return "" if command.target in ["red", "blue"] else "missing"


func _deliver(command: Dictionary) -> bool:
	held = command.target
	return _rows().size() == 1 and _rows()[0].id != held


func _arm_confirmation() -> void:
	# A canopy click can change the selection while ui_accept is held.
	_pressed_token = order.token if order.get("state") == "preview" else ""


func _confirm() -> void:
	var token := _pressed_token
	_pressed_token = ""
	if token.is_empty() or order.get("state") != "preview" or order.token != token:
		return
	order = book.confirm(ACTOR, token, tick, _guard)
	if order.get("state") == "running":
		order = book.settle(ACTOR, order.token, tick, _guard, _deliver)
	_line = "done" if order.get("state") == "succeeded" else "blocked"


func _act(key: String) -> void:
	if key == "reset":
		_reset()
		return
	if key == "locale":
		zh = not zh
		_language()
		return
	tick += 1
	if not book.advance(tick).is_empty():
		order = book.receipt(ACTOR, order.token)
		_line = "stop"
	match key:
		"swap":
			if held.is_empty():
				swapped = not swapped
				generation += 1
				if order.get("state") == "clarify":
					_start(_rows())
				_line = "moved"
		"confirm":
			_confirm()
		_:
			_talk(key)
	_refresh()


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and not buttons.stop.disabled:
		_act("stop")
		get_viewport().set_input_as_handled()


func _box(fill: Color, edge: Color, radius := 8) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = edge
	style.set_border_width_all(1)
	style.set_corner_radius_all(radius)
	style.content_margin_left = 14
	style.content_margin_right = 14
	return style


func _button(key: String, rect: Rect2, kind := "") -> void:
	var b := Button.new()
	b.name = key
	b.position = rect.position
	b.size = rect.size
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", face)
	b.add_theme_font_size_override("font_size", 17 if kind == "small" else 20)
	var dark := kind in ["confirm", "rack"]
	var foreground := PAPER if dark else (CINNABAR if key == "stop" else INK)
	var bg := GREEN if kind == "confirm" else (Color("183039ed") if dark else Color("fffaf0"))
	var edge := GOLD if kind == "rack" else (bg if dark else Color("c7bfaa"))
	for state in ["normal", "hover", "pressed", "disabled", "focus"]:
		var fill := bg
		var stroke := edge
		match state:
			"hover":
				fill = bg.lightened(0.1) if dark else Color("e6eddf")
				stroke = GOLD if dark else GREEN
			"pressed":
				fill = bg.darkened(0.1)
			"disabled":
				fill = Color("dedbcb")
				stroke = fill
			"focus":
				fill = Color.TRANSPARENT
				stroke = Color("c58c45")
		b.add_theme_stylebox_override(state, _box(fill, stroke))
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(state, foreground)
	b.add_theme_color_override("font_disabled_color", Color("757d74"))
	b.pressed.connect(_act.bind(key))
	stage.add_child(b)
	buttons[key] = b


func _label(key: String, rect: Rect2, pixels: int, color: Color, title := false) -> void:
	var label := Label.new()
	label.position = rect.position
	label.size = rect.size
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", title_face if title else face)
	label.add_theme_font_size_override("font_size", pixels)
	label.add_theme_color_override("font_color", color)
	if key == "line":
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	stage.add_child(label)
	labels[key] = label


func _build_ui() -> void:
	_label("brand", Rect2(47, 25, 510, 26), 17, GOLD)
	_label("title", Rect2(44, 49, 660, 73), 52, PAPER, true)
	_label("bag", Rect2(46, 659, 690, 36), 20, PAPER)
	_label("keeper", Rect2(831, 46, 205, 38), 20, GREEN)
	_button("locale", Rect2(1053, 46, 78, 39), "small")
	_button("reset", Rect2(1141, 46, 92, 39), "small")
	_label("line", Rect2(830, 97, 404, 104), 27, INK, true)
	_label("reply", Rect2(831, 221, 395, 28), 16, MUTED)
	for i in 3:
		_button(["ask", "breakfast", "near"][i], Rect2(830, 259 + i * 59, 403, 49))
	_label("phase", Rect2(831, 460, 398, 27), 16, GREEN)
	_label("status", Rect2(830, 487, 405, 49), 26, INK, true)
	_button("swap", Rect2(830, 548, 403, 47))
	_button("confirm", Rect2(830, 612, 252, 61), "confirm")
	buttons.confirm.button_down.connect(_arm_confirmation)
	buttons.confirm.button_up.connect(func(): _pressed_token = "")
	_button("stop", Rect2(1094, 612, 139, 61))
	for id in ["red", "blue"]:
		_button(id, Rect2(0, 580, 206, 47), "rack")
		var hit := Button.new()
		hit.flat = true
		hit.name = id + "_canopy"
		hit.focus_mode = FOCUS_NONE
		hit.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		hit.pressed.connect(_act.bind(id))
		for state in ["normal", "hover", "pressed", "focus"]:
			hit.add_theme_stylebox_override(state, StyleBoxEmpty.new())
		stage.add_child(hit)
		buttons[hit.name] = hit


func _say(en: String, cn: String) -> String:
	return cn if zh else en


func _refresh() -> void:
	var pending: bool = order.get("state") == "preview"
	var stale: bool = pending and order.generation != generation
	var target: String = order.get("target", "")
	var picked := _phrase(target)
	var state := str(order.get("state", "idle"))
	labels.brand.text = _say("GAMECUE    /    NORTH BAY     ·     07:15", "GAMECUE    /    北湾渡口     ·     07:15")
	labels.title.text = _say("Morning Rain", "渡口晨雨")
	labels.keeper.text = _say("MEI   /   Ferry keeper", "小梅   /   守渡人")
	labels.reply.text = _say("YOUR REPLY", "你想说")
	buttons.locale.text = "EN" if zh else "中文"
	buttons.reset.text = _say("Reset", "重来")
	for key in ["ask", "breakfast", "near"]:
		buttons[key].text = _phrase(key)
	buttons.ask.disabled = not held.is_empty()
	buttons.near.disabled = not held.is_empty()
	buttons.stop.text = _say("Stop", "停下")
	buttons.stop.disabled = not pending and state != "clarify"
	buttons.confirm.text = _say("Confirm", "确认借伞")
	buttons.confirm.disabled = not pending
	buttons.swap.text = _say("Swap umbrella positions", "交换两把伞的位置")
	buttons.swap.disabled = not held.is_empty()
	labels.bag.text = _say("On the rack   %d      /      In your bag   %s", "伞架上   %d 把      /      背包里   %s") % [
		_rows().size(), _say("Empty", "空") if held.is_empty() else _phrase(held)]
	for id in ["red", "blue"]:
		var slot := _slot(id)
		var b: Button = buttons[id]
		b.position.x = Ferry.SLOTS[slot] - 103
		b.text = _say("%s   ·   %.1f m", "%s   ·   %.1f 米") % [_phrase(id), Ferry.distance_to_mei(slot)]
		var canopy: Button = buttons[id + "_canopy"]
		canopy.position = Vector2(Ferry.SLOTS[slot] - 119, 295)
		canopy.size = Vector2(238, 206)
		canopy.visible = held.is_empty()
		b.visible = held != id
		b.disabled = not held.is_empty()
	ferry.rack(swapped, held, target if pending and not stale else "")
	var phase := _say("UMBRELLA LOAN", "借伞")
	var status := _say("Choose an umbrella", "请选一把伞")
	if pending:
		phase = _say("AWAITING CONFIRMATION", "等待确认")
		status = _say("%s umbrella", "%s") % picked
	if stale:
		phase = _say("POSITION CHANGED", "位置已变")
		status = _say("Old choice: %s", "原先选的是%s") % picked
	if state == "blocked":
		phase = _say("HANDOFF BLOCKED", "交付已拦截")
		status = _say("Please choose again", "请重新选择")
	if state == "cancelled":
		status = _say("Stopped. Nothing moved.", "已停下，伞还在架上")
	if state == "succeeded":
		phase = _say("HANDED OVER", "已交付")
		status = _say("%s is in your bag", "%s已放进背包") % _phrase(held)
	labels.phase.text = phase
	labels.phase.add_theme_color_override("font_color", CINNABAR if stale or state == "blocked" else GREEN)
	labels.status.text = status
	var lines := {
		"welcome": _say("The rain’s settling in. Need an umbrella?", "雨一时半会儿停不了。要借把伞吗？"),
		"ask": _say("Of course. The red one or the blue one?", "好啊。要红的，还是蓝的？"),
		"picked": _say("This one? I’ll wait for your nod.", "就这把吗？等你点头。"),
		"near": _say("The %s one is closer to me. Shall I pass it over?", "手边这把%s，递给你吗？") % picked.to_lower(),
		"breakfast": _breakfast,
		"moved": _say("I switched them around. Take another look.", "我把两把伞换了个位置。你再看看。"),
		"blocked": _say("They’ve moved since you chose. Which one now?", "刚才选完后换过位置了。现在要哪把？"),
		"done": _say("Here you go. Mind the wet steps.", "拿好。台阶湿，慢点儿走。"),
		"stop": _say("All right. I’ll leave them here.", "好，我不动了。伞就放这儿。")
	}
	labels.line.text = lines[_line]
