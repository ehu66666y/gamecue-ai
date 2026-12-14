extends "res://habits/harbour.gd"
## One scripted visitor, one host-owned pose. The model can only offer a prompt.
const Motion := preload("res://addons/gamecue_ai/micro_motion.gd")
const COOLDOWN := 5000
const ACTOR := "pier.mei"
const GESTURES := ["brim", "nod", "glance"]
const LANES := ["shift", "nod", "gaze"]
const WINDOWS := [["need", "look_back", 650], ["pause", "look_back", 650], ["need", "look_back", 80]]


# Read-only instrumentation for the 0.6 scorer. suggest() still owns the threshold and timing.
class MeteredHelp extends "res://addons/gamecue_ai/behavior_heads.gd":
	var calls := 0
	var value := 0.0

	func _score(head: Dictionary, features: PackedFloat64Array) -> float:
		value = super._score(head, features)
		calls += 1
		return value


var model := MeteredHelp.new()
var motion := Motion.new()
var pose := {}
var loaded := false
var revision := 0
var seq := 0
var clock := 0.0
var sample_id := 0
var habit := 0
var hidden_view := false
var hands_full := false
var zh := false
var active := false
var invited := false
var scored := false
var until_ms := -1
var cause := ""
var outcome := ""
var buttons := {}
var face: Font


func _ready() -> void:
	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	zh = "--zh" in args and "--en" not in args
	face = get_theme_default_font()
	if OS.get_name() == "Windows" and not face.has_char("雨".unicode_at(0)):
		var local := SystemFont.new()
		local.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"])
		face = local
	var specs := []
	for i in GESTURES.size():
		specs.append({"id":GESTURES[i], "channel":LANES[i], "amount":1.0, "priority":1,
			"attackMs":350, "holdMs":610, "releaseMs":550, "validForMs":250})
	loaded = model.load_profile("res://data/behavior.json") and motion.configure(ACTOR, revision, specs)
	_button("reset", 785, 13, 88, 37)
	_button("lang", 882, 13, 96, 37)
	for i in 3:
		_button("sample" + str(i), 657 + i * 109, 117, 102, 42)
		_button("habit" + str(i), 657 + i * 109, 253, 102, 42)
	_button("sight", 657, 388, 157, 44)
	_button("hands", 820, 388, 157, 44)
	_button("replay", 657, 476, 186, 48)
	_button("stop", 850, 476, 127, 48)
	_take("start")


func _t(en: String, cn: String) -> String:
	return cn if zh else en


func _button(key: String, x: int, y: int, w: int, h: int) -> void:
	var b := Button.new()
	b.position = Vector2(x, y)
	b.size = Vector2(w, h)
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", face)
	b.add_theme_font_size_override("font_size", 16 if key in ["replay", "stop"] else 15)
	b.pressed.connect(choose.bind(key))
	add_child(b)
	buttons[key] = b


func _style(key: String, caption: String, selected := false) -> void:
	var b: Button = buttons[key]
	b.text = caption
	b.disabled = not loaded and key not in ["lang", "reset"]
	var accent := key == "replay" or (key in ["hands", "sight"] and selected)
	var top := key in ["reset", "lang"]
	var fg := PAPER if selected and not accent or top else DEEP
	var bg := ORANGE if accent else DEEP if selected else Color("23554b") if top else Color("fffdf5")
	for state in ["normal", "hover", "pressed", "disabled", "focus"]:
		var box := StyleBoxFlat.new()
		box.bg_color = bg.lightened(0.09) if state == "hover" else bg.darkened(0.08) if state == "pressed" else bg
		box.border_color = Color("a7431f") if state == "focus" else Color("709c89") if top else Color("99ada0")
		box.set_border_width_all(2 if state == "focus" else 0 if selected else 1)
		box.set_corner_radius_all(5)
		box.draw_center = state != "focus"
		b.add_theme_stylebox_override(state, box)
		b.add_theme_color_override("font_" + state + "_color" if state != "normal" else "font_color", fg)
	b.add_theme_color_override("font_hover_pressed_color", fg)


func _labels() -> void:
	_style("reset", _t("Reset", "重置"))
	_style("lang", _t("中文", "English"))
	for i in 3:
		_style("sample" + str(i), [_t("Looks back", "回头求助"), _t("Pauses", "停步回看"), _t("Rapid pair", "快速连发")][i], sample_id == i)
		_style("habit" + str(i), [_t("Caring", "体贴"), _t("Friendly", "热情"), _t("Reserved", "内敛")][i], habit == i)
	_style("sight", _t("View blocked", "视线被挡") if hidden_view else _t("Clear view", "视野清晰"), hidden_view)
	_style("hands", _t("Hands full", "双手正忙") if hands_full else _t("Hand free", "有手空闲"), hands_full)
	_style("replay", _t("Replay cues", "重放线索"), true)
	_style("stop", _t("Interrupt", "打断"))


func now() -> int:
	return 3000 + floori(clock * 1000.0)


func _release() -> void:
	model.cancel()
	active = false
	revision += 1
	seq = 0
	motion.reset(revision)
	motion.sample_into(now(), pose)


func _take(reason: String) -> void:
	_release()
	model.reset()
	until_ms = -1
	_labels()
	_play(reason)


func _play(reason: String) -> void:
	cause = reason
	if not loaded:
		outcome = "error"
		return
	var t := now()
	if t < until_ms:
		# Sending no new cues during the quiet period also keeps the current prompt intact.
		cause = "cooldown"
		return
	invited = false
	scored = false
	if hidden_view:
		outcome = "hidden"
		return
	var batch: Array = WINDOWS[sample_id]
	var events := [
		{"subject":"visitor", "visible":true, "cue":batch[0], "ms":t - int(batch[2])},
		{"subject":"visitor", "visible":true, "cue":batch[1], "ms":t}]
	var before := model.calls
	invited = model.suggest(events, t, COOLDOWN)
	scored = model.calls > before
	if not invited:
		outcome = "quiet"
		return
	until_ms = t + COOLDOWN
	if hands_full:
		_release()
		outcome = "busy"
		return
	seq += 1
	active = motion.try_offer({"actorId":ACTOR, "revision":revision, "sequence":seq,
		"intentId":GESTURES[habit], "issuedMs":t}, t)
	if not active:
		_release()
	outcome = "shown" if active else "error"


func choose(key: String) -> void:
	match key:
		"lang":
			zh = not zh
			_labels()
		"reset":
			sample_id = 0
			habit = 0
			hidden_view = false
			hands_full = false
			_take("reset")
		"replay":
			_play("repeat")
		"stop":
			_release()
			cause = "stop"
			outcome = "stop"
		"sight":
			hidden_view = not hidden_view
			_take("host")
		"hands":
			hands_full = not hands_full
			_take("host")
		_:
			if key.begins_with("sample"):
				sample_id = key.right(1).to_int()
				_take("sample")
			elif key.begins_with("habit"):
				habit = key.right(1).to_int()
				_take("habit")
	queue_redraw()


func _process(delta: float) -> void:
	clock += delta
	if active and not model.pending(now()):
		active = false
		outcome = "expired"
	motion.sample_into(now(), pose)
	queue_redraw()


func _text(x: float, y: float, words: String, px: int, tint: Color, limit := 0) -> void:
	while limit > 0 and px > 11 and face.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > limit:
		px -= 1
	draw_string(face, Vector2(x, y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, tint)


func _draw() -> void:
	if not is_node_ready():
		return
	paint(clock, pose, hidden_view, hands_full, sample_id)
	_box(0, 0, 1000, 64, DEEP)
	_box(0, 448, 634, 152, DEEP)
	_box(634, 64, 366, 536, PAPER)
	# Berth marker and title
	draw_arc(Vector2(33, 20), 4, 0, TAU, 18, ORANGE, 2.5, true)
	_line(33, 24, 33, 45, ORANGE, 3)
	_line(24, 29, 42, 29, ORANGE, 3)
	_stroke([20,35, 23,41, 33,46, 43,41, 46,35], ORANGE, 3)
	_poly([18,33, 26,35, 19,40], ORANGE)
	_poly([48,33, 40,35, 47,40], ORANGE)
	_text(60, 42, _t("Rain at Pier 7", "七号码头的雨"), 27, PAPER)
	_text(270, 39, _t("COMPANION HABITS", "同伴的习惯动作"), 14, Color("c2dccd"))
	if active:
		_box(210, 210, 158, 44, PAPER)
		_poly([347, 253, 368, 245, 378, 267], PAPER)
		_text(224, 239, _t("Need a hand?", "要我帮忙吗？"), 18, DEEP, 133)
	_controls()
	_readout()


func _controls() -> void:
	var grey := Color("3d6056")
	for y in [218, 344, 457]:
		_line(657, y, 977, y, Color("c6d0c4"), 1)
	for i in 3:
		var y: int = [100, 243, 375][i]
		var title: String = [_t("Visitor cues", "来客的线索"), _t("Mei's personality", "小梅的性格"), _t("World checks", "现场条件")][i]
		_text(657, y, "0" + str(i + 1), 15, Color("ac411d"))
		_text(693, y, title, 21, DEEP)
	var action := _t("Pause", "停步") if sample_id == 1 else _t("Need", "需要帮助")
	_text(657, 186, action + _t("   →   Look back", "   →   回头"), 17, DEEP)
	_text(657, 207, _t("%d ms apart    /    3 s window", "间隔 %d 毫秒    /    观察窗口 3 秒") % WINDOWS[sample_id][2], 14, grey, 315)
	var detail: String = [_t("Dips her umbrella toward the visitor.", "稍稍朝来客那边压低伞檐。"),
		_t("Greets the visitor with a nod.", "朝来客点点头，打声招呼。"),
		_t("Turns for a quiet sidelong glance.", "不动声色地侧头看一眼。")][habit]
	_text(657, 322, detail, 16, grey, 320)
	_text(657, 554, _t("Change a setting to start a fresh trial.", "切换条件会清空上次试验并重新观察。"), 15, DEEP, 320)
	_text(657, 579, _t("Replay keeps the 5 s cooldown.", "重放保留 5 秒冷却。动作只影响姿势。"), 15, grey, 320)


func _readout() -> void:
	var soft := Color("b6d7c9")
	var result := _t("Offer help", "建议询问") if invited else _t("No offer", "不建议")
	if not scored:
		result = _t("Not run", "未运行")
	var score := "%.2f" % model.value if scored else "—"
	var move: String = [_t("Umbrella dip", "压低伞檐"), _t("Nod", "点头"), _t("Side glance", "侧头一瞥")][habit]
	var status: String = {"quiet":_t("Stay idle", "保持原状"), "hidden":_t("No sight", "视线受阻"),
		"stop":_t("Interrupted", "已打断"), "busy":_t("Hands full", "双手正忙"),
		"shown":move, "expired":_t("Prompt ended", "提示结束"), "error":_t("Load failed", "资源异常")}.get(outcome, "")
	_text(24, 478, _t("INT8  /  THRESHOLD", "INT8 得分与阈值"), 14, soft)
	var comparison := " ≥ 0.50" if invited else " < 0.50"
	_text(24, 511, score + comparison if scored else score, 22, ORANGE)
	_text(222, 478, _t("MODEL", "模型判断"), 14, soft)
	_text(222, 511, result, 22, PAPER, 175)
	_text(418, 478, _t("HOST RESPONSE", "游戏响应"), 14, soft)
	_text(418, 511, status, 22, PAPER, 196)
	var remain := maxi(0, until_ms - now())
	_box(24, 533, 584, 3, Color("456d60"))
	if remain > 0:
		_box(24, 533, 584.0 * remain / COOLDOWN, 3, ORANGE)
	var why: String
	if not loaded:
		why = _t("Missing profile or pose catalog", "缺少模型或动作配置")
	elif cause == "cooldown" and remain > 0:
		why = _t("Replay held. No fresh score.", "冷却期，重放没有再次评分。")
	elif outcome == "expired":
		why = _t("1.8 s prompt ended. No action taken.", "1.8 秒提示结束，没有执行任务。")
	elif outcome == "busy":
		why = _t("Host veto. Pose and prompt suppressed.", "手上有货，游戏拦下了提示和动作。")
	elif outcome == "hidden":
		why = _t("Host withheld cues behind the screen.", "遮挡物隔开视线，游戏不提交线索。")
	elif outcome == "stop":
		why = _t("Prompt cleared. Pose reset.", "已撤销提示并复位姿势。")
	elif outcome == "quiet":
		why = _t("Below 0.50. Mei stays still.", "得分未到 0.50，小梅没有反应。")
	else:
		why = {"start":_t("First look", "首次观察"), "sample":_t("Cues changed", "切换线索"),
			"habit":_t("Habit changed", "切换性格"), "host":_t("World changed", "现场改变"),
			"reset":_t("Reset", "已重置"), "repeat":_t("Replay", "重新观察")}.get(cause, "")
		why += _t("   /   Prompt only. No task started.", "   /   只给出提示，不执行任务。")
	_text(24, 571, why, 16, PAPER, 434)
	var timer := _t("Cooldown %.1f s", "冷却 %.1f 秒") % (remain / 1000.0) if remain > 0 else _t("Ready", "可重放")
	_text(478, 571, timer, 16, ORANGE, 135)
