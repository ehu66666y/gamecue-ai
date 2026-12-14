extends "res://glasshouse/paint.gd"
## A fixed logical canvas. Stretch with canvas_items and keep the 16:10 aspect.

const Lesson := preload("res://glasshouse/lesson.gd")
const Art := preload("res://glasshouse/conservatory.gd")
const Steward := preload("res://glasshouse/steward.gd")
const Rig := preload("res://glasshouse/rig.gd")
const Words := preload("res://glasshouse/words.gd")
const KEYS := {
	KEY_H: "share", KEY_B: "blind", KEY_V: "preview", KEY_C: "confirm", KEY_ESCAPE: "stop",
	KEY_T: "switch", KEY_P: "permit", KEY_S: "save", KEY_L: "restore", KEY_R: "reset",
	KEY_Z: "language", KEY_M: "mute"
}
const HINTS := {"share":"H", "blind":"B", "preview":"V", "confirm":"C", "stop":"Esc",
	"switch":"T", "permit":"P", "save":"S", "restore":"L", "reset":"R", "language":"Z", "mute":"M"}
const BOX := {
	"share": Rect2(39,658,215,68), "blind": Rect2(268,658,222,68),
	"preview": Rect2(504,658,215,68), "confirm": Rect2(733,658,296,68), "stop": Rect2(1043,658,198,68),
	"switch": Rect2(460,463,360,74), "permit": Rect2(967,575,274,53),
	"mute": Rect2(735,12,44,45), "save": Rect2(791,12,101,45), "restore": Rect2(901,12,104,45),
	"reset": Rect2(1010,12,123,45), "language": Rect2(1143,12,106,45)
}
const PAPER := "fbf1d5"
const GOLD := "efc177"
const INK := "163f36"
const GREEN := "266457"

var game := Lesson.new()
var controls := {}
var stage_buttons := []
var _rig := Rig.new()
var _people := []
var _stamp := 0
var _last_reason := ""
var _last_epoch := 0
var _time := 0.0
var _muted := true
var _bell := AudioStreamPlayer.new()
var _regular: Font
var _bold: Font
var _book: Font


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	game.chinese = "--zh" in args or ("--en" not in args and OS.get_locale_language() == "zh")
	add_child(game)
	var art := Art.new()
	art.z_index = -5
	add_child(art)
	for actor in [1, 2]:
		var person := Steward.new()
		person.mei = actor == 1
		person.scale.x = 1 if person.mei else -1
		person.position = Lesson.EYES[actor] - Vector2(15*person.scale.x,0)
		person.z_index = -4
		_people.append(person)
		add_child(person)
	_rig.z_index = -3
	_rig.game = game
	add_child(_rig)
	_bell.volume_db = -18.0
	add_child(_bell)
	_regular = _face(["Segoe UI", "Noto Sans", "Arial"], 400)
	_bold = _face(["Trebuchet MS", "Segoe UI", "Noto Sans"], 700)
	_book = _face(["Georgia", "Noto Serif", "Times New Roman"], 700)
	_build_buttons()
	_refresh()


func _face(names: PackedStringArray, weight: int) -> Font:
	var face := SystemFont.new()
	face.font_names = names
	face.font_weight = weight
	var fallback: Array[Font] = []
	if ResourceLoader.exists("res://fonts/GameCueSC.otf"):
		var local := load("res://fonts/GameCueSC.otf") as Font
		if local:
			fallback.append(local)
	fallback.append(ThemeDB.fallback_font)
	face.fallbacks = fallback
	return face


func _build_buttons() -> void:
	# Native controls handle pointer capture, touch, focus and keyboard activation.
	# Their frames, key legends and icons are inked with the rest of the desk below.
	var blank := StyleBoxEmpty.new()
	for id in BOX:
		var button := _clear_button(blank)
		button.name = id.capitalize().replace(" ", "")
		button.position = BOX[id].position
		button.size = BOX[id].size
		button.button_down.connect(_arm.bind(id))
		button.pressed.connect(_activate.bind(id))
		button.mouse_entered.connect(queue_redraw)
		button.mouse_exited.connect(queue_redraw)
		button.focus_entered.connect(queue_redraw)
		button.focus_exited.connect(queue_redraw)
		controls[id] = button
	for i in 3:
		var object := _clear_button(blank)
		object.focus_mode = Control.FOCUS_NONE
		if i < 2:
			object.position = Lesson.FRUIT[i] - Vector2(40,44)
			object.size = Vector2(80,88)
			object.mouse_entered.connect(_hover_fruit.bind(i))
			object.mouse_exited.connect(_hover_fruit.bind(-1))
			object.pressed.connect(_activate.bind("switch"))
		else:
			object.position = Vector2(Lesson.BLIND_X-57,131)
			object.pressed.connect(_activate.bind("blind"))
		stage_buttons.append(object)


func _clear_button(blank: StyleBoxEmpty) -> Button:
	var button := Button.new()
	button.flat = true
	button.clip_text = true
	button.add_theme_font_override("font", _bold)
	for style in ["normal", "pressed", "hover", "hover_pressed", "disabled", "focus"]:
		button.add_theme_stylebox_override(style, blank)
	for ink in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color",
			"font_disabled_color", "font_focus_color", "font_outline_color"]:
		button.add_theme_color_override(ink, Color.TRANSPARENT)
	add_child(button)
	return button


func _hover_fruit(index: int) -> void:
	_rig.hovering = index


func _arm(action: String) -> void:
	if action == "confirm":
		_stamp = game.preview
	queue_redraw()


func _activate(action: String) -> void:
	if action == "language":
		game.chinese = not game.chinese
	elif action == "mute":
		_muted = not _muted
		if _muted:
			_bell.stop()
		else:
			_chime(659.25)
	elif game.submit(action, _stamp if action == "confirm" else 0):
		_chime(329.63 if action in ["stop", "permit", "reset"] else 493.88)
	_stamp = 0
	_refresh()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo \
			and not event.alt_pressed and not event.ctrl_pressed and not event.meta_pressed:
		var key: Key = event.keycode if KEYS.has(event.keycode) else event.physical_keycode
		if KEYS.has(key):
			var action: String = KEYS[key]
			if not controls[action].disabled:
				_arm(action)
				_activate(action)
			get_viewport().set_input_as_handled()


func _chime(hz: float) -> void:
	if _muted or DisplayServer.get_name() == "headless":
		return
	var sample := AudioStreamWAV.new()
	sample.format = AudioStreamWAV.FORMAT_16_BITS
	sample.mix_rate = 22050
	var bytes := PackedByteArray()
	bytes.resize(11024)
	for i in 5512:
		var t := i / 22050.0
		var tone := TAU * t * hz
		var level := minf(1.0, t*240.0) * exp(-23.0*t)
		bytes.encode_s16(i*2, int(level * (sin(tone) + 0.31*sin(tone*2.01))*18000))
	sample.data = bytes
	_bell.stream = sample
	_bell.play()


func _process(delta: float) -> void:
	_time += delta
	if _last_reason != game.reason or game.epoch != _last_epoch:
		if game.reason == "shared":
			_rig.signal_hint()
		elif game.reason == "picked":
			_chime(783.99)
		_last_reason = game.reason
		_last_epoch = game.epoch
		_refresh()
	elif _time >= (0.035 if game.winner else 0.1):
		_refresh()
	_people[0].turning = game.winner == 1
	_people[1].turning = game.winner == 2


func _label(action: String) -> String:
	var key := action
	match action:
		"blind": key = "lower" if game.raised else "blind"
		"permit": key = "permit" if game.permitted else "allow"
		"mute": key = "unmute" if _muted else "mute"
		"save":
			if game.saved_at >= 0 and game.tick - game.saved_at < 108:
				key = "saved"
		"switch":
			if game.picked:
				key = "complete" if game.picked == 3 else "target"
	return Words.text(key, game.chinese)


func _refresh() -> void:
	_time = 0.0
	for id in controls:
		var button: Button = controls[id]
		var active: bool = id in ["language", "mute"] or game.can(id)
		button.disabled = not active
		button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if active else Control.CURSOR_ARROW
		button.text = _label(id)
		button.tooltip_text = "%s    [%s]" % [button.text, HINTS[id]] if active else ""
	for i in 3:
		var button: Button = stage_buttons[i]
		var action := "blind" if i == 2 else "switch"
		button.disabled = not game.can(action) or i == game.selected
		if i == 2:
			button.size = Vector2(123,maxf(47,game.blind_edge-123))
		button.text = _label(action) if i == 2 else Words.fruit(i,game.chinese)
		button.mouse_default_cursor_shape = Control.CURSOR_ARROW if button.disabled else Control.CURSOR_POINTING_HAND
		button.tooltip_text = "" if button.disabled else button.text
	queue_redraw()


func _ink(font: Font, value: String, x: float, baseline: float, width: float,
		px: int, shade: String, centered := false) -> void:
	var span := font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	while span > width and px > 12:
		px -= 1
		span = font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var offset := (width-span)*0.5 if centered else 0.0
	draw_string(font, Vector2(roundf(x+offset),baseline), value, HORIZONTAL_ALIGNMENT_LEFT,-1,px,Color(shade))


func _draw() -> void:
	if controls.is_empty():
		return
	_header()
	_shelf()
	_paper()


func _hover(id: String) -> bool:
	var b: Button = controls[id]
	return not b.disabled and (b.is_hovered() or b.has_focus())


func _header() -> void:
	block(0,0,1280,70,INK)
	block(0,66,1280,2,"a68b50")
	block(0,68,1280,2,"294c3d")
	draw_arc(Vector2(51,34),21,0,TAU,36,Color(GOLD),1.8,true)
	leaf(Vector2(50,48),Vector2(58,18),6,"ffe3a8","ce9156")
	leaf(Vector2(50,45),Vector2(38,29),5,"ffe3a8","db9a51")
	_ink(_book,Words.text("title",game.chinese),87,45,202,33,PAPER)
	line(301,21,301,48,1.2,"6a9174")
	_ink(_regular,Words.text("subtitle",game.chinese),320,41,241,19,"c8d9ba")
	_ink(_bold,Words.text("picked",game.chinese),590,41,73,18,GOLD)
	_ink(_bold,"%d / 2" % game.writes,660,42,66,22,PAPER)
	for id in ["mute","save","restore","reset","language"]:
		var r: Rect2 = BOX[id]
		var tone := GOLD if _hover(id) or (game.picked == 3 and id == "reset") else PAPER
		if controls[id].disabled:
			tone = "a4b9a7"
		if _hover(id):
			block(r.position.x, r.end.y-2, r.size.x, 2, GOLD)
		var x := r.position.x
		if id == "mute":
			_icon(id,x+22,34,tone)
		elif id == "language":
			draw_rect(r.grow(-3), Color("779980"), false, 1.5, true)
			_ink(_bold, controls[id].text,x,41,r.size.x,18,tone,true)
		else:
			_icon(id,x+17,34,tone)
			_ink(_bold,controls[id].text,x+36,41,r.size.x-39,18,tone)


func _shelf() -> void:
	block(0,450,1280,99,"153d36")
	block(0,450,1280,5,"835436")
	block(0,450,1280,2,GOLD)
	block(0,545,1280,3,"42614a")
	for actor in [1,2]:
		var x := 42.0 if actor == 1 else 858.0
		var data := Words.badge(game, actor)
		var tone := "a9dfb5" if data[0] == "sight" else GOLD
		draw_arc(Vector2(x+24,500),24,0,TAU,36,Color(tone),1.5,true)
		_icon(data[0],x+24,500,tone)
		_ink(_book,Words.person(actor,game.chinese),x+64,493,89,27,PAPER)
		_ink(_bold,data[1],x+152,492,222,16,tone)
		_ink(_regular,data[2],x+65,523,313,18,"e7ecce")
	var tint := "e3bd76" if _hover("switch") else "99b296"
	for x in [442, 838]:
		line(x,468,x,531,1.2,"6b9171")
	if game.picked == 3:
		_ink(_book,_label("switch"),461,510,358,26,PAPER,true)
	else:
		fruit(game.selected,Vector2(504,503),0.7)
		_ink(_bold,_label("switch"),548,490,188,15,tint)
		_ink(_book,Words.fruit(game.selected,game.chinese),547,521,190,26,PAPER)
		if game.can("switch"):
			_icon("switch",753,501,GOLD)
			_key("T",794,501,GOLD)
			if _hover("switch"):
				line(485,534,807,534,2,GOLD)


func _next() -> String:
	if game.picked == 3:
		return "reset"
	if not game.permitted:
		return "permit"
	if game.winner or game.moving_blind:
		return ""
	if game.preview:
		return "confirm"
	if game.raised:
		return "preview"
	return "share" if game.can("share") else "blind"


func _paper() -> void:
	block(0,548,1280,252,PAPER)
	block(0,548,1280,5,"d7c799")
	var text := Words.guide(game)
	_ink(_book,text[0],39,593,897,30,INK)
	_ink(_regular,text[1],40,627,902,20,"435644")
	var highlight := _next()
	for id in ["permit","share","blind","preview","confirm","stop"]:
		_action(id,id == highlight)
	line(40,749,1240,749,1.2,"c7b991")
	if game.winner:
		block(40,747,1200*game.progress,5,"bc6b31")
	var counts := [game.tick,game.room.held]
	var meter := ("模拟步 %d     ·     占用 %d / 1" if game.chinese else "Tick %d     ·     Claims %d / 1") % counts
	_ink(_bold,meter,40,780,318,16,"54705b")
	var note := "存档只在本次运行中保留" if game.chinese else "Checkpoint lasts until you leave"
	if game.saved_at >= 0 and game.tick-game.saved_at < 144:
		note = "温室和线索已保存，确认不会保留" if game.chinese else "World and clues saved. Approvals stay out."
	elif game.winner:
		var seconds := (1.0-game.progress)*Lesson.TRAVEL/Engine.physics_ticks_per_second
		note = ("吊篮还有 %.1f 秒抵达" if game.chinese else "Basket arrives in %.1f s") % seconds
	_ink(_regular,note,375,780,530,17,GREEN,true)
	var label := ("视野更新 %d 次" if game.chinese else "View refreshes    %d") % game.budget.dispatched_count
	_ink(_bold,label,975,780,266,16,"54705b",true)


func _action(id: String, hot: bool) -> void:
	var r: Rect2 = BOX[id]
	var b: Button = controls[id]
	var x := r.position.x
	var y := r.position.y + (2.0 if b.button_pressed else 0.0)
	var w := r.size.x
	var h := r.size.y
	var fg := INK
	var bg := "f5e4b8"
	var border := "987a45"
	if b.disabled:
		bg = "e8e1c9"
		fg = "777961"
		border = "c6b999"
	elif id == "stop":
		bg = "943d2c"
		fg = PAPER
		border = "6b3224"
	elif hot:
		bg = "226350"
		fg = PAPER
		border = "174036"
	elif id == "permit":
		bg = PAPER
		border = "96a483"
	if _hover(id):
		bg = "317863" if hot else ("ac5033" if id == "stop" else "f7d280")
		border = INK
	var path := [x+6,y, x+w-6,y, x+w,y+6, x+w,y+h-6, x+w-6,y+h, x+6,y+h, x,y+h-6, x,y+6]
	if not b.disabled and not b.button_pressed:
		block(x+4,y+h-3,w-8,7,"b29c6f")
	shape(path,bg,border,1.7)
	line(x+7,y+2,x+w-7,y+2,1.3,"fff5d269")
	if b.has_focus() and not b.disabled:
		line(x+8,y+h-5,x+w-8,y+h-5,2,fg)
	var mid := y+h*0.5
	_icon(id,x+31,mid,fg)
	_ink(_bold,b.text,x+50,mid+7,w-109,20 if id != "permit" else 18,fg,true)
	_key(HINTS[id],x+w-30,mid,fg)


func _key(value: String, x: float, y: float, color: String) -> void:
	var span := 18.0 if value == "Esc" else 12.0
	draw_rect(Rect2(x-span,y-12,span*2,24),Color(color+"99"),false,1.2,true)
	_ink(_bold,value,x-span,y+5,span*2,14,color,true)


func _icon(id: String, x: float, y: float, ink: String) -> void:
	match id:
		"preview", "sight", "blocked", "empty":
			curve([x-14,y,x-7,y-12,x+7,y-12,x+14,y],ink,2.2)
			curve([x-14,y,x-7,y+12,x+7,y+12,x+14,y],ink,2.2)
			oval(x,y,4,4,ink)
			if id == "blocked":
				line(x-10,y-12,x+10,y+12,2.6,ink)
		"sound","mute":
			stroke([x-10,y-4,x-5,y-4,x+1,y-10,x+1,y+10,x-5,y+4,x-10,y+4,x-10,y-4],ink,2.0)
			if id == "mute" and _muted:
				line(x+5,y-5,x+13,y+5,2,ink)
				line(x+5,y+5,x+13,y-5,2,ink)
			else:
				for r in [7,12]:
					draw_arc(Vector2(x,y),r,-0.76,0.76,12,Color(ink),2.1,true)
		"share","hint":
			stroke([x-12,y-10,x+12,y-10,x+12,y+5,x,y+5,x-8,y+12,x-7,y+5,x-12,y+5,x-12,y-10],ink,2.0)
			for i in [-6,0,6]:
				oval(x+i,y-2,1.6,1.6,ink)
		"blind":
			for j in [-10,-4,2,8]:
				line(x-13,y+j,x+6,y+j,3,ink)
			line(x+10,y-11,x+10,y+10,1.7,ink)
			oval(x+10,y+10,2.8,2.8,ink)
		"confirm":
			stroke([x-15,y,x-8,y+7,x+4,y-8],ink,3.3)
			stroke([x-4,y+2,x+1,y+7,x+14,y-8],ink,3.3)
		"stop":
			block(x-9,y-9,18,18,ink)
		"switch":
			for i in [-1,1]:
				stroke([x-12*i,y-6*i,x+12*i,y-6*i,x+7*i,y-11*i],ink,2.6)
		"permit","revoked":
			draw_rect(Rect2(x-10,y-1,20,14),Color(ink),false,2.2,true)
			var dx := -14 if game.permitted else 0
			draw_arc(Vector2(x+dx,y-4),7,PI,TAU,16,Color(ink),2.2,true)
			line(x+dx+7,y-5,x+dx+7,y,2.1,ink)
			line(x+dx-7,y-5,x+dx-7,y,2.1,ink)
			oval(x,y+5,2,2,ink)
		"save","restore":
			stroke([x-10,y+3,x-10,y+10,x+10,y+10,x+10,y+3],ink,2.1)
			var d := 1 if id == "save" else -1
			line(x,y-2-8*d,x,y-2+6*d,2.2,ink)
			stroke([x-6,y-2,x,y-2+6*d,x+6,y-2],ink,2.2)
		"reset":
			draw_arc(Vector2(x,y),10,-PI*0.73,PI*0.91,22,Color(ink),2.2,true)
			stroke([x-6,y-13,x-8,y-6,x,y-5],ink,2.2)
