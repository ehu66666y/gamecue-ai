extends Control
## Open umbrella_counter.tscn and press F6. All changes stay in memory.

const World := preload("umbrella_world.gd")
const Layout := preload("umbrella_layout.gd")
const MODEL := "res://addons/gamecue_reader/speech.bin"
const ART := "res://samples/rain_lane.png"
const PAGE := Vector2(960, 620)
const PAPER := Color("f6eedc")
const INK := Color("142f39")
const TEAL := Color("17625b")
const RED := Color("a63432")
const GOLD := Color("ffce70")
const FADED := Color("dcd9cc")
const TOOLS := ["language", "reset", "stop", "a", "b", "swap", "tie", "replay", "ask", "first", "second"]

@export var chinese_ui := false

var world := World.new()
var sheet := Control.new()
var line := LineEdit.new()
var buttons := {}
var labels := {}
var captions := {}
var sprites := {}
var _ready_to_read := false
var _held := {}
var _stage := ""
var _pressed_key := ""
var _underline := ColorRect.new()
var _stamp := Sprite2D.new()


func _word(key: String, insert := "") -> String:
	var words: Array = Layout.WORDS.get(key, Layout.WORDS.clarify)
	return words[int(chinese_ui)].replace("@", insert)


func _ready() -> void:
	add_child(sheet)
	sheet.size = PAGE
	_patch(Rect2(Vector2.ZERO, PAGE), PAPER)
	_patch(Rect2(28, 435, 4, 57), TEAL)
	_patch(Rect2(28, 569, 904, 1), Color("c1b9a6"))
	var texture: Texture2D
	# Headless source projects may have no imported textures yet.
	if FileAccess.file_exists(ART) and not FileAccess.file_exists(ART + ".import"):
		var source := Image.new()
		if source.load_png_from_buffer(FileAccess.get_file_as_bytes(ART)) == OK:
			texture = ImageTexture.create_from_image(source)
	elif ResourceLoader.exists(ART):
		texture = load(ART)
	var model := World.Port.Reader.Head.new()
	_ready_to_read = texture != null and FileAccess.file_exists(MODEL) and \
			model.load_bytes(FileAccess.get_file_as_bytes(MODEL)) and world.configure(model)
	_scene_art(texture)
	for key: String in ["title", "request", "timer", "response", "detail", "footer"]:
		var label := _label({"title": 30, "response": 23, "footer": 15}.get(key, 16), INK)
		labels[key] = label
		_place(label, _box(key))
	labels.timer.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	for key: String in TOOLS:
		_make_button(key)
	line.text = World.CHINESE if chinese_ui else World.ENGLISH
	line.add_theme_font_size_override("font_size", 19)
	line.add_theme_color_override("font_color", INK)
	line.add_theme_color_override("caret_color", INK)
	line.add_theme_stylebox_override("normal", _paper(Color("fffcf4")))
	line.add_theme_stylebox_override("focus", _focus())
	line.text_submitted.connect(func(_value: String) -> void: _action("ask"))
	line.text_changed.connect(func(_value: String) -> void: _interrupt("edited"))
	_place(line, _box("input"))
	resized.connect(_fit)
	visibility_changed.connect(_interrupt)
	_fit()
	_refresh()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)


func _fit() -> void:
	var factor := minf(size.x / PAGE.x, size.y / PAGE.y)
	sheet.scale = Vector2.ONE * factor
	sheet.position = (size - PAGE * factor) * 0.5
	queue_redraw()


func _box(key: String) -> Rect2:
	var b: Array = Layout.BOXES[key]
	return Rect2(b[0], b[1], b[2], b[3])


func _place(node: Control, area: Rect2) -> void:
	node.position = area.position
	node.size = area.size
	sheet.add_child(node)


func _patch(area: Rect2, color: Color) -> void:
	var patch := ColorRect.new()
	patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	patch.color = color
	_place(patch, area)


func _label(font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", font_size)
	return label


func _paper(color: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.content_margin_left = 8
	style.content_margin_right = 8
	return style


func _focus() -> StyleBoxFlat:
	var style := _paper(Color.TRANSPARENT)
	style.set_border_width_all(2)
	style.border_color = Color("d8993e")
	return style


func _make_button(key: String) -> void:
	var button := Button.new()
	var color := TEAL if key in ["ask", "first", "second"] else (RED if key == "stop" else INK)
	button.add_theme_stylebox_override("normal", _paper(color))
	button.add_theme_stylebox_override("hover", _paper(color.lightened(0.12)))
	button.add_theme_stylebox_override("pressed", _paper(color.darkened(0.22)))
	button.add_theme_stylebox_override("disabled", _paper(FADED))
	button.add_theme_stylebox_override("focus", _focus())
	button.add_theme_font_size_override("font_size", 18 if key in ["first", "second", "ask"] else 16)
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		button.add_theme_color_override(state, PAPER)
	button.add_theme_color_override("font_disabled_color", Color("5c6665"))
	if key in ["first", "second"]:
		button.button_down.connect(_capture.bind(key))
	button.pressed.connect(_action.bind(key))
	buttons[key] = button
	_place(button, _box(key))


func _scene_art(texture: Texture2D) -> void:
	var backdrop := Sprite2D.new()
	backdrop.texture = texture
	backdrop.centered = false
	backdrop.region_enabled = true
	backdrop.region_rect = Rect2(0, 0, 904, 208)
	backdrop.region_filter_clip_enabled = true
	backdrop.position = _box("street").position
	sheet.add_child(backdrop)
	var offset := 0
	for id: String in ["red", "blue", "a", "b"]:
		var sprite := Sprite2D.new()
		var width := 192 if id in ["red", "blue"] else 136
		sprite.texture = texture
		sprite.region_enabled = true
		sprite.region_filter_clip_enabled = true
		sprite.region_rect = Rect2(offset, 210, width, 150)
		offset += width
		sheet.add_child(sprite)
		sprites[id] = sprite
		var label := _label(16, PAPER)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_place(label, Rect2(0, 243, 156, 30))
		captions[id] = label
	_underline.color = GOLD
	_place(_underline, Rect2(0, 276, 128, 3))
	_stamp.texture = texture
	_stamp.region_enabled = true
	_stamp.region_filter_clip_enabled = true
	_stamp.position = Vector2(872, 464)
	_stamp.scale = Vector2.ONE * 0.43
	sheet.add_child(_stamp)


func _arrange(selected: String) -> void:
	var x := {"a": world.ax(), "b": world.bx(), "red": World.RED_X, "blue": World.BLUE_X}
	for id: String in x:
		var showing: bool = (id != "a" or world.a) and (id != "b" or world.b)
		var sprite: Sprite2D = sprites[id]
		var caption: Label = captions[id]
		sprite.position = Vector2(x[id], 157)
		sprite.visible = showing and world.hand != id
		caption.visible = showing
		caption.text = _word("taken" if world.hand == id else id) if showing else ""
		caption.position.x = x[id] - 78
		caption.add_theme_color_override("font_color", GOLD if id == selected else PAPER)
	_underline.visible = not selected.is_empty()
	if _underline.visible:
		_underline.position.x = x[selected] - 64
	_stamp.visible = not world.hand.is_empty()
	if _stamp.visible:
		_stamp.region_rect = sprites[world.hand].region_rect


func _capture(key: String) -> void:
	_held = world.pending()
	_stage = world.state
	_pressed_key = key


func _action(key: String) -> void:
	if key != "language" and (not _ready_to_read or buttons[key].disabled):
		return
	var tick := Time.get_ticks_msec()
	match key:
		"language":
			chinese_ui = not chinese_ui
			if line.text in [World.ENGLISH, World.CHINESE]:
				line.text = World.CHINESE if chinese_ui else World.ENGLISH
			world.stop("ready")
		"stop": world.stop()
		"ask": world.ask(line.text, tick)
		"replay": world.replay(tick)
		"reset":
			world.change(key)
			line.text = World.CHINESE if chinese_ui else World.ENGLISH
		"first", "second":
			var view := _held
			_held = {}
			if view.is_empty() or not is_same(view, world.pending()) or _stage != world.state or _pressed_key != key:
				return
			if not view.options.is_empty():
				world.choose(view, world.choice_index(int(key == "second")), tick)
			elif key == "first":
				world.reserve(view, tick)
			else:
				world.hand_over(view, tick)
		_: world.change(key)
	_refresh()


func _refresh() -> void:
	_held = {}
	var state := world.state if _ready_to_read else "error"
	var pending := world.pending()
	var options: Array = pending.get("options", [])
	var target: String = pending.get("target", world.hand)
	var active := _ready_to_read and world.hand.is_empty()
	var hint := state + "_hint"
	if not Layout.WORDS.has(hint) or (state == "changed" and not world.can_replay()):
		hint = "retry"
	labels.title.text = _word("title")
	labels.request.text = _word("request")
	labels.footer.text = _word("footer")
	labels.response.text = _word(state, _word(target) if target != "" else "")
	labels.detail.text = _word(hint)
	labels.timer.text = ""
	for key: String in TOOLS:
		var button: Button = buttons[key]
		button.disabled = not active
		match key:
			"a", "b":
				var showing := world.a if key == "a" else world.b
				button.text = _word(("hide_" if showing else "show_") + key)
			"first", "second":
				var index := int(key == "second")
				if options.size() == 2:
					button.text = _word(options[world.choice_index(index)])
				else:
					button.text = _word("confirm" if index == 0 else "deliver")
					button.disabled = state != ("preview" if index == 0 else "reserved")
			_:
				button.text = _word(key)
	buttons.language.disabled = false
	buttons.reset.disabled = not _ready_to_read
	buttons.replay.disabled = not world.can_replay()
	buttons.swap.disabled = not active or (not world.a and not world.b)
	line.editable = active
	_arrange(target)


func _process(_delta: float) -> void:
	if world.pending().is_empty():
		return
	var tick := Time.get_ticks_msec()
	world.expire(tick)
	if world.pending().is_empty():
		_refresh()
	else:
		labels.timer.text = _word("timer", str(ceili((world.deadline() - tick) / 1000.0)))


func _interrupt(reason := "cancel") -> void:
	if is_node_ready() and (reason == "edited" or not world.pending().is_empty()):
		world.stop(reason)
		_refresh()


func _input(event: InputEvent) -> void:
	if is_visible_in_tree() and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		_action("stop")
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_PAUSED]:
		_interrupt()


func _exit_tree() -> void:
	world.stop()
