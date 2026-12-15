extends Control
## Open gamecue_desk.tscn and run with F6. All changes stay in this desk.

const Desk := preload("label_desk.gd")
const Port := Desk.Port
const MODEL := "res://addons/gamecue_reader/speech.bin"
const PAGE := Vector2(800, 474)
const PAPER := Color("f6f0df")
const INK := Color("183d38")
const MOSS := Color("236451")
const BRICK := Color("9b3827")
const WASH := Color("e1e7d7")

@export var chinese_ui := false

var desk := Desk.new()
var port: Port
var line: LineEdit
var preview: Button
var confirm: Button
var settle: Button
var stop: Button
var rack: Button
var permission: Button
var replace: Button
var _sheet := Control.new()
var _items: Array[Label] = []
var _heading: Label
var _body: Label
var _timer: Label
var _confirm_press := {}
var _settle_press := {}
var _deadline := 0


func _t(en: String, zh: String) -> String:
	return zh if chinese_ui else en


func _ready() -> void:
	_build()
	resized.connect(_fit)
	visibility_changed.connect(_interrupt)
	_fit()
	var head := Port.Reader.Head.new()
	if FileAccess.file_exists(MODEL) and head.load_bytes(FileAccess.get_file_as_bytes(MODEL)):
		port = desk.connect_actor(head)
	if port == null:
		_show("MODEL", _t("Check the included speech.bin and both addons.", "请检查 speech.bin 和两个插件目录。"))
	else:
		_show(_t("READY", "就绪"), _t("Preview, then show the rack and preview again.", "先预览，再显示线轴架，重新预览。"))


func _exit_tree() -> void:
	if port != null:
		port.stop()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_PAUSED]:
		_interrupt()


func _input(event: InputEvent) -> void:
	if is_visible_in_tree() and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_stop()
		get_viewport().set_input_as_handled()


func _process(_delta: float) -> void:
	if port == null or port.pending().is_empty():
		return
	var left := _deadline - Time.get_ticks_msec()
	if left <= 0:
		port.stop()
		_show(_t("EXPIRED", "已过期"), _t("Preview again.", "请重新预览。"))
	else:
		_timer.text = "%d s" % ceili(left / 1000.0)


func _ask() -> void:
	if port == null:
		return
	var tick := Time.get_ticks_msec()
	var view := port.ask(line.text, tick)
	_deadline = tick + Desk.TTL_MS
	if view.reason == "too_long":
		_show("TOO LONG", _t("Shorten the request. The entire line was rejected.", "请缩短请求。超长输入已整句拒绝。"))
		return
	match view.route:
		"preview": _show("PREVIEW", _t("Label %s? Confirm to reserve it.", "要给%s贴签吗？确认后只预留物品。") % _name_of(view.target))
		"clarify": _show("CLARIFY", _t("Name a visible, available item or show the rack.", "请指明可用的物品，或先显示线轴架。"))
		"cancel": _show("CANCEL", _t("Request withdrawn. Nothing pending.", "已取消，没有待处理请求。"))
		"none": _show("NONE", _t("Return this line to dialogue.", "交还给对话系统。"))
		_: _show(view.route.to_upper(), _t("No action available. Preview again.", "没有可执行的动作，请重新预览。"))


func _begin() -> void:
	var view := _confirm_press
	_confirm_press = {}
	if port == null or not is_same(view, port.pending()) or port.is_running():
		return
	if port.confirm(view, Time.get_ticks_msec()):
		_show("RESERVED", _t("%s reserved. Apply once or stop.", "已预留%s。可以贴签或停止。") % _name_of(view.target))
	else:
		_show("BLOCKED", _t("No reservation. Check the desk and preview again.", "未能预留，请检查桌面并重新预览。"))


func _apply() -> void:
	var view := _settle_press
	_settle_press = {}
	if port == null or not is_same(view, port.pending()) or not port.is_running():
		return
	if port.settle(view, Time.get_ticks_msec()):
		_show("VERIFIED", _t("%s has a label.", "%s已贴签。") % _name_of(view.target))
	else:
		_show("UNVERIFIED", _t("Check the desk. No automatic retry.", "请核对桌面，不会自动重试。"))


func _stop() -> void:
	if port != null:
		port.stop()
		_show("STOP", _t("Stopped directly by the game.", "游戏已直接停止请求。"))


func _interrupt() -> void:
	if port != null and not port.pending().is_empty():
		_stop()


func _change(action: Callable) -> void:
	if port != null:
		port.stop()
		action.call()
		_show(_t("DESK CHANGED", "桌面已变更"), _t("Preview again using the current desk.", "请按当前桌面重新预览。"))


func _name_of(id: String) -> String:
	return {"spool":_t("Spool", "线轴"), "lantern":_t("Lantern", "灯笼"), "rack":_t("Spool rack", "线轴架")}[id]


func _show(heading: String, body: String) -> void:
	_heading.text = heading
	_body.text = body
	_timer.text = ""
	_confirm_press = {}
	_settle_press = {}
	var pending := port != null and not port.pending().is_empty()
	confirm.disabled = not pending or port.is_running()
	settle.disabled = not pending or not port.is_running()
	for button in [rack, permission, replace, preview]:
		button.disabled = port == null
	rack.text = _t("Hide rack", "隐藏线轴架") if desk.rack_here else _t("Show rack", "显示线轴架")
	permission.text = _t("Withdraw access", "撤回权限") if desk.allowed else _t("Restore access", "恢复权限")
	for i in 3:
		var id: String = ["spool", "lantern", "rack"][i]
		var state := _t("Available", "可用")
		if id == "rack" and not desk.rack_here:
			state = _t("Hidden", "隐藏")
		elif desk.tagged(id):
			state = _t("Tagged", "已贴签")
		elif not desk.allowed:
			state = _t("Locked", "锁定")
		_items[i].text = "%s   /   %s" % [_name_of(id), state]


func _fit() -> void:
	var factor := minf(size.x / PAGE.x, size.y / PAGE.y)
	_sheet.scale = Vector2.ONE * factor
	_sheet.position = (size - PAGE * factor) * 0.5


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)


func _place(node: Control, xy: Vector2, wh: Vector2) -> void:
	node.position = xy
	node.size = wh
	_sheet.add_child(node)


func _rect(x: int, y: int, w: int, h: int, color: Color) -> void:
	var patch := ColorRect.new()
	patch.color = color
	_place(patch, Vector2(x, y), Vector2(w, h))


func _text(x: int, y: int, w: int, words: String, font_size := 16) -> Label:
	var label := Label.new()
	label.text = words
	label.add_theme_color_override("font_color", INK)
	label.add_theme_font_size_override("font_size", font_size)
	_place(label, Vector2(x, y), Vector2(w, font_size + 6))
	return label


func _paper(color: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.content_margin_left = 10
	style.content_margin_right = 10
	return style


func _button(x: int, y: int, w: int, title: String, action: Callable, color := INK) -> Button:
	var button := Button.new()
	button.text = title
	button.pressed.connect(action)
	button.add_theme_stylebox_override("normal", _paper(color))
	button.add_theme_stylebox_override("hover", _paper(color.lightened(0.12)))
	button.add_theme_stylebox_override("pressed", _paper(color.darkened(0.2)))
	button.add_theme_stylebox_override("disabled", _paper(Color("d5d6c7")))
	button.add_theme_color_override("font_disabled_color", Color("57675f"))
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		button.add_theme_color_override(state, PAPER)
	_place(button, Vector2(x, y), Vector2(w, 42))
	return button


func _build() -> void:
	add_child(_sheet)
	_rect(0, 0, 800, 474, PAPER)
	_text(32, 16, 500, _t("KITE WORKSHOP    /    01", "纸鸢作坊    /    01"), 14)
	_text(30, 35, 500, _t("Stock desk", "物料台"), 27)
	stop = _button(612, 22, 156, _t("Stop   /   Esc", "停止   /   Esc"), _stop, BRICK)
	_rect(32, 80, 736, 2, INK)
	for i in 3:
		_items.append(_text(32 + i * 250, 98, 236, ""))
	rack = _button(32, 132, 236, "", _change.bind(desk.toggle_rack))
	permission = _button(282, 132, 236, "", _change.bind(desk.toggle_permission))
	replace = _button(532, 132, 236, _t("Replace stock", "更换整批物品"), _change.bind(desk.replace_items))
	_text(32, 191, 736, _t("Request    /    Try “Stop!” or “Do you have to label the spool every time?”",
			"输入请求    /    也可以试试“取消。”或“明天早餐吃啥？”"), 15)
	line = LineEdit.new()
	line.text = _t("Label the spool rack.", "给线轴架贴签。")
	line.add_theme_stylebox_override("normal", _paper(Color.WHITE))
	line.add_theme_color_override("font_color", INK)
	line.add_theme_color_override("caret_color", INK)
	line.text_submitted.connect(func(_value: String) -> void: _ask())
	line.text_changed.connect(func(_value: String) -> void: _interrupt())
	_place(line, Vector2(32, 219), Vector2(566, 42))
	preview = _button(612, 219, 156, _t("Preview", "预览"), _ask, MOSS)
	_rect(32, 279, 736, 79, WASH)
	_rect(32, 279, 4, 79, MOSS)
	_heading = _text(50, 288, 610, "", 15)
	_timer = _text(696, 288, 72, "", 15)
	_body = _text(50, 316, 710, "", 18)
	confirm = _button(32, 376, 361, _t("1    Confirm target", "1    确认目标"), _begin, MOSS)
	settle = _button(407, 376, 361, _t("2    Apply label", "2    贴签"), _apply, MOSS)
	confirm.button_down.connect(func() -> void: _confirm_press = port.pending())
	settle.button_down.connect(func() -> void: _settle_press = port.pending())
	_text(32, 433, 736, _t("30 s per request. Only step 2 labels an item. Editing the request stops it.",
			"每次请求有效期 30 秒。只有第 2 步会贴签。修改输入即可停止。"), 15)
