extends Control

const ASK := ["头班船几点开？", "过河多少钱？", "附近有客栈吗？"]
const ASK_EN := ["When is the first boat?", "How much is the fare?", "Where can I stay?"]
const INK := Color("173238")
const CREAM := Color("fff1cd")

var _side := preload("res://addons/gamecue_ai/side_dialogue.gd").new()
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
@export var inn_closed := false
const Access := preload("res://addons/gamecue_ai/control_access.gd")
var _copy := {}
var _mode := 0
var _modes: Array[Button] = []
var _guide := preload("res://demo/guide.gd").new()
var _targets := {}
var _request := {}
var _serial := 0
var _style_button := Button.new()
var _style_index := 0
const STYLES := ["reserved", "warm", "recorded"]
var _frames := preload("res://addons/gamecue_ai/frame_policy.gd").new()


func _ready() -> void:
	_font.font_names = PackedStringArray(["Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Droid Sans Fallback", "sans-serif"])
	_client = get_node("/root/GameCueAI")
	_client.bundle_ready.connect(_on_bundle)
	_en = OS.get_locale_language() != "zh"
	for arg in OS.get_cmdline_user_args():
		if arg in ["--en", "--zh"]:
			_en = arg == "--en"
		if arg == "--inn-closed":
			inn_closed = true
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
	var modes := HBoxContainer.new()
	modes.position = Vector2(364, 40)
	modes.add_theme_constant_override("separation", 3)
	add_child(modes)
	for i in 3:
		var button := Button.new()
		button.custom_minimum_size = Vector2(94, 38)
		button.add_theme_font_override("font", _font)
		button.add_theme_font_size_override("font_size", 16)
		button.add_theme_color_override("font_color", CREAM)
		button.add_theme_stylebox_override("hover", _style(Color("34524f"), CREAM))
		button.pressed.connect(_select.bind(i))
		modes.add_child(button)
		_modes.append(button)
	_style_button.custom_minimum_size = Vector2(153, 38)
	_style_button.add_theme_font_override("font", _font)
	_style_button.add_theme_font_size_override("font_size", 15)
	_style_button.add_theme_color_override("font_color", CREAM)
	_style_button.add_theme_stylebox_override("normal", _style(Color("72432c"), CREAM))
	_style_button.add_theme_stylebox_override("hover", _style(Color("875434"), CREAM))
	_style_button.pressed.connect(_switch_style)
	modes.add_child(_style_button)
	for key in ["dock_end", "inn_gate"]:
		var marker := Marker2D.new()
		marker.position = Vector2(283 if key == "dock_end" else 51, 259)
		add_child(marker)
		_targets[key] = marker
	_guide.position = Vector2(156, 259)
	add_child(_guide)
	_button("Rain House", 764, 94, 178, _open_cabin)
	_buttons[5].size.y = 34
	_language(_en)
	queue_redraw()
	if "--verify-bundle" in OS.get_cmdline_user_args():
		_verify_bundle.call_deferred()
	elif "--check-control" in OS.get_cmdline_user_args():
		_check_control.call_deferred()
	elif "--check-specialists" in OS.get_cmdline_user_args():
		_check_specialists.call_deferred()


func _check_specialists() -> void:
	var limit := Time.get_ticks_msec() + 60000
	while _client.bundle_status.state == "warming" and Time.get_ticks_msec() < limit:
		await get_tree().process_frame
	var ok: bool = _client.has_specialists()
	var checks := []
	for english in [false, true]:
		_language(english)
		var cue: Dictionary = _client.get_cue("ferry.ask")
		cue.language = "en" if english else "zh-CN"
		cue.input = ASK_EN[1] if english else ASK[1]
		var a: Dictionary = await _client.specialize(cue, "fast", 100)
		var r := _example("control", english)
		r.input = "Who runs that hotel?" if english else "别带我去码头"
		var stop: Dictionary = await _client.specialize(r, "review", 100)
		if english:
			r.input = "What's the name of that lodge?"
			var uncertain: Dictionary = await _client.specialize(r, "auto", 100)
			ok = ok and uncertain.action == "stop" and not uncertain.requiresConfirmation
			ok = ok and uncertain.reason == "lowConfidence" and uncertain.review.get("recoveryBlocked", false)
		r.input = "Walk toward the ferry" if english else "领路到码头"
		var move: Dictionary = await _client.specialize(r, "fast", 100)
		var panel: Dictionary = await _client.specialize(r, "review", 100)
		var votes: Array = panel.review.get("votes", [])
		ok = ok and a.routeId == "fare" and stop.action == "stop" and not stop.requiresConfirmation
		ok = ok and move.choiceId == "pier" and move.requiresConfirmation and votes.size() > 0
		_select(1)
		var position_before := _guide.position
		_style_button.pressed.emit()
		_style_button.pressed.emit()
		await get_tree().create_timer(0.14).timeout
		ok = ok and _guide.get("_clip_id") == "greet" and _guide.get("_signals").nod > 0.1
		ok = ok and _guide.position == position_before
		_style_button.pressed.emit()
		ok = ok and _guide.get("_clip_id") == ""
		await _ask(r.input)
		await get_tree().physics_frame
		ok = ok and _guide.position == position_before and _buttons[0].text in _answer.text
		_preset(0)
		await get_tree().physics_frame
		await get_tree().physics_frame
		ok = ok and _guide.position.x > position_before.x
		_preset(2)
		ok = ok and _guide.velocity.is_zero_approx()
		var was_closed := inn_closed
		inn_closed = true
		var halted := _guide.position
		_preset(1)
		await get_tree().physics_frame
		ok = ok and _guide.position == halted and ("locked" if english else "落锁") in _answer.text
		inn_closed = was_closed
		checks.append([a.routeId, stop.choiceId, move.choiceId, votes])
	print("GAMECUE_SPECIALISTS " + JSON.stringify({"ok": ok, "checks": checks, "status": _client.bundle_status}))
	get_tree().quit(0 if ok else 3)


func _open_cabin() -> void:
	_client.cancel_current()
	get_tree().change_scene_to_file("res://demo/cabin.tscn")


func _language(english: bool) -> void:
	_buttons[5].text = "Rain House" if english else "雨夜小屋"
	var path := "res://data/ferry.en.json" if english else "res://data/ferry.json"
	if _client.load_pack(path) != OK:
		push_error("Unable to load " + path)
		return
	_en = english
	_side.configure(JSON.parse_string(FileAccess.get_file_as_string("res://data/side_dialogue.json")),int(_en))
	var cue: Dictionary = _client.get_cue("ferry.ask")
	cue.language = "en" if english else "zh-CN"
	var questions := ASK_EN if english else ASK
	_frames.bind_answers(cue, {questions[0]: "time", questions[1]: "fare", questions[2]: "inn"})
	_select(_mode)


func _switch_style() -> void:
	_style_index = (_style_index + 1) % STYLES.size()
	_select(1)


func _select(mode: int) -> void:
	_serial += 1
	_frames.clear()
	if not _input.editable:
		_client.cancel_current()
	_unlock()
	_mode = mode
	_matching(mode == 1)
	_guide.halt()
	_guide.visible = mode == 1
	_style_button.visible = mode == 1
	if mode == 1:
		_style_button.text = (["Style · Reserved", "Style · Warm", "Style · Recorded"] if _en else ["反应 · 克制", "反应 · 亲切", "反应 · 示范曲线"])[_style_index]
		_style_button.tooltip_text = "Switch style and replay the greeting" if _en else "切换反应风格，重新播放问候"
		_guide.set_style(STYLES[_style_index])
		_guide.react("encounter.traveler", [], _guide.revision)
	for i in _modes.size():
		_modes[i].text = ["Talk", "Guide", "Bag"][i] if _en else ["问船", "带路", "行囊"][i]
		_modes[i].add_theme_stylebox_override("normal", _style(INK if i == mode else Color("49675f"), CREAM if i == mode else Color("57756f")))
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
	if mode > 0:
		_request = _example("control" if mode == 1 else "search", _en)
		var presets: Array
		if mode == 1:
			_nameplate.text = "Lin  /  Guide" if _en else "引路人 · 小林"
			_answer.text = "Type a direction to preview a destination. Press a button to move or stop." if _en else "输入一句话，先看看小林打算去哪儿。点下方按钮才会出发，随时可以停下。"
			presets = ["Walk to the pier", "Run to the inn", "Stop"] if _en else ["走到码头", "跑回客栈", "立即停下"]
			_buttons[3].text = "Request" if _en else "请带路"
		else:
			_nameplate.text = "Bag  /  5 items" if _en else "随身行囊 · 五件物品"
			_answer.text = "Umbrella, lantern, ticket, tea, map. Try a name or describe what you need." if _en else "油纸伞、手提灯笼、船票、热茶、河谷地图。试试说出你需要什么。"
			presets = ["Rain", "Light", "Ticket"] if _en else ["挡雨", "照明", "渡河"]
			_buttons[3].text = "Search" if _en else "查找"
		for i in 3:
			_buttons[i].text = presets[i]
		_input.placeholder_text = _request.input
	_copy = {"offline": "Scripted line", "intent": "Semantic match", "generate": "Generated"} if _en else {"offline": "预写台词", "intent": "语义匹配", "generate": "即时生成"}
	_on_bundle(_client.bundle_status)


func _matching(guide: bool) -> void:
	if guide:
		preload("res://demo/guide.gd").configure_matching(_client)
	else:
		_client.min_similarity = 0.60
		_client.min_margin = 0.10


func _access(_id: String, target: String) -> String:
	if inn_closed and target == "inn_gate":
		return "inn.locked"
	var destination: Variant = _targets.get(target)
	if not is_instance_valid(destination) or not destination.is_inside_tree() or destination.is_queued_for_deletion():
		return "unavailable"
	return ""


func _blocked(reason: String) -> void:
	_guide.halt()
	_status.text = "Blocked" if _en else "暂时过不去"
	if reason == "inn.locked":
		_answer.text = "The inn is locked for the night. We'll have to wait here." if _en else "客栈已经落锁了。咱先在这儿等一等。"
	else:
		_answer.text = "That path is closed." if _en else "这条路现在走不通。"


func _preset(index: int) -> void:
	if _mode == 1:
		_frames.clear()
		_serial += 1
		if not _input.editable:
			_client.cancel_current()
			_unlock()
		var option: Dictionary = _request.options[index]
		if option.action not in ["stop", "idle"]:
			var denied := _access(option.id, option.targetId)
			if not denied.is_empty():
				_blocked(denied)
				return
		_guide.apply_decision({"actorId": _guide.actor_id, "revision": _guide.halt(),
			"action": option.action, "targetId": option.get("targetId"), "pace": option.get("pace", 0)}, _targets)
		_answer.text = _buttons[index].text
		_status.text = "Direct control" if _en else "手动指令"
	elif _mode == 2:
		_ask(_buttons[index].text)
	else:
		_ask(ASK_EN[index] if _en else ASK[index])


func _example(kind: String, english: bool) -> Dictionary:
	var path := "res://data/edge/" + kind + (".en" if english else "") + ".json"
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _on_bundle(status: Dictionary) -> void:
	if _status == null or not _input.editable:
		return
	if _bridge:
		_status.text = "Local bridge" if _en else "本机服务"
	elif status.state == "warming":
		_status.text = "Loading local models…" if _en else "正在准备离线模型…"
	elif _mode > 0:
		var semantic: bool = status.get("files", {}).has("intent")
		if semantic:
			_status.text = "Semantic match" if _en else "语义匹配"
		elif _mode == 1:
			_status.text = "Direct control only" if _en else "仅手动指令"
		else:
			_status.text = "Keyword search" if _en else "关键词检索"
	else:
		_status.text = _copy[status.tier] + ("  /  Ready" if _en else "  /  就绪")


func _check_control() -> void:
	_matching(true)
	# Require the declared tier. An unavailable model must not look like an offline pass.
	var args := OS.get_cmdline_user_args()
	var cap := "offline" if "--offline" in args else "intent"
	var started := Time.get_ticks_msec()
	while _client.bundle_status.state == "warming" and Time.get_ticks_msec() - started < 90000:
		await get_tree().process_frame
	var result := {}
	var passed := true
	for english in [false, true]:
		var report: Dictionary = await _client.check_control(_example("control", english), _example("checks", english), cap)
		result["en" if english else "zh-CN"] = report
		passed = passed and report.get("ok", false)
	print("GAMECUE_CONTROL " + JSON.stringify(result))
	get_tree().quit(0 if passed else 3)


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
	var bag := _example("search", false)
	report.search = []
	for query in ["能挡雨的东西", "晚上看不清路用什么照明", "渡河需要出示什么", "船票", "怎么升级马厩"]:
		bag.input = query
		report.search.append(await _client.search(bag))
	var route := _example("control", false)
	_matching(true)
	report.control = []
	report.checks = []
	for english in [false, true]:
		var cap := "offline" if _client.bundle_status.tier == "offline" else "intent"
		report.checks.append(await _client.check_control(_example("control", english), _example("checks", english), cap))
	for command in ["带我去坐船", "回到岸边的客栈", "原地等我"]:
		route.input = command
		report.control.append(await _client.decide_control(route, "intent"))
	_matching(false)
	report.play = []
	for cue in _example("gameplay", false).cues.slice(0, 4):
		var sample: Dictionary = await _client.run_cue(cue, "intent")
		report.play.append(sample.get("choiceId") if sample.get("choiceId") != null else sample.get("routeId"))
	report.media = []
	for kind in ["image", "video"]:
		var asset: Dictionary = await _client.generate_media(_example(kind, false))
		report.media.append(asset.assetId)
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
	if _side.recognizes(question) and not _side.is_stop(question):
		var aside := _side.turn(question,["ferry","guide","bag"][_mode],false)
		if aside.route == "unrelated":
			_answer.text = aside.text
			_answer.add_theme_font_size_override("font_size", 16 if aside.text.length() > 60 else 22)
			_status.text = ("Aside · local" if _en else "闲聊 · 本地")
			return
	_input.editable = false
	for button in _buttons:
		button.disabled = true
	var serial := _serial
	if _mode > 0:
		_status.text = "Checking…" if _en else "正在判断…"
		var issued_ms := Time.get_ticks_msec()
		var request := _request.duplicate(true)
		request.input = question
		var result: Dictionary
		if _mode == 1:
			_buttons[2].disabled = false
			request.revision = _guide.halt()
			if _client.has_specialists():
				result = await _frames.suggest(_client, request)
			else:
				result = await _client.preview_control(request, "intent")
		else:
			result = await _client.search(request, "intent")
		if serial != _serial or not is_inside_tree():
			return
		_display_result(result, issued_ms, request)
		_unlock()
		return
	_status.text = "Waiting for Cen…" if _en else "等阿岑回话……"
	var cue: Dictionary = _client.get_cue("ferry.ask")
	cue.input = question
	var reply: Dictionary
	cue.language = "en" if _en else "zh-CN"
	if _client.has_specialists() or question in (ASK_EN if _en else ASK):
		reply = await _frames.suggest(_client, cue)
	else:
		reply = await _client.run_cue(cue)
	if not is_inside_tree() or serial != _serial:
		return
	if not reply.is_empty():
		_answer.text = reply.text
		_answer.add_theme_font_size_override("font_size", 16 if reply.text.length() > 74 else 22)
		var label: String = _copy[reply.tier]
		var reasons := {"ok": "已回应", "authored": "预设问题", "offline": "离线", "unavailable": "服务未连接", "timeout": "超时",
			"lowConfidence": "未听清", "busy": "忙碌", "invalidOutput": "回答无效", "backendError": "模型不可用",
			"promptTooLong": "问题过长"}
		var reason: String = reply.reason.capitalize() if _en else reasons.get(reply.reason, reply.reason)
		_status.text = "%s   /   %s   ·   %d ms" % [label, reason, reply.elapsedMs]
	else:
		_status.text = "Cancelled" if _en else "本次对话已取消"
	_unlock()


func _display_result(result: Dictionary, issued_ms := -1, snapshot := {}) -> void:
	if result.is_empty():
		_status.text = "Invalid or cancelled" if _en else "请求无效或已取消"
		return
	var source: String = "Semantic match" if _en else "语义匹配"
	if _mode == 1:
		if result.actorId != _guide.actor_id or result.revision != _guide.revision:
			return
		if result.action not in ["idle", "stop"]:
			var world: Dictionary = (_request if snapshot.is_empty() else snapshot).duplicate(true)
			world.revision = _guide.revision
			var state := Access.assess(world, result, _access)
			if state.get("state") == "blocked":
				_blocked(state.blockReasonId)
				return
			if state.get("state") != "preview":
				return
			# Only a new manual button event can move Lin. Never replay an old prediction.
			for i in _request.options.size():
				if _request.options[i].id == result.choiceId:
					if issued_ms >= 0 and Time.get_ticks_msec() - issued_ms < 180:
						_guide.react("thought.route", [result.choiceId], result.revision)
					var name_of_action: String = _buttons[i].text
					_answer.text = ("Suggested: %s. Press the matching button to go." if _en else "建议「%s」。点击下方同名按钮出发。") % name_of_action
					source = "Preview" if _en else "待确认"
		elif result.reason == "halted":
			source = "Stop phrase" if _en else "命中停步词"
			_answer.text = "Lin stops here." if _en else "小林停下脚步，等你下一句。"
		elif result.source == "model":
			for i in _request.options.size():
				if _request.options[i].id == result.choiceId:
					_answer.text = _buttons[i].text
		else:
			source = "Stopped" if _en else "已停步"
			_answer.text = "No clear direction. Choose a destination below." if _en else "没能确认方向。请点下方按钮，直接告诉小林去哪儿。"
	else:
		if result.source != "model":
			source = "Keyword" if _en else "关键词"
		var found := PackedStringArray()
		for id in result.matches:
			for entry in _request.entries:
				if id == entry.id:
					found.append(entry.label)
		_answer.text = "     /     ".join(found) if not found.is_empty() else ("No match. Try an item name." if _en else "没找到相符物品，试试直接搜物品名。")
	_status.text = "%s   /   %s   ·   %d ms" % [source, result.reason, result.elapsedMs]


func _unlock() -> void:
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
		var p := Vector2(394 + i * 30, 102 + 12 * sin(i * 1.2))
		draw_polyline(PackedVector2Array([p - Vector2(8, 4), p, p + Vector2(7, -5)]), INK, 1.5, true)
