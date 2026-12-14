extends Control
## A standalone, offline host example. F6 on lookout.tscn starts the exercise.
const Room := preload("res://demo/lookout_room.gd")
const Art := preload("res://demo/lookout_art.gd")
const PAPER := Color("fff1cc")
const HONEY := Color("ffc675")
const MINT := Color("9ad6c1")
const QUIET := Color("bfd1c7")
const INK := Color("172d30")
const KEYS := {
	KEY_A: "left", KEY_LEFT: "left", KEY_D: "right", KEY_RIGHT: "right",
	KEY_W: "screen", KEY_F: "turn", KEY_L: "listen",
	KEY_P: "preview", KEY_C: "confirm", KEY_ESCAPE: "cancel",
	KEY_X: "swap", KEY_H: "permission", KEY_T: "skip", KEY_R: "reset"
}
const CAPS := {"left":"A", "right":"D", "turn":"F", "screen":"W", "listen":"L",
	"preview":"P", "confirm":"C", "cancel":"Esc", "swap":"X", "permission":"H", "skip":"T", "reset":"R"}
const ACTIONS := ["preview", "confirm", "cancel"]
const PLAY := ["left", "right", "turn", "screen", "listen"]
const HOST := ["swap", "permission", "skip"]
const HEAD := ["home", "reset", "language"]

signal return_requested

var room := Room.new()
var art := Art.new()
var stage := Control.new()
var en := false
var buttons := {}
var labels := {}
var _font := SystemFont.new()
var _bold := SystemFont.new()
var _styles := {}
var _pressed_token := ""
var _bell: AudioStreamPlayer
var _saved_aspect: Window.ContentScaleAspect
var _saved_size := Vector2i.ZERO
var _ready_ui := false
var _wide := true
var _left := 0.0
var _top := 0.0
var _width := 1000.0
var _strip := 340.0
var _speech := 378.0
var _controls := 474.0
var _foot := 560.0


func _say(zh: String, english: String) -> String:
	return english if en else zh


func _ready() -> void:
	if not return_requested.has_connections():
		var flags := OS.get_cmdline_user_args()
		en = "--en" in flags or ("--zh" not in flags and OS.get_locale_language() != "zh")
	_saved_aspect = get_window().content_scale_aspect
	_saved_size = get_window().content_scale_size
	_fit_window()
	get_window().size_changed.connect(_fit_window)
	for font in [_font, _bold]:
		font.font_names = PackedStringArray(["Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", "sans-serif"])
	_bold.font_weight = 700
	add_child(room)
	stage.clip_contents = true
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(stage)
	art.w = room
	stage.add_child(art)
	_build_buttons()
	_build_labels()
	_make_chime()
	room.refreshed.connect(_refresh)
	resized.connect(_layout)
	_ready_ui = true
	_layout()


func _exit_tree() -> void:
	if is_instance_valid(_bell):
		_bell.stop()
		_bell.stream = null
	if _ready_ui:
		_ready_ui = false
		get_window().size_changed.disconnect(_fit_window)
		get_window().content_scale_aspect = _saved_aspect
		get_window().content_scale_size = _saved_size


func _fit_window() -> void:
	var window := get_window()
	if window.size.y < 1:
		return
	# Preserve the cabin's logical size in landscape. Stack the controls on
	# narrow displays and restore the project's own settings on scene change.
	var aspect := float(window.size.x) / window.size.y
	var design := Vector2i(1000, 600)
	if aspect < 0.89:
		design = Vector2i(600, 810)
	elif aspect < 1.32:
		design = Vector2i(760, 735)
	if window.content_scale_size != design:
		window.content_scale_size = design
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND


func _make_chime() -> void:
	if DisplayServer.get_name() == "headless":
		return
	# A short, quiet bell struck at the same instant as the anonymous pulse.
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 22050
	var bytes := PackedByteArray()
	bytes.resize(wav.mix_rate * 2)
	for i in wav.mix_rate:
		var t := float(i) / wav.mix_rate
		var note := sin(TAU * 988 * t) + 0.25 * sin(TAU * 2621 * t) * exp(-8.0 * t)
		var envelope := minf(1.0, t * 220) * exp(-5.5 * t) * (1.0 - t)
		bytes.encode_s16(2 * i, int(note * envelope * 21800))
	wav.data = bytes
	_bell = AudioStreamPlayer.new()
	_bell.stream = wav
	add_child(_bell)
	room.chime.connect(_ring)


func _ring() -> void:
	# The spectator hears the same attenuation as Mei, with no source position.
	_bell.volume_db = linear_to_db(clampf(room.heard.get("confidence", 0) * 0.0025, 0.001, 0.25))
	_bell.play()


func _style(bg: String, edge: String) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(bg)
	style.border_color = Color(edge)
	style.set_corner_radius_all(3)
	style.set_border_width_all(1)
	style.content_margin_left = 3
	style.content_margin_right = 3
	return style


func _build_buttons() -> void:
	_styles = {"plain": _style("224347", "507068"), "hover": _style("345753", "9bd2b3"),
		"down": _style("102528", "efb968"), "disabled": _style("193336", "315052"),
		"gold": _style("ffc46c", "ffdfa0"), "bright": _style("ffdc90", "fff0bf"),
		"key": _style("142c30", "59776c"), "hotkey": _style("e49c4c", "a56639"),
		"dim": _style("182f33", "31494c"), "focus": _style("00000000", "ffdda1")}
	for id in HEAD + ACTIONS + PLAY + HOST:
		var button := Button.new()
		button.name = id.capitalize().replace(" ", "")
		button.clip_text = true
		button.add_theme_font_override("font", _bold if id in ACTIONS else _font)
		button.add_theme_stylebox_override("disabled", _styles.disabled)
		button.add_theme_stylebox_override("focus", _styles.focus)
		button.add_theme_color_override("font_disabled_color", Color("79948c"))
		button.add_theme_color_override("font_pressed_color", HONEY)
		button.add_theme_constant_override("outline_size", 0)
		button.pressed.connect(_press.bind(id))
		if id == "confirm":
			button.button_down.connect(_arm)
		if id in CAPS:
			var key := Label.new()
			key.name = "Key"
			key.mouse_filter = Control.MOUSE_FILTER_IGNORE
			key.text = CAPS[id]
			key.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			key.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			key.add_theme_font_override("font", _bold)
			key.add_theme_font_size_override("font_size", 13)
			button.add_child(key)
		buttons[id] = button
		add_child(button)


func _build_labels() -> void:
	for id in ["title", "subtitle", "actor", "counts", "evidence", "heard", "clock",
			"voice", "guide", "receipt", "play", "host", "privacy", "permission"]:
		var label := Label.new()
		label.name = id.capitalize().replace(" ", "") + "Text"
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if id in ["clock", "permission"]:
			label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		label.add_theme_font_override("font", _bold if id in ["title", "actor", "voice", "play", "host"] else _font)
		label.clip_text = true
		labels[id] = label
		add_child(label)


func _arm() -> void:
	_pressed_token = room.ticket.get("token", "")


func _press(id: String) -> void:
	if buttons[id].disabled:
		return
	match id:
		"home":
			_pressed_token = ""
			if is_instance_valid(_bell):
				_bell.stop()
			room.withdraw()
			if return_requested.has_connections():
				return_requested.emit()
			else:
				get_tree().change_scene_to_file("res://demo/cabin.tscn")
		"language":
			en = not en
			_layout()
		"confirm":
			room.request(id, _pressed_token)
			_pressed_token = ""
		_:
			room.request(id)


func _input(event: InputEvent) -> void:
	if not _ready_ui or not event is InputEventKey or not event.pressed or event.echo \
			or event.ctrl_pressed or event.alt_pressed or event.meta_pressed:
		return
	var id: String = KEYS.get(event.keycode, "")
	if id.is_empty():
		return
	get_viewport().set_input_as_handled()
	if id == "confirm":
		_arm()
	if id == "cancel":
		room.request("cancel")
	else:
		_press(id)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_WINDOW_FOCUS_OUT and _ready_ui:
		_pressed_token = ""
		room.withdraw()


func _move(control: Control, x: float, y: float, width: float, height: float) -> void:
	control.position = Vector2(roundf(_left + x), roundf(_top + y))
	control.size = Vector2(roundf(width), roundf(height))


func _row(ids: Array, x: float, y: float, width: float, h: float, weights: Array) -> void:
	var total := 0.0
	for weight in weights:
		total += weight
	var available := width - (ids.size() - 1) * 8
	for i in ids.size():
		var id: String = ids[i]
		var b: Button = buttons[id]
		var dx := roundf(available * weights[i] / total)
		_move(b, x, y, dx, h)
		if id in CAPS:
			var key: Label = b.get_node("Key")
			key.position = Vector2(8, roundf((b.size.y - 22) / 2))
			key.size = Vector2(33 if id == "cancel" else 23, 22)
		x += dx + 8


func _layout() -> void:
	if not _ready_ui:
		return
	_width = minf(size.x, 1140)
	_wide = _width >= 965
	_left = (size.x - _width) / 2
	var body := minf(size.y, 700 if _wide else 836)
	_top = (size.y - body) / 2
	var margin := 22.0 if _wide else 18.0
	var usable := _width - 2 * margin
	var compact := _width < 710
	var header := 54.0
	var strip_h := 38.0 if _wide else 65.0
	var controls_h := 86.0 if _wide else 151.0
	var action_h := 96.0 if _wide else 162.0
	var footer := 40.0 if _wide else 54.0
	var stage_h := minf(_width * 0.286, body - header - strip_h - controls_h - action_h - footer)
	var extra := body - stage_h - header - strip_h - controls_h - action_h - footer
	_strip = header + stage_h
	_speech = _strip + strip_h
	_controls = _speech + action_h + extra * 0.55
	_foot = body - footer
	_move(stage, 0, header, _width, stage_h)
	art.scale = stage.size / Vector2(1000, 286)
	var title_w := 155.0 if en else 59.0
	_move(labels.title, margin+40, 3, title_w, 46)
	labels.subtitle.visible = not compact
	var subtitle_x := margin+title_w+48
	_move(labels.subtitle, subtitle_x, 5, maxf(1, _width-margin-346-subtitle_x), 44)
	_row(HEAD, _width-margin-332, 10, 332, 34, [119, 103, 94])
	if _wide:
		_move(labels.actor, margin, _strip, 114, 38)
		_move(labels.counts, margin+119, _strip, 194, 38)
		_move(labels.evidence, margin+316, _strip, 125, 38)
		_move(labels.heard, margin+442, _strip, 231, 38)
		_move(labels.clock, margin+676, _strip, usable-676, 38)
	else:
		_move(labels.actor, margin, _strip+1, 114, 30)
		_move(labels.counts, margin+119, _strip+1, 198, 30)
		_move(labels.evidence, margin+325, _strip+1, 188, 30)
		_move(labels.heard, margin, _strip+32, 254, 30)
		_move(labels.clock, margin+264, _strip+32, usable-264, 30)
	var action_w := roundf(usable * 0.434) if _wide else usable
	var action_x := _width - margin - action_w
	var voice_w := usable - action_w - 16 if _wide else usable
	var breathing := 0.0 if _wide else minf(38.0, extra * 0.24)
	var top := _speech + (_controls - _speech - action_h - breathing) * 0.5
	_move(labels.voice,margin,top+9,voice_w,38)
	_move(labels.guide,margin,top+48+breathing*0.2,voice_w,25)
	var row_y := top + (39.0 if _wide else 106.0 + breathing)
	_move(labels.receipt,action_x,row_y-32,action_w,30)
	_row(ACTIONS, action_x,row_y,action_w,41,[1.0,1.09,1.0])
	var left_w := roundf(usable * 0.572) if _wide else usable
	var right_w := usable - left_w - 26 if _wide else usable
	var right_x := _width - margin - right_w
	var line_y := _controls + (_foot - _controls - controls_h) * 0.5
	var host_y := line_y if _wide else line_y + 71
	_move(labels.play,margin,line_y, left_w,30)
	_move(labels.host,right_x,host_y,right_w,30)
	_row(PLAY,margin,line_y+32,left_w,38,[0.85,0.95,0.9,1.22,1.08])
	_row(HOST,right_x,host_y+32,right_w,38,[1.0,1.12,0.95])
	if _wide:
		_move(labels.privacy,margin+28,_foot,usable-290,40)
		_move(labels.permission,_width-margin-260,_foot,260,40)
	else:
		_move(labels.privacy,margin+28,_foot,usable-28,25)
		_move(labels.permission,margin,_foot+26,usable,25)
	_refresh()


func _fit_text(control: Control, text: String, width: float, preferred: int) -> void:
	var font := control.get_theme_font("font")
	var px := preferred
	while px > 12 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > width:
		px -= 1
	control.add_theme_font_size_override("font_size", px)


func _label(id: String, value: String, px: int, color: Color) -> void:
	var label: Label = labels[id]
	if label.text != value or label.get_meta("width", -1.0) != label.size.x:
		label.text = value
		_fit_text(label, value, label.size.x - 1, px)
		label.set_meta("width", label.size.x)
	if label.get_theme_color("font_color") != color:
		label.add_theme_color_override("font_color", color)


func _button(id: String, text: String, disabled := false, hot := false) -> void:
	var b: Button = buttons[id]
	var state := [text, disabled, hot, b.size.x]
	if b.get_meta("look", []) == state:
		return
	b.set_meta("look", state)
	b.disabled = disabled
	b.text = text
	var pad := 5.0
	if id in CAPS:
		var key: Label = b.get_node("Key")
		pad = key.position.x + key.size.x + 3
		key.add_theme_color_override("font_color", Color("809d94") if disabled else (INK if hot else HONEY))
		key.add_theme_stylebox_override("normal", _styles.dim if disabled else (_styles.hotkey if hot else _styles.key))
	for mode in ["normal", "hover", "pressed", "disabled"]:
		var normal: StyleBoxFlat = _styles.gold if hot else _styles.plain
		var hover: StyleBoxFlat = _styles.bright if hot else _styles.hover
		var skin: StyleBoxFlat = {"normal":normal, "hover":hover, "pressed":_styles.down, "disabled":_styles.disabled}[mode].duplicate()
		skin.content_margin_left = pad
		skin.content_margin_right = 5
		b.add_theme_stylebox_override(mode, skin)
	b.add_theme_color_override("font_color", INK if hot else PAPER)
	b.add_theme_color_override("font_hover_color", INK if hot else PAPER)
	b.add_theme_color_override("font_focus_color", INK if hot else PAPER)
	_fit_text(b, text, b.size.x-pad-8, 16 if id in ACTIONS else 15)


func _directions(key: String) -> String:
	match key:
		"front": return _say("前方", "ahead")
		"left": return _say("左侧", "left")
		"right": return _say("右侧", "right")
	return _say("方向不明", "unknown")


func _instruments() -> void:
	var f := room.frame
	var count: int = f.get("items", []).size()
	var memory: int = f.get("memory_count", 0)
	var confidence: int = f.get("confidence", 0)
	var evidence := _say("未见目标", "No sight")
	match f.get("reason", ""):
		"fresh_sight": evidence = _say("看清  %d", "Sight  %d") % confidence
		"glimpse": evidence = _say("轮廓  %d", "Glimpse  %d") % confidence
		"last_seen": evidence = _say("曾在%s  %d", "Was %s  %d") % [_directions(f.direction), confidence]
	var heard := _say("尚无声响", "No sound yet")
	if not room.heard.is_empty():
		var direction := _directions(room.heard.direction)
		heard = _say("上次听到  %d · %s", "Last sound  %d · %s") % [room.heard.confidence, direction]
	_label("actor", _say("小梅的感知", "Mei’s senses"), 15, HONEY)
	_label("counts", _say("可用目标  %d     记忆  %d", "Targets  %d     Memory  %d") % [count, memory], 15, PAPER)
	_label("evidence", evidence, 15, MINT if count else QUIET)
	_label("heard", heard, 14, QUIET)
	_label("clock", _say("时钟 %04d    修订 %02d    序列 %04d", "Tick %04d    Rev %02d    Seq %04d") %
		[room.tick, room.revision, room.sequence], 14, QUIET)


func _lines() -> Array:
	if room.opened:
		return [_say("伞撑开了。就放在这儿晾一会儿吧。", "It’s open. Let’s leave it here to dry."),
			_say("本次只开伞一次。按 R 重来，或按 X 换一把。", "One verified action. Press R to reset or X for a new umbrella.")]
	if room.ticket.get("state") == "running":
		return [_say("准备好了，我要撑伞了。", "I’m ready to open it."),
			_say("生效前仍会复核。按 Esc 取消，或按 X 换伞。", "One last check before it opens. Esc cancels. X swaps the umbrella.")]
	if room.ticket.get("state") == "preview":
		return [_say("要我撑开这把红伞吗？", "Shall I open this red umbrella?"),
			_say("按 C 确认。也可以按 F 转身或 T 快进，让预览失效。", "Confirm with C. F turns Mei away. T skips past expiry.")]
	if not room.permitted:
		return [_say("我现在不能动架子上的东西。", "The rack is off limits to me."),
			_say("按 H 恢复许可。权限变化会清空之前的记忆。", "Press H to allow access. Changing permissions clears memory.")]
	if room.moving():
		return [_say("等我看清楚。", "Let me get a better look."),
			_say("停稳后会重新检查距离、朝向和遮挡。", "Distance, facing and obstructions are checked again when still.")]
	if room.can_preview():
		return [_say("看清了，是一把红伞。", "I can see a red umbrella."),
			_say("按 P 预览开伞。试试按 F 转身，看记忆如何淡去。", "Press P to preview. Turn with F to see the memory fade.")]
	if room.frame.get("reason") == "last_seen":
		var age: float = float(room.frame.age) / Room.TICKS
		return [_say("%.1f 秒前还看得见。现在看不见了。", "I last saw it %.1f seconds ago.") % age,
			_say("记忆不能代替目标。%s，或按 T 快进。", "Memory cannot authorize an action. %s or press T to skip.") %
				(_say("按 F 转回来", "Turn back with F") if room.facing < 0 else _say("按 W 升帘", "Raise with W"))]
	if room.facing < 0:
		return [_say("朝这边看，找不到目标。", "Nothing I can use this way."),
			_say("按 F 转身，朝向右边的架子。", "Turn with F to face the rack on the right.")]
	if not room.raised:
		var line := _say("竹帘挡住了视线。", "The screen is in the way.")
		if room.heard.get("direction") == "unknown":
			line = _say("一声轻响。听不清从哪儿传来。", "A soft chime. I can’t place it.")
		return [line,
			_say("按 W 升起竹帘，让小梅看清架子。按 L 再响铃。", "Raise the screen with W so Mei can see the rack. L rings the bell.")]
	if room.frame.get("reason") == "glimpse":
		return [_say("只看得见轮廓，还认不出来。", "I can just make out a shape."),
			_say("按 D 靠近。视觉强度达到 70 才能认出物品。", "Step closer with D. Clear sight starts at 70.")]
	return [_say("没看清，先等等。", "Nothing clear yet."),
		_say("按 D 靠近，或按 L 再响铃。", "Step closer with D or ring the bell with L.")]


func _receipt() -> void:
	var msg := _say("看清目标后才能预览", "Clear sight required for a preview")
	var color := QUIET
	if not room.ticket.is_empty():
		var remaining: int = room.ticket.expires - room.tick
		var due: int = room.ticket.get("due", room.tick + Room.DELAY)
		var seconds := float(remaining) / Room.TICKS
		color = HONEY
		if due >= room.ticket.expires:
			msg = _say("%.1f 秒后过期，来不及复核", "Expires in %.1f s, before the final check") % seconds
			color = Color("ffb18a")
		elif room.ticket.state == "preview":
			msg = _say("预览开伞  ·  证据有效期还剩 %.1f 秒", "Open umbrella   ·   Evidence valid for %.1f s") % seconds
		else:
			msg = _say("即将复核  ·  %.1f 秒", "Final check in %.1f s") % (float(due - room.tick) / Room.TICKS)
	elif room.opened:
		msg = _say("已核验  ·  开伞成功", "Verified   ·   Umbrella opened")
		color = MINT
	elif not room.notice.is_empty() and room.notice != "verified":
		var why := _say("证据已失效", "stale evidence")
		match room.notice:
			"permission": why = _say("许可变更", "permission changed")
			"replaced": why = _say("已换成另一把伞", "umbrella replaced")
			"lost": why = _say("视野已改变", "view changed")
			"expired": why = _say("预览已过期", "preview expired")
			"cancelled": why = _say("玩家取消", "cancelled by player")
		msg = _say("上次已中止  ·  %s", "Stopped   ·   %s") % why
		color = Color("ffb18a")
	elif room.can_preview():
		msg = _say("可预览  ·  撑开红伞", "Available   ·   Open red umbrella")
		color = MINT
	_label("receipt", msg, 15, color)


func _refresh() -> void:
	if not _ready_ui:
		return
	_label("title", _say("雨亭", "Rain Shelter"), 23, PAPER)
	_label("subtitle", _say("有限感知 · 离线演示", "Limited perception · Offline"), 16, QUIET)
	_instruments()
	var lines := _lines()
	_label("voice", lines[0], 22, PAPER)
	_label("guide", lines[1], 15, QUIET)
	_receipt()
	_label("play", _say("带小梅观察", "Move and observe"), 15, HONEY)
	_label("host", _say("场景干预", "Host controls"), 15, HONEY)
	_label("privacy", _say("你能看见亭内全景。蓝色提包是私人物品，始终不向小梅开放。",
		"You see the full cutaway. Mei can never target the private blue bag."), 14, QUIET)
	_label("permission", _say("红伞许可  ·  已开放", "Umbrella access   ·   Allowed") if room.permitted else
		_say("红伞许可  ·  已撤销", "Umbrella access   ·   Revoked"), 14, MINT if room.permitted else HONEY)
	_button("home", _say("返回小屋", "To cabin"))
	_button("reset", _say("重置", "Reset"))
	_button("language", _say("English", "中文"))
	_button("left", _say("左移", "Left"), room.stop == 0)
	_button("right", _say("右移", "Right"), room.stop == Room.STOPS.size()-1)
	_button("turn", _say("转身", "Turn"))
	_button("screen", _say("降帘", "Lower") if room.raised else _say("升帘", "Raise"),
		false, not room.raised and room.permitted and not room.opened)
	_button("listen", _say("响铃", "Chime"))
	_button("swap", _say("换伞", "Swap"))
	_button("permission", _say("撤销许可", "Revoke") if room.permitted else _say("恢复许可", "Allow"))
	_button("skip", _say("+10 秒", "+10 s"))
	var offer := room.can_preview()
	var pending: bool = room.ticket.get("state") == "preview"
	_button("preview", _say("预览", "Preview"), not offer, offer)
	_button("confirm", _say("确认", "Confirm"), not pending, pending)
	_button("cancel", _say("取消", "Cancel"), room.ticket.is_empty())
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("0f2227"))
	if not _ready_ui:
		return
	draw_set_transform(Vector2(_left,_top))
	draw_rect(Rect2(0,0,_width,54), Color("162a2e"))
	draw_rect(Rect2(0,_strip,_width,_speech-_strip), Color("14292c"))
	draw_rect(Rect2(0,_strip,_width,2), Color("b67844"))
	draw_rect(Rect2(0,_speech,_width,_controls-_speech), INK)
	draw_rect(Rect2(0,_controls,_width,_foot-_controls), Color("1b3638"))
	draw_rect(Rect2(0,_controls,_width,1), Color("43605a"))
	draw_rect(Rect2(0,_foot,_width,96), Color("102427"))
	var margin := 22 if _wide else 18
	var x := margin + 14
	# Small brass shelter mark, and a padlock matching the one on the satchel.
	draw_polyline(PackedVector2Array([Vector2(x-14,26),Vector2(x,15),Vector2(x+14,26)]), HONEY, 2.8, true)
	draw_line(Vector2(x-9,26),Vector2(x+9,26), HONEY, 2, true)
	for dx in [-7, 0, 7]:
		draw_line(Vector2(x+dx,30), Vector2(x+dx-2,36), MINT, 2, true)
	var y := _foot + (20 if _wide else 14)
	draw_arc(Vector2(x-4,y-2), 5, PI, TAU, 16, HONEY, 1.7, true)
	draw_rect(Rect2(x-11,y-2,14,10), HONEY, false, 1.6)
	draw_circle(Vector2(x-4,y+3), 1.4, HONEY)
	if _wide:
		var dx: float = labels.host.position.x - _left - 13
		draw_line(Vector2(dx,_controls+13),Vector2(dx,_foot-16),Color("42605b"),1)
	if not room.ticket.is_empty():
		var bar: Label = labels.receipt
		var a := bar.position - Vector2(_left,_top) + Vector2(0, bar.size.y)
		var r: float = float(room.ticket.expires - room.tick) / Room.LIFETIME
		if room.ticket.state == "running":
			r = 1.0 - float(room.ticket.due-room.tick)/Room.DELAY
		draw_rect(Rect2(a,Vector2(bar.size.x,2)),Color("325451"))
		draw_rect(Rect2(a,Vector2(bar.size.x * clampf(r,0,1),2)), HONEY)
