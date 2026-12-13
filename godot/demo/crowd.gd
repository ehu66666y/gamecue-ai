extends Control
## Playable rain-market demonstration. Run the simulation at 60 fixed ticks per second.
const Crowd := preload("res://addons/gamecue_ai/crowd.gd")
const Scenario := preload("res://demo/crowd_scenario.gd")
const COATS := ["c8965f", "6c8f86", "9b4f43", "314966", "bba580", "b2755a", "475e5b"]
const TILES := ["294c51", "365b5d", "396466", "324f56"]
const INK := Color("102d32")
const PAPER := Color("ffedc9")
const GOLD := Color("ffcb79")
var sim: Crowd
var font := SystemFont.new()
var en := false
var mode := 0
var sequence := 0
var rain_at := 55
var pending_bells := PackedVector2Array()
var pulse := Vector2.ZERO
var last_bell := -100
var recording := false
var preview := false
var previous_us := 0
var frame_start := 0
var step_us := 0
var draw_us := 0
var frames := []
var warm := 15
var done := false


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	en = "--en" in args or (not "--zh" in args and OS.get_locale_language() != "zh")
	font.font_names = PackedStringArray(["Microsoft YaHei UI", "Noto Sans CJK SC", "PingFang SC", "Segoe UI"])
	if OS.has_feature("editor") and ProjectSettings.get_setting("application/config/name") == "Crowd06":
		recording = "--crowd-frames" in args
		preview = "--crowd-preview" in args
	if recording or preview:
		set_physics_process(false)
		RenderingServer.frame_post_draw.connect(_after_draw)
	_reset()


func _reset() -> void:
	sim = Scenario.spawn(100)
	sequence = 0
	rain_at = 55
	last_bell = -100
	pending_bells.clear()


func _input(event: InputEvent) -> void:
	if recording or preview:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_R: _reset()
			KEY_L: en = not en
			KEY_SPACE: rain_at = mini(rain_at, sim.tick + 1)
			KEY_TAB:
				mode = (mode + 1) % Scenario.MODES.size()
				_reset()
			KEY_ESCAPE:
				for i in sim.actors.size():
					sim.stop(i)
			KEY_HOME:
				if ResourceLoader.exists("res://demo/cabin.tscn"):
					get_tree().change_scene_to_file("res://demo/cabin.tscn")
	if event is InputEventMouseButton and event.pressed and event.position.y < 514:
		if event.button_index == MOUSE_BUTTON_LEFT and pending_bells.size() < 8:
			pending_bells.append(event.position)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			var best := 28.0
			var id := -1
			for a in sim.actors:
				var d: float = a.pos.distance_to(event.position)
				if d < best:
					id = a.id
					best = d
			sim.stop(id)


func _advance() -> void:
	var batch := []
	if sim.tick in [10, 17]:
		pending_bells.append(Vector2(292, 347))
	for point in pending_bells:
		sequence += 1
		batch.append(Scenario.bell(sim, sequence, point))
		pulse = point
		last_bell = sim.tick
	pending_bells.clear()
	var phase := sim.tick + 1 - rain_at
	if phase >= 0 and phase < Scenario.phases(Scenario.MODES[mode], 100):
		batch.append_array(Scenario.rain(sim, Scenario.MODES[mode], phase, sequence + 1))
		sequence += 100
	sim.step(batch)


func _physics_process(_delta: float) -> void:
	_advance()


func _process(_delta: float) -> void:
	if (recording or preview) and not done:
		frame_start = Time.get_ticks_usec()
		_advance()
		step_us = Time.get_ticks_usec() - frame_start
	queue_redraw()


func _after_draw() -> void:
	if done or frame_start == 0:
		return
	if warm > 0:
		warm -= 1
	elif preview and sim.tick == 84:
		done = true
		get_tree().quit(get_viewport().get_texture().get_image().save_png("res://crowd.png"))
	elif recording:
		frames.append([frame_start - previous_us, step_us, draw_us, Time.get_ticks_usec() - frame_start])
		if frames.size() == 240:
			done = true
			var file := FileAccess.open("res://frames.json", FileAccess.WRITE)
			file.store_line(JSON.stringify({"engine":Engine.get_version_info().string,
				"driver":RenderingServer.get_current_rendering_driver_name(),
				"fpsCap":Engine.max_fps, "actors":sim.actors.size(), "rainTick":rain_at,
				"columns":["intervalUs", "updateUs", "drawUs", "throughPostDrawUs"],
				"frames":frames, "outcome":sim.outcome()}))
			file.close()
			get_tree().quit()
	if warm == 0:
		# Enter the first timed frame with a fresh crowd.
		warm = -1
		_reset()
	previous_us = frame_start


func _say(zh: String, english: String) -> String:
	return english if en else zh


func _text(x: int, y: int, value: String, px: int, color: Color) -> void:
	draw_string(font, Vector2(x, y), value, HORIZONTAL_ALIGNMENT_LEFT, -1, px, color)


func _line(x, y, u, v, color, width := 1.0) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), Color(color), width, true)


func _polygon(points: Array, color) -> void:
	draw_colored_polygon(PackedVector2Array(points), Color(color))


func _background() -> void:
	draw_rect(Rect2(0, 0, 1000, 600), INK)
	draw_rect(Rect2(0, 58, 1000, 190), Color("8da9a1"))
	for layer in 2:
		var ridge := PackedVector2Array([Vector2(0, 196)])
		for x in range(0, 1010, 10):
			ridge.append(Vector2(x, 85 + layer * 18 + 12 * sin(x * 0.031 + layer) + 6 * cos(x * 0.094)))
		ridge.append(Vector2(1000, 196))
		draw_colored_polygon(ridge, Color("648783") if layer == 0 else Color("466d6e"))
	for i in 35:
		var trunk := (i * 83 + 17) % 1000
		var height := 18 + (i * 17) % 28
		for j in 3:
			var crown := 114 - height + j * 8
			_polygon([Vector2(trunk - 8 - j, crown + 16), Vector2(trunk, crown),
				Vector2(trunk + 7 + j, crown + 17)], "315960")
	for row in 16:
		var y := 196 + row * 20
		for column in range(-1, 13):
			var x := column * 86 + (row % 2) * 43
			var shade := Color(TILES[posmod(column * 5 + row * 3 + row * column, 4)]).darkened(row * 0.009)
			draw_rect(Rect2(x, y, 85, 19), shade)
			_line(x + 1, y, x + 84, y, "92b8ab55")
	for i in 240:
		var x := (i * 163 + 7) % 1000
		var y := 208 + (i * 191 + i * i) % 300
		_line(x, y, x + 5 + i % 18, y, "b5ddcc55")
	for i in 4:
		var x: float = Crowd.CANOPIES[i].x
		draw_rect(Rect2(x - 110, 114, 220, 111), Color("193438"))
		for j in 12:
			var plank := x - 103 + j * 17.4
			draw_rect(Rect2(plank, 129, 15, 58), Color("3c5149" if j % 3 else "554c3b"))
			if j >= 2 and j <= 9 and (j + i * 2) % 7 >= 2:
				draw_rect(Rect2(plank, 132, 15, 38), Color("d9a967" if i % 2 == 0 else "9f8561"))
				_line(plank + 7, 132, plank + 7, 170, "67543e")
				_line(plank, 150, plank + 15, 150, "67543e", 2.0)
		for j in range(0, 18, 2):
			var left := x - 88 + j * 10
			if j == 2 + i * 4 or j == 4 + i * 4:
				continue
			var drape := Color(["813e31", "345451", "8a582e", "3e4458"][i])
			draw_rect(Rect2(left, 126, 19, 17 + (j % 3)), drape)
			_line(left + 5, 138, left + 13, 138, "edc88e")
		for side in [-1, 1]:
			var post: float = x + side * 102
			draw_rect(Rect2(post - 4, 117, 8, 113), Color("754839"))
			_line(post - 2, 125, post - 2, 225, "c79a64")
			_line(post, 126, post, 138, "ecc389")
			for radius in [27, 20, 14]:
				draw_circle(Vector2(post, 147), radius, Color("ffbb5122"))
			draw_circle(Vector2(post, 147), 8, Color("d87839"))
			draw_circle(Vector2(post - 1, 146), 5, GOLD)
			_line(post, 154, post, 161, "dfae5b", 2.0)
			_line(post - 5, 141, post + 5, 141, "9b4d2c", 2.0)
			_line(post - 5, 153, post + 5, 153, "9b4d2c", 2.0)
			for k in 12:
				var offset := sin(k * 8.4 + sim.tick * 0.07 + side) * 9
				_line(post + offset - 9, 232 + k * 9, post + offset + 9, 232 + k * 9, "e3ad6580", 2.0)
		_polygon([Vector2(x - 120, 106), Vector2(x - 83, 109), Vector2(x, 82),
			Vector2(x + 84, 109), Vector2(x + 120, 106), Vector2(x + 108, 124), Vector2(x - 108, 124)], "183f44")
		for j in range(-10, 11):
			_line(x + j * 7.8, 86 + abs(j) * 2.7, x + j * 10.5, 122, "497070", 2.0)
		_line(x - 113, 123, x + 113, 123, "ccae74", 3.0)
		draw_rect(Rect2(x - 46, 97, 92, 25), Color("783f33"))
		var names := ["茶铺", "纸坊", "米行", "客栈"]
		var shops := ["Tea", "Paper", "Rice", "Inn"]
		draw_string(font, Vector2(x - 44, 115), shops[i] if en else names[i], HORIZONTAL_ALIGNMENT_CENTER, 88, 14, PAPER)
	_line(500, 152, 500, 501, "b2d9bd45", 2.0)
	if sim.available:
		var p := sim.spare
		draw_arc(p, 15, 0, TAU, 24, GOLD, 1.5, true)
		_line(p.x - 2, p.y + 9, p.x + 2, p.y - 9, "ffde9a", 3.0)
		_line(p.x + 2, p.y - 9, p.x + 6, p.y - 5, "d75e39", 4.0)


func _person(a: Crowd.Walker) -> void:
	var p := a.pos
	var moving := a.mode == Crowd.Mode.WALK or a.mode == Crowd.Mode.FETCH
	var foot := sin(a.stride) * 2.7 if moving else 0.0
	var glance := a.direction * 2.0 if a.mode == Crowd.Mode.LOOK else 0.0
	var color := Color(COATS[a.id % COATS.size()])
	draw_set_transform(p, 0, Vector2(1, 0.36))
	draw_circle(Vector2.ZERO, 8, Color("1025299c"))
	draw_set_transform(p, 0)
	for side in [-1, 1]:
		_line(side * 2, -6, side * 2 + foot * side, 0, "172e32", 2.4)
	_polygon([Vector2(-3, -15), Vector2(3, -15), Vector2(6, -5), Vector2(-6, -5)], color)
	_line(-4, -9, 4, -9, "efd494", 1.4)
	draw_circle(Vector2(glance, -17), 4.1, Color("d99662"))
	draw_circle(Vector2(glance - 0.7, -19.3), 4.1, Color("142c2c"))
	if a.id % 4 == 0:
		_polygon([Vector2(-7, -19), Vector2(0, -24), Vector2(7, -19)], "eac680")
	if a.mode == Crowd.Mode.OPEN:
		var cloth := Color("ce4932") if sim.owner == a.id else Color("d99b48")
		_line(4, -10, 0, -25, "dfbb78", 1.5)
		draw_circle(Vector2(0, -18), 13, Color("182d3288"))
		for i in 10:
			var edge := Vector2.from_angle(i * TAU / 10) * 14 + Vector2(0, -20)
			var next := Vector2.from_angle((i + 1) * TAU / 10) * 14 + Vector2(0, -20)
			var tone := cloth.lightened(0.18) if i >= 4 and i < 8 else cloth.darkened(0.09 * (i % 3))
			_polygon([Vector2(-1, -23), edge, next], tone)
			draw_line(Vector2(-1, -23), edge, Color("ffe7a271"))
			draw_line(edge, next, Color("f1c97d"))
		draw_circle(Vector2(-1, -23), 2, INK)
	elif a.mode == Crowd.Mode.STOP:
		_line(-4, -27, 4, -27, "ffd996", 3.0)
	elif a.mode == Crowd.Mode.LOOK:
		draw_circle(Vector2(glance * 2, -28), 2.2, GOLD)
	draw_set_transform(Vector2.ZERO, 0)


func _draw() -> void:
	var start := Time.get_ticks_usec()
	_background()
	if sim.tick - last_bell < 32:
		draw_arc(pulse, (sim.tick - last_bell) * 5, 0, TAU, 64, Color("ffda8e99"), 2.0, true)
	var order := sim.actors.duplicate()
	order.sort_custom(func(a, b): return a.pos.y < b.pos.y)
	for a in order:
		_person(a)
	if sim.tick >= rain_at:
		for i in 207:
			var x := posmod(i * 107 - sim.tick * 2, 1000)
			var y := 64 + posmod(i * 251 + sim.tick * 8, 435)
			_line(x, y, x - 3, y + 11, "cce9e379")
		for i in 36:
			var pos := Vector2((i * 193) % 1000, 253 + (i * 107) % 242)
			draw_set_transform(pos, 0, Vector2(1, 0.35))
			draw_arc(Vector2.ZERO, 2 + (i * 13 + sim.tick) % 11, 0, TAU, 14, Color("cee4d790"))
		draw_set_transform(Vector2.ZERO, 0)
	draw_rect(Rect2(0, 515, 1000, 85), INK)
	var result := sim.outcome()
	var label: String = ["一次广播", "独立事件", "分四帧"][mode] if not en else ["Broadcast", "Individual", "Four ticks"][mode]
	_text(24, 39, _say("北湾雨市", "Rain Market"), 25, PAPER)
	_text(221, 37, "100   /   " + label, 17, GOLD)
	_text(439, 37, _say("檐下 %d    撑伞 %d    途中 %d    停步 %d", "Dry %d     Open %d     Walking %d     Held %d")
		% [result.sheltered, result.open, result.moving, result.stopped], 17, PAPER)
	_text(24, 545, _say("备用伞领取  %d / 1       让位  %d       听见  %d 次       掩蔽  %d 次", "Spare  %d / 1       Yielded  %d       Heard  %d       Masked  %d")
		% [result.receipts, result.lostBids, result.heard, result.masked], 16, GOLD)
	_text(754, 545, _say("L   English    Home   回屋", "L   中文    Home   Cabin"), 15, PAPER)
	_text(24, 579, _say("左键 敲铃     右键 停一人     空格 落雨     Tab 切换     R 重演     Esc 全停",
		"Click   Ring bell     Right click   Hold one     Space   Rain     Tab   Switch     R   Replay     Esc   Stop all"), 15, PAPER)
	draw_us = Time.get_ticks_usec() - start
