extends Control

const ASK := ["头班船几点开？", "过河多少钱？", "附近有客栈吗？"]
const ASK_EN := ["When is the first boat?", "How much is the fare?", "Where can I stay?"]
const INK := Color("173238")
const CREAM := Color("fff1cd")

var _font := SystemFont.new()
var _input: LineEdit
var _answer: Label
var _status: Label
var _buttons: Array[Button] = []
var _client: Node
var _en := false
var _title: Label
var _nameplate: Label
var _bridge := false
var _copy := {}


func _ready() -> void:
	_font.font_names = PackedStringArray(["Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Droid Sans Fallback", "sans-serif"])
	_client = get_node("/root/GameCueAI")
	# Calibrated for this small set of ferry intents. The plugin keeps its general defaults.
	_client.min_similarity = 0.60
	_client.min_margin = 0.10
	_client.bundle_ready.connect(_on_bundle)
	_en = OS.get_locale_language() != "zh"
	for arg in OS.get_cmdline_user_args():
		if arg in ["--en", "--zh"]:
			_en = arg == "--en"
		if arg.begins_with("--bridge="):
			var port := int(arg.get_slice("=", 1))
			if _client.configure_bridge(port, OS.get_environment("GAMEAI_TOKEN")):
				_bridge = true
	_title = _label("", 53, 34, 610, 58, 38, INK)
	_label("GAMECUE AI     /     GODOT  4", 57, 97, 420, 22, 14, INK)
	_nameplate = _label("", 56, 306, 300, 34, 20, Color("fac481"))
	_status = _label("", 425, 309, 518, 28, 15, Color("b9d4c6"))
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_answer = _label("", 56, 343, 890, 72, 22, CREAM)
	_answer.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	for i in ASK.size():
		_button("", 56 + i * 221, 425, 208, _preset.bind(i))
	_input = LineEdit.new()
	_input.position = Vector2(56, 493)
	_input.size = Vector2(734, 50)
	_input.max_length = 160
	_input.add_theme_font_override("font", _font)
	_input.add_theme_font_size_override("font_size", 18)
	_input.add_theme_color_override("font_color", CREAM)
	_input.add_theme_color_override("font_placeholder_color", Color("a9c6bc"))
	_input.add_theme_stylebox_override("normal", _style(Color("10282e"), Color("57756f")))
	_input.text_submitted.connect(_ask)
	add_child(_input)
	_button("", 804, 493, 139, func(): _ask(_input.text), true)
	_button("", 832, 40, 112, func(): _language(not _en))
	_buttons[4].size.y = 38
	_language(_en)
	queue_redraw()
	if "--verify-bundle" in OS.get_cmdline_user_args():
		_verify_bundle.call_deferred()


func _language(english: bool) -> void:
	var path := "res://data/ferry.en.json" if english else "res://data/ferry.json"
	if _client.load_pack(path) != OK:
		push_error("Unable to load " + path)
		return
	_en = english
	_title.text = "North Bay Ferry" if _en else "北 湾 渡 口"
	_nameplate.text = "Cen  /  Ferryman" if _en else "摆渡人 · 阿岑"
	_answer.text = "Missed it by a bend in the river. What did you want to know?" if _en else "来晚喽，船已经过了那道山口。要问点什么？"
	_answer.add_theme_font_size_override("font_size", 22)
	for i in ASK.size():
		_buttons[i].text = ASK_EN[i] if _en else ASK[i]
	_buttons[3].text = "Ask" if _en else "问一问"
	_buttons[4].text = "中文" if _en else "English"
	_input.clear()
	_input.placeholder_text = "Ask your own question…" if _en else "也可以自己问一句……"
	_copy = {"offline": "Scripted line", "intent": "Semantic match", "generate": "Generated"} if _en else {"offline": "预写台词", "intent": "语义匹配", "generate": "即时生成"}
	_on_bundle(_client.bundle_status)


func _preset(index: int) -> void:
	_ask(ASK_EN[index] if _en else ASK[index])


func _on_bundle(status: Dictionary) -> void:
	if _status == null or not _input.editable:
		return
	if _bridge:
		_status.text = "Local bridge" if _en else "本机服务"
	elif status.state == "warming":
		_status.text = "Loading local models…" if _en else "正在准备离线模型…"
	else:
		_status.text = _copy[status.tier] + ("  /  Ready" if _en else "  /  就绪")


func _verify_bundle() -> void:
	var started := Time.get_ticks_msec()
	while _client.bundle_status.state == "warming" and Time.get_ticks_msec() - started < 90000:
		await get_tree().process_frame
	var report := {"status": _client.bundle_status, "startupMs": Time.get_ticks_msec() - started, "answers": []}
	_language(false)
	for cap in ["auto", "intent", "offline"]:
		var cue: Dictionary = _client.get_cue("ferry.ask")
		cue.input = "渡一次船要多少钱？"
		var reply: Dictionary = await _client.run_cue(cue, cap)
		report.answers.append(reply)
	report.routes = []
	for question in ["我想赶最早的船", "票价多少？", "我想住店", "今天下雨吗？"]:
		var trial: Dictionary = _client.get_cue("ferry.ask")
		trial.input = question
		var response: Dictionary = await _client.run_cue(trial, "intent")
		report.routes.append(response.get("routeId"))
	_language(true)
	report.english = []
	for cap in ["auto", "intent", "offline"]:
		var english: Dictionary = _client.get_cue("ferry.ask")
		english.input = ASK_EN[1]
		report.english.append(await _client.run_cue(english, cap))
	print("GAMECUE_BUNDLE " + JSON.stringify(report))
	get_tree().quit()


func _ask(question: String) -> void:
	if question.strip_edges().is_empty() or not _input.editable:
		return
	_input.text = question
	_input.editable = false
	for button in _buttons:
		button.disabled = true
	_status.text = "Waiting for Cen…" if _en else "等阿岑回话……"
	var cue: Dictionary = _client.get_cue("ferry.ask")
	cue.input = question
	var reply: Dictionary = await _client.run_cue(cue)
	if not is_inside_tree():
		return
	if not reply.is_empty():
		_answer.text = reply.text
		_answer.add_theme_font_size_override("font_size", 16 if reply.text.length() > 74 else 22)
		var label: String = _copy[reply.tier]
		var reasons := {"ok": "已回应", "offline": "离线", "unavailable": "服务未连接", "timeout": "超时",
			"lowConfidence": "未听清", "busy": "忙碌", "invalidOutput": "回答无效", "backendError": "模型不可用",
			"promptTooLong": "问题过长"}
		var reason: String = reply.reason.capitalize() if _en else reasons.get(reply.reason, reply.reason)
		_status.text = "%s   /   %s   ·   %d ms" % [label, reason, reply.elapsedMs]
	else:
		_status.text = "Cancelled" if _en else "本次对话已取消"
	_input.editable = true
	for button in _buttons:
		button.disabled = false


func _label(value: String, x: int, y: int, w: int, h: int, px: int, color: Color) -> Label:
	var node := Label.new()
	node.position = Vector2(x, y)
	node.size = Vector2(w, h)
	node.add_theme_font_override("font", _font)
	node.add_theme_font_size_override("font_size", px)
	node.add_theme_color_override("font_color", color)
	node.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	node.text = value
	add_child(node)
	return node


func _style(fill: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(1)
	style.set_content_margin_all(10.0)
	style.set_corner_radius_all(3)
	return style


func _button(title: String, x: int, y: int, w: int, action: Callable, accent := false) -> void:
	var button := Button.new()
	button.position = Vector2(x, y)
	button.size = Vector2(w, 50)
	button.text = title
	button.add_theme_font_override("font", _font)
	button.add_theme_font_size_override("font_size", 17)
	var fg := INK if accent else CREAM
	for key in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		button.add_theme_color_override(key, fg)
	button.add_theme_stylebox_override("normal", _style(Color("f4bb70") if accent else INK, Color("68867e")))
	button.add_theme_stylebox_override("hover", _style(Color("ffd99b") if accent else Color("34524f"), CREAM))
	button.add_theme_stylebox_override("pressed", _style(Color("dca86a") if accent else Color("10282e"), CREAM))
	button.pressed.connect(action)
	add_child(button)
	_buttons.append(button)


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1000, 600), INK)
	for y in 200:
		draw_line(Vector2(0, y), Vector2(1000, y), Color("a2c0b7").lerp(Color("ffda9d"), y / 200.0))
	draw_circle(Vector2(720, 105), 53, Color("fff0b8"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 43
	for i in 3:
		var points := PackedVector2Array([Vector2(0, 212)])
		for x in range(0, 1010, 10):
			var ridge := 152.0 + 19 * i + 13 * sin(0.017 * x + 3 * i) + 8 * sin(0.035 * x + i)
			ridge -= (maxf(0.0, x - 727) * 0.25 + maxf(0.0, 260 - x) * 0.06)
			points.append(Vector2(x, ridge + rng.randf_range(-3, 3)))
		points.append(Vector2(1000, 212))
		draw_colored_polygon(points, [Color("99a995"), Color("648c80"), Color("356561")][i])
	draw_rect(Rect2(0, 201, 1000, 91), Color("49817a"))
	for i in 200:
		var p := Vector2(rng.randf_range(0, 975), rng.randf_range(203, 289))
		var lit := absf(p.x - 712) < (p.y - 190) * 0.83
		draw_line(p, p + Vector2(rng.randf_range(5, 46), 0), Color("eac787") if lit else Color("68968b"), rng.randf_range(0.5, 2.1))
	# Ferry, canvas awning, mooring posts and a lantern.
	for i in 5:
		draw_line(Vector2(441 + i * 10, 254 + i * 3), Vector2(595 - i * 13, 254 + i * 3), Color("335f5c"), 2)
	draw_colored_polygon(PackedVector2Array([Vector2(395, 233), Vector2(464, 240), Vector2(649, 236), Vector2(611, 252), Vector2(437, 252)]), INK)
	draw_line(Vector2(437, 240), Vector2(616, 240), Color("ab8753"), 2)
	for x in [470, 574]:
		draw_line(Vector2(x, 205), Vector2(x, 242), INK, 4)
	draw_colored_polygon(PackedVector2Array([Vector2(451, 209), Vector2(482, 193), Vector2(545, 193), Vector2(591, 209)]), INK)
	draw_line(Vector2(571, 207), Vector2(590, 207), INK, 2)
	draw_line(Vector2(585, 207), Vector2(585, 215), INK, 2)
	draw_circle(Vector2(585, 220), 5, Color("ffc071"))
	draw_colored_polygon(PackedVector2Array([Vector2(601, 238), Vector2(611, 204), Vector2(619, 202), Vector2(627, 237)]), INK)
	draw_circle(Vector2(614, 197), 7, INK)
	draw_colored_polygon(PackedVector2Array([Vector2(599, 197), Vector2(612, 186), Vector2(628, 193)]), INK)
	draw_line(Vector2(616, 210), Vector2(635, 214), INK, 4)
	draw_line(Vector2(610, 169), Vector2(665, 266), INK, 2)
	draw_line(Vector2(648, 267), Vector2(678, 267), Color("99b4a3"), 2)
	draw_rect(Rect2(0, 260, 322, 13), INK)
	for x in [24, 114, 238, 298]:
		draw_rect(Rect2(x, 227, 14, 65), INK)
		draw_rect(Rect2(x - 2, 236, 18, 5), Color("a5855f"))
	for spans in [[31, 121], [121, 245], [245, 305]]:
		var rope := PackedVector2Array()
		for i in 13:
			rope.append(Vector2(lerpf(spans[0], spans[1], i / 12.0), 237 + 14 * sin(PI * i / 12)))
		draw_polyline(rope, Color("33413a"), 2.5, true)
	for i in 5:
		var p := Vector2(410 + i * 30, 70 + 12 * sin(i * 1.2))
		draw_polyline(PackedVector2Array([p - Vector2(8, 4), p, p + Vector2(7, -5)]), INK, 1.5, true)
