extends Control
## A silent, reversible soundcheck. Run this scene or embed it under a host Control.
signal switch_requested

const Board := preload("night_mix_board.gd")
const Faceplate := preload("night_mix_skin.gd")
@export var chinese_ui := true:
	set(value):
		chinese_ui = value
		if is_node_ready():
			_refresh()
@export var hosted := false:
	set(value):
		hosted = value
		if is_node_ready():
			_refresh()

var board := Board.new()
var line: LineEdit
var preview: Button
var apply: Button
var cancel: Button
var undo: Button
var language: Button
var lock: Button
var restart: Button
var examples: Array[Button] = []
var channels: Array[Button] = []
var _switch: Button
var _skin := Faceplate.new()
var _armed := {}
var _armed_undo := {}
var _elapsed := 0.0


func _ready() -> void:
	_skin.board = board
	_skin.levels = board.levels.duplicate()
	add_child(_skin)
	_build()
	_fit()
	_refresh()
	resized.connect(_fit)
	visibility_changed.connect(_interrupt)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("101919"))


func _fit() -> void:
	var factor := minf(size.x / Faceplate.PAGE.x, size.y / Faceplate.PAGE.y)
	_skin.scale = Vector2.ONE * factor
	_skin.position = (size - Faceplate.PAGE * factor) * 0.5
	queue_redraw()


func _exit_tree() -> void:
	board.stop()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_PAUSED]:
		_interrupt()


func _interrupt() -> void:
	if is_node_ready() and (board.deadline > 0 or board.phase in ["editing", "preview", "undo_preview", "clarify"]):
		_cancel()


func _input(event: InputEvent) -> void:
	if is_visible_in_tree() and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_cancel()
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	var now := Time.get_ticks_msec()
	if board.expire(now):
		_refresh()
	_elapsed += delta
	if _elapsed < 1.0/24.0:
		return
	_skin.seconds += _elapsed
	_skin.remaining = ceili((board.deadline - now)/1000.0)
	for id: String in Board.NAMES:
		var x := lerpf(_skin.levels[id], board.levels[id], 1.0-exp(-19.0*_elapsed))
		_skin.levels[id] = float(board.levels[id]) if absf(x-board.levels[id]) < .1 else x
	_elapsed = 0
	_skin.queue_redraw()


func _edit(_text: String) -> void:
	board.edit(Time.get_ticks_msec())
	_refresh()


func _submit(text: String) -> void:
	board.submit(text, Time.get_ticks_msec())
	line.text = ""
	_refresh()


func _say(text: String) -> void:
	board.edit(Time.get_ticks_msec())
	_submit(text)


func _cancel() -> void:
	board.stop("cancelled" if board.allowed else "locked")
	line.text = ""
	_refresh()


func _press_apply() -> void:
	var captured := _armed
	_armed = {}
	if not captured.is_empty():
		board.confirm(captured, Time.get_ticks_msec())
		_refresh()


func _press_undo() -> void:
	var captured := _armed_undo
	_armed_undo = {}
	if not captured.is_empty():
		board.review(captured, Time.get_ticks_msec())
		_refresh()


func _access() -> void:
	board.set_access(not board.allowed)
	line.text = ""
	_refresh()


func _restart() -> void:
	board.restart()
	line.text = ""
	_refresh()


func _language() -> void:
	chinese_ui = not chinese_ui


func _change_scene() -> void:
	_cancel()
	switch_requested.emit()


func _t(en: String, zh: String) -> String:
	return zh if chinese_ui else en


func _refresh() -> void:
	_armed = {}
	_armed_undo = {}
	_skin.cn = chinese_ui
	_skin.hosted = hosted
	_skin.remaining = ceili((board.deadline - Time.get_ticks_msec())/1000.0)
	language.text = _t("中文", "English")
	lock.text = _t("Lock", "锁定") if board.allowed else _t("Unlock", "解锁")
	restart.text = _t("Restart", "重开")
	_switch.visible = hosted
	_switch.text = _t("F2    Lantern Lane", "F2    返回灯下拾遗")
	var available := board.dialogue != null and board.allowed
	line.editable = available
	line.placeholder_text = _t("Type a cue, then Enter", "输入指令，回车预览")
	if not board.offer.is_empty():
		line.placeholder_text = _t("Type undo to review the last change", "输入“撤销”可查看上次调整")
	preview.text = _t("Preview", "预览")
	preview.disabled = not available
	apply.disabled = not available or board.view.is_empty()
	apply.text = _t("Restore level", "确认恢复") if board.phase == "undo_preview" else _t("Apply change", "应用调整")
	cancel.text = _t("Cancel   Esc", "取消   Esc")
	undo.disabled = board.offer.is_empty()
	undo.text = _t("Review undo", "查看撤销")
	if not undo.disabled:
		undo.text += "    /    " + _skin.channel(board.target)
	var cues := board.suggestions(chinese_ui)
	for i in examples.size():
		examples[i].disabled = not available
		examples[i].text = cues[i]
	for i in channels.size():
		channels[i].disabled = not available
		var id: String = Board.NAMES.keys()[i]
		channels[i].tooltip_text = _t("Preview   /   ", "预览   /   ") + board.cue(id, board.suggestion(id), chinese_ui)
	_skin.queue_redraw()


func _place(node: Control, x: int, y: int, w: int, h: int) -> void:
	_skin.add_child(node)
	node.position = Vector2(x, y)
	node.size = Vector2(w, h)


func _box(fill: Color, bevel: bool, down := false) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.set_corner_radius_all(4)
	style.set_border_width_all(1)
	style.border_color = fill.darkened(.42)
	style.content_margin_left = 12
	style.content_margin_right = 12
	if bevel:
		style.border_width_bottom = 1 if down else 4
		style.content_margin_top = 4 if down else 0
		style.shadow_size = 1 if down else 3
		style.shadow_offset = Vector2(0, 1)
		style.shadow_color = Color("060e1050")
	return style


func _button(x: int, y: int, w: int, h: int, fill: Color, ink: Color, action: Callable,
		px := 18, align := HORIZONTAL_ALIGNMENT_CENTER) -> Button:
	var b := Button.new()
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.alignment = align
	b.add_theme_font_override("font", _skin.bold if px >= 18 else _skin.face)
	b.add_theme_font_size_override("font_size", px)
	for state in ["font_color", "font_focus_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(state, ink)
	b.add_theme_color_override("font_disabled_color", Color("acb7ae"))
	b.add_theme_stylebox_override("normal", _box(fill, true))
	b.add_theme_stylebox_override("pressed", _box(fill.darkened(.13), true, true))
	b.add_theme_stylebox_override("hover", _box(fill.lightened(.15), true))
	b.add_theme_stylebox_override("disabled", _box(Color("39494a"), false))
	b.pressed.connect(action)
	_place(b, x, y, w, h)
	return b


func _build() -> void:
	var switch_color := Color("3e5354")
	lock = _button(960, 77, 129, 45, switch_color, Faceplate.PAPER, _access, 17)
	restart = _button(1098, 77, 129, 45, switch_color, Faceplate.PAPER, _restart, 17)
	language = _button(1236, 77, 129, 45, Color("dfd8bd"), Faceplate.INK, _language, 17)
	line = LineEdit.new()
	line.keep_editing_on_text_submit = true
	line.add_theme_font_override("font", _skin.face)
	line.add_theme_font_size_override("font_size", 19)
	line.add_theme_color_override("font_color", Faceplate.INK)
	line.add_theme_color_override("font_placeholder_color", Color("526560"))
	line.add_theme_color_override("caret_color", Faceplate.INK)
	line.add_theme_color_override("selection_color", Color("91c4b7"))
	line.add_theme_color_override("font_selected_color", Faceplate.INK)
	line.add_theme_stylebox_override("normal", _box(Faceplate.PAPER, false))
	line.add_theme_stylebox_override("read_only", _box(Color("b4b3a7"), false))
	var focus := _box(Color.TRANSPARENT, false)
	focus.set_border_width_all(3)
	focus.border_color = Faceplate.GOLD
	line.add_theme_stylebox_override("focus", focus)
	line.text_changed.connect(_edit)
	line.text_submitted.connect(_submit)
	_place(line, 926, 350, 315, 53)
	preview = _button(1250, 350, 117, 53, Faceplate.SEA, Faceplate.INK, func(): _submit(line.text))
	for i in 3:
		var b := _button(926, 448+i*44, 441, 40, Color("506568"), Faceplate.PAPER,
				func(): _say(examples[i].text), 18, HORIZONTAL_ALIGNMENT_LEFT)
		b.draw.connect(_cue_arrow.bind(i))
		examples.append(b)
	apply = _button(926, 602, 280, 57, Faceplate.GOLD, Faceplate.INK, _press_apply, 21)
	apply.button_down.connect(func(): _armed = board.view)
	cancel = _button(1216, 602, 151, 57, Color("71483e"), Faceplate.PAPER, _cancel, 17)
	undo = _button(926, 671, 441, 46, Faceplate.SEA, Faceplate.INK, _press_undo)
	undo.button_down.connect(func(): _armed_undo = board.offer)
	_switch = _button(1110, 750, 240, 33, switch_color, Faceplate.PAPER, _change_scene, 16)
	for i in 5:
		var id: String = Board.NAMES.keys()[i]
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		for state in ["normal", "pressed", "hover", "disabled", "focus"]:
			b.add_theme_stylebox_override(state, StyleBoxEmpty.new())
		b.mouse_entered.connect(func(): _skin.hover = i)
		b.mouse_exited.connect(func(): _skin.hover = -1)
		b.button_down.connect(func(): _skin.pushed = i)
		b.button_up.connect(func(): _skin.pushed = -1)
		b.pressed.connect(func(): _say(board.cue(id, board.suggestion(id), chinese_ui)))
		_place(b, Faceplate.RAIL_X+i*Faceplate.WIDTH+3, 210, 160, 520)
		channels.append(b)


func _cue_arrow(index: int) -> void:
	var b := examples[index]
	var c := Color("b6c9bc") if not b.disabled else Color("8b9991")
	b.draw_polyline(PackedVector2Array([Vector2(417, 14), Vector2(423, 19), Vector2(417, 24)]), c, 2, true)
