extends Control
## Vector artwork for a five-strip console. The skyline, instrument symbols,
## meter segments and control caps are drawn locally with no imported assets.

const Board := preload("night_mix_board.gd")
const PAGE := Vector2(1440, 810)
const INK := Color("172b30")
const PAPER := Color("f4ebd2")
const SEA := Color("8adebc")
const GOLD := Color("ffc16c")
const SALMON := Color("f08c63")
const COLORS := [Color("df6945"), Color("328876"), Color("d19835"), Color("4f8ca1"), Color("aa5c5c")]
const RAIL_X := 58
const WIDTH := 166
const TOP := 365.0
const BOTTOM := 611.0

var board: Board
var cn := true
var hosted := false
var hover := -1
var pushed := -1
var seconds := 0.0
var remaining := 0
var levels := {}
var face := SystemFont.new()
var bold := SystemFont.new()
var mono := SystemFont.new()
var title := SystemFont.new()


func _init() -> void:
	size = PAGE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.font_names = ["Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans"]
	bold.font_names = face.font_names
	bold.font_weight = 700
	mono.font_names = ["Consolas", "Cascadia Mono", "DejaVu Sans Mono", "Liberation Mono"]
	mono.font_weight = 600
	title.font_names = ["Bahnschrift", "Arial", "DejaVu Sans"]
	title.font_weight = 800


func t(en: String, zh: String) -> String:
	return zh if cn else en


func channel(id: String) -> String:
	return Board.NAMES[id] if cn else id.capitalize()


func _rect(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(x, y, w, h), c)


func _line(x: float, y: float, a: float, b: float, c: Color, weight := 1.0) -> void:
	draw_line(Vector2(x, y), Vector2(a, b), c, weight, true)


func _dot(x: float, y: float, radius: float, c: Color) -> void:
	draw_circle(Vector2(x,y), radius, c, true, -1, true)


func _label(x: float, y: float, w: float, words: String, px: int, color: Color, font: Font = null,
		align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	if font == null:
		font = face
	while px > 11 and font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > w:
		px -= 1
	var baseline := y + (font.get_ascent(px) - font.get_descent(px)) * 0.5
	draw_string(font, Vector2(x, roundf(baseline)), words, align, w, px, color)


func _screw(x: float, y: float) -> void:
	_dot(x, y + 1, 6, Color("ffffff47"))
	_dot(x, y, 6, Color("161d1e"))
	_dot(x, y, 4.8, Color("77807b"))
	_line(x - 2.8, y + 2.8, x + 2.8, y - 2.8, Color("17272a"), 2)


func _logo() -> void:
	for i in 10:
		var y := (i - 4.5) * 6.6
		var d := sqrt(35.0 * 35.0 - y * y)
		_rect(107-d, 82+y, d*2, 4.6, GOLD.lerp(SALMON, i/9.0))
	for i in 5:
		var h: int = [11, 18, 31, 20, 12][i]
		_rect(90+i*7, 86-h/2.0, 5, h, INK)
	_label(162, 71, 258, t("NIGHT MIX","深夜调音台"), 38, PAPER, bold if cn else title)
	_label(164, 109, 257, t("STUDIO  05   /   SOUNDCHECK","NIGHT MIX  /  STUDIO 05"), 16, GOLD, mono)


func _skyline() -> void:
	# Printed panorama, a three-layer harbour and a radio tower.
	for i in 65:
		var c := Color("193a44").lerp(Color("a76049"), pow(i / 65.0, 2.8))
		_rect(410, 31 + i * 1.5, 517, 1.6, c)
	_dot(741, 80, 43, Color("ffcb7a14"))
	_dot(741, 80, 35, Color("ffcb7a1f"))
	_dot(741, 80, 28, Color("ffda96"))
	for i in 46:
		var x := 414 + (i * 167) % 506
		var y := 38 + (i * 83) % 58
		_rect(x, y, 1.7, 1.7, Color("fae4beaa"))
	for i in 8:
		_rect(555 + ((i * 173) % 284), 60 + i * 6, 20 + (i * 7) % 57, 1.2, Color("ffce8f58"))
	for layer in 3:
		var color: Color = [Color("84594b"), Color("433e3b"), Color("182c32")][layer]
		var x := 413
		var i := 0
		while x < 918:
			var w := 7 + (i * 67 + layer * 13) % 17
			var h := 8 + (i * 23 + layer * 5) % (36 - layer * 7) + (2-layer)*5
			_rect(x, 124-h, w, h, color)
			for j in range(3, h-2, 5):
				if (x+j) % 7 < 3:
					_rect(x + 3, 124 - j, 3, 2, Color("fbd183bd"))
			x += w + 1
			i += 1
	for p: int in [545, 823]:
		var y := 43 if p == 545 else 60
		_line(p, y, p-10, 122, INK, 3)
		_line(p, y, p+10, 122, INK, 3)
		_rect(p-7, y+29, 14, 3, INK)
		_rect(p-4, y+18, 8, 3, INK)
		_dot(p, y, 3, SALMON)
		_dot(p, y, 1.4, PAPER)
		if board.matches() == 5:
			for side: int in [-1, 1]:
				var angle := PI if side == -1 else 0.0
				for k in 3:
					var amplitude := fmod(seconds * 0.8 + k / 3.0, 1.0)
					draw_arc(Vector2(p,y), 6 + 20*amplitude, angle-.42, angle+.42, 16,
							Color(GOLD,1-amplitude), 2, true)
	_rect(410, 124, 517, 8, Color("213e43"))
	for i in 27:
		_rect(413 + (i*197)%490, 125+(i*13)%7, 12, 1, Color("91d6ba9c"))
	for i in 64:
		var fade := Color(INK, 1.0-i/64.0)
		_rect(410+i, 29, 1, 106, fade)
		_rect(927-i, 29, 1, 106, fade)
	_rect(928, 29, 17, 106, INK)


func _frame() -> void:
	_rect(0, 0, 1440, 810, Color("101919"))
	_rect(13, 17, 1414, 780, Color("080f10"))
	_rect(16, 14, 1408, 778, Color("67706b"))
	_rect(18, 16, 1404, 774, Color("27353a"))
	for x: int in [20, 1394]:
		for i in 26:
			var tint := 0.16 * sin(i*1.7) + 0.28 * sin(i*.24) + .48
			_rect(x+i, 18, 1, 768, Color("553328").lerp(Color("a2653e"), tint))
		_rect(x, 19, 2, 765, Color("efb27780"))
		_rect(x+23, 19, 3, 765, Color("2f211c"))
		for y: int in [38, 766]:
			_screw(x+13, y)
	_rect(50, 23, 1340, 120, INK)
	_rect(50, 24, 1340, 1, Color("60716a"))
	_rect(50, 143, 1340, 4, Color("101818"))
	_logo()
	_skyline()
	# A silent exercise, independent of system or game audio.
	_rect(962, 47, 5, 7, PAPER)
	draw_colored_polygon(PackedVector2Array([Vector2(966,47),Vector2(973,42),Vector2(973,59),Vector2(966,54)]), PAPER)
	_line(977, 46, 985, 55, SALMON, 2)
	_line(977, 55, 985, 46, SALMON, 2)
	_label(998, 50, 344, t("Silent rehearsal   /   No speaker changes", "无声排练     /     不改变设备音量"), 16, Color("d2d5bf"), face)
	_rect(50, 150, 846, 592, Color("c9c4af"))
	_rect(52, 151, 842, 588, Color("e5dfcc"))
	_rect(52, 151, 842, 2, Color("fff6d8"))
	_rect(54, 202, 838, 1, Color("8e9286"))
	_label(75, 177, 415, t("Match the five gold marks", "让五个推子对准金色刻线"), 23, INK, bold)
	var done := board.matches()
	_label(530, 177, 240, t("%d of 5 in place","已对准  %d / 5  路") % done, 17, Color("205b50"), bold,
			HORIZONTAL_ALIGNMENT_RIGHT)
	for i in 5:
		_rect(783+18*i, 172, 13, 10, Color("b5b5a3"))
		if board.levels.values()[i] == Board.GOAL.values()[i]:
			_rect(783+18*i, 172, 13, 10, Color("267a61"))
	_rect(902, 150, 488, 592, Color("475359"))
	_rect(904, 153, 484, 587, Color("2d3d40"))
	_rect(904, 153, 484, 1, Color("72807a"))
	_rect(50, 748, 1340, 37, Color("19292d"))
	_screw(67, 766)
	_screw(1373, 766)
	_label(91, 766, 930, t("Tap a channel to preview   •   Raise / lower by 20   •   Mute sets 0   •   Esc cancels",
			"点击通道即可预览     /     每次调高或调低 20     /     静音归零     /     Esc 取消"), 16, Color("cccfba"))
	if not hosted:
		_label(1090, 766, 255, "GAMECUE    /    NM–05", 16, Color("94aaa5"), mono, HORIZONTAL_ALIGNMENT_RIGHT)


func _instrument(kind: int, x: float, y: float, c: Color) -> void:
	match kind:
		0:
			_rect(x-16, y-10, 32, 21, c)
			for i in 5:
				_rect(x-14+i*6, y-8, 4, 17, PAPER)
			for i: int in [0, 1, 3]:
				_rect(x-11+i*6, y-9, 4, 11, c)
		1:
			_line(x+1, y-1, x+13, y-14, c, 5)
			_dot(x+12, y-13, 4, c)
			_dot(x-2, y+1, 7, c)
			_dot(x-7, y+6, 9, c)
			_line(x-8, y+8, x+8, y-10, PAPER, 1.5)
			_line(x-11, y+4, x-5, y+10, PAPER, 2)
		2:
			_rect(x-15, y-3, 30, 15, c)
			_rect(x-13, y-1, 26, 11, PAPER)
			for i in 4:
				_line(x-13+i*6.5, y+(0 if i%2 else 10), x-6.5+i*6.5, y+(10 if i%2 else 0), c, 2)
			_line(x-12, y-12, x+4, y-5, c, 2.5)
			_line(x+12, y-12, x-4, y-5, c, 2.5)
		3:
			_dot(x-9, y-3, 6, c)
			_dot(x, y-7, 8, c)
			_dot(x+9, y-3, 6, c)
			_rect(x-9, y-4, 18, 7, c)
			for i in 3:
				_line(x-7+8*i, y+6, x-10+8*i, y+13, c, 2.3)
		4:
			_dot(x, y-10, 5, c)
			_dot(x, y-1, 5, c)
			_rect(x-5, y-10, 10, 9, c)
			draw_arc(Vector2(x,y-2), 9, 0, PI, 18, c, 2.5, true)
			_line(x, y+6, x, y+13, c, 2.5)
			_line(x-6, y+13, x+6, y+13, c, 2.5)


func _fader(x: float, y: float, accent: Color) -> void:
	for j in 5:
		_rect(x-22-j, y-16-j, 48+2*j, 42+2*j, Color("211c1817"))
	_rect(x-22, y-21, 46, 44, Color("252d2c"))
	_rect(x-21, y+21, 44, 3, Color("50504b"))
	_rect(x-20, y-20, 42, 40, Color("83867c"))
	for j in 37:
		var c := Color("d2cec0").lerp(Color("ffffed"), (1.0+cos(j*0.27))/2.0)
		_rect(x-20, y-20+j, 41, 1, c)
	for j: int in [-13, -9, 9, 13]:
		_rect(x-15, y+j, 31, 1.4, Color("878779"))
		_rect(x-15, y+j+1, 31, 1, Color("fffceb"))
	_rect(x-19,y-18,2,35,Color("fffef3d8"))
	_rect(x+18,y-18,2,35,Color("79796a8a"))
	_rect(x-21, y-3, 44, 6, INK)
	_rect(x-19, y-1, 40, 2, accent)
	_rect(x-20, y-20, 41, 2, Color("fffde8"))


func _channel(i: int, id: String) -> void:
	var x := RAIL_X + WIDTH*i
	var c: Color = COLORS[i]
	var level: int = board.levels[id]
	var goal: int = Board.GOAL[id]
	var matched := level == goal
	var active := board.target == id and not board.view.is_empty()
	var chosen := board.target == id and not board.offer.is_empty()
	var lift := 2 if pushed == i else 0
	var bg := Color("eae5d1") if hover == i else Color("ddd9c6")
	_rect(x+3, 211, 160, 518, bg)
	for j in 8:
		_rect(x+4+j, 214, 1, 512, Color(Color.WHITE,.13-j*.015))
		_rect(x+161-j, 214, 1, 512, Color(INK,.07-j*.008))
	_rect(x+2, 209, 162, 3, c)
	_rect(x+162, 212, 1, 517, Color("adb09f"))
	_rect(x+3, 211, 1, 517, Color("fff5d8"))
	if active or chosen or hover == i:
		var edge := Color("19765e") if board.phase == "undo_preview" else Color("ab5c24")
		draw_rect(Rect2(x+4,212,157,515), c if not active else edge, false, 3.0)
	_instrument(i, x+33, 245+lift, c.darkened(.22))
	_label(x+55, 245+lift, 89, channel(id), 22, INK, bold)
	_rect(x+15, 277, 136, 54, Color("a1a28f"))
	_rect(x+15, 275, 136, 54, Color("141e1e"))
	_rect(x+18, 278, 130, 48, Color("203533"))
	_label(x+25, 302, 25, "%02d" % (i+1), 16, Color("97ada1"), mono)
	_label(x+55, 302, 84, "%d" % level, 35,
			GOLD if active and board.phase == "preview" else SEA, mono, HORIZONTAL_ALIGNMENT_RIGHT)
	var shaft := x + 81
	_rect(shaft-6, TOP-11, 12, BOTTOM-TOP+22, Color("fff9e0"))
	_rect(shaft-6, TOP-12, 12, BOTTOM-TOP+22, Color("646a62"))
	_rect(shaft-4, TOP-10, 8, BOTTOM-TOP+18, Color("1b2524"))
	for k in 21:
		var yy := roundf(lerpf(BOTTOM, TOP, k/20.0))
		var major := k%4 == 0
		var length := 19 if major else (12 if k%2 == 0 else 7)
		_rect(shaft-27-length, yy, length, 2 if major else 1, Color("68736a"))
		if major:
			_label(x+5, yy, 25, str(k*5), 13, Color("374944"), mono, HORIZONTAL_ALIGNMENT_RIGHT)
	# Muting cuts the meter immediately while the physical cap travels.
	var mult := 0.0 if level == 0 else float(levels[id])/100.0
	var strength := mult*(0.85 + 0.08*sin(seconds*4.1 + i*3.3) + 0.07*sin(seconds*8.7+i))
	_rect(x+119, TOP-8, 26, BOTTOM-TOP+16, Color("9aa494"))
	_rect(x+120, TOP-9, 24, BOTTOM-TOP+16, Color("1c2c2c"))
	for j in 23:
		var lit := j < ceili(strength * 23)
		var light := Color("65cd9c") if j < 17 else (GOLD if j < 21 else SALMON)
		var slot := BOTTOM-j*11 - 4
		_rect(x+124, slot, 16, 7, light if lit else light.darkened(0.77))
		if lit:
			_rect(x+122, slot-2, 20, 11, Color(light,.10))
			_rect(x+124, slot, 16, 1, Color("ffffff68"))
	var mark := lerpf(BOTTOM, TOP, goal/100.0)
	draw_colored_polygon(PackedVector2Array([Vector2(shaft+21,mark), Vector2(shaft+35, mark-8),
			Vector2(shaft+35,mark+8)]), Color("855722"))
	draw_colored_polygon(PackedVector2Array([Vector2(shaft+23,mark), Vector2(shaft+34, mark-6),
			Vector2(shaft+34,mark+6)]), Color("ffb12c"))
	if active:
		var ghost := lerpf(BOTTOM, TOP, board.after/100.0)
		var pointer := Color("ab551f") if board.phase == "preview" else Color("007868")
		draw_rect(Rect2(shaft-23,ghost-15,46,30), Color(pointer,0.2 + .08 * sin(seconds*4)))
		draw_rect(Rect2(shaft-23,ghost-15,46,30), pointer, false, 2)
		_rect(shaft-21, ghost-1, 42, 3, pointer)
	_fader(shaft, roundf(lerpf(BOTTOM, TOP, float(levels[id])/100.0)), c)
	_rect(x+15, 653+lift, 136, 54, Color("868e83"))
	_rect(x+15, 652+lift, 136, 52, Color("f5ecd1"))
	_rect(x+16, 654+lift, 134, 48, Color("d2e2cc") if matched else Color("efdfb6"))
	if matched:
		_line(x+28, 677+lift, x+34, 683+lift, Color("21674e"), 3)
		_line(x+34, 683+lift, x+44, 670+lift, Color("21674e"), 3)
	else:
		draw_colored_polygon(PackedVector2Array([Vector2(x+26,678+lift), Vector2(x+40,670+lift),
				Vector2(x+40,686+lift)]), Color("9b601c"))
	_label(x+49, 678+lift, 94, t("Goal %d","目标 %d") % goal, 18,
			Color("215c4d") if matched else Color("6e430e"), bold)


func _message() -> Array:
	var n := board.matches()
	var ready := [t("SOUNDCHECK","等待调音"), t("Three moves to midnight", "三步完成午夜排练"),
			t("Try “Raise the piano.” below.", "先试试下方的「把钢琴调高」")]
	if board.writes > 0:
		ready = [t("SOUNDCHECK","等待调音"), t("Back at the desk","继续调音"),
				t("Tap a channel to preview a cue.","点击通道即可预览下一步。")]
	var won := [t("TAKE COMPLETE","排练完成"), t("All five in tune", "五路音量全部到位"),
			t("Keep exploring, undo, or start a new take.", "可以继续尝试、查看撤销，或重开一局。")]
	if n == 5 and board.phase in ["applied", "restored", "ready", "cancelled", "expired"]:
		return won
	if board.phase in ["preview", "undo_preview", "applied", "restored"]:
		var key := board.phase
		var names := {"preview":t("PREVIEW","调整预览"), "undo_preview":t("UNDO PREVIEW","恢复预览"),
				"applied":t("CHANGE VERIFIED","调整已核实"), "restored":t("RESTORED","已恢复原值")}
		var help := {"preview":t("Apply, or change your mind below.", "确认应用，或试试下面的改口指令。"),
				"undo_preview":t("Restore this level? Esc dismisses.", "要恢复这一档吗？按 Esc 放弃。"),
				"applied":t("New input clears the undo option.", "开始新输入就会清除本次撤销机会。"),
				"restored":t("Level verified. Try another channel.", "已读回核实。试试下一个通道。")}
		return [names[key], "%s   %d → %d" % [channel(board.target),board.before,board.after], help[key]]
	match board.phase:
		"locked": return [t("EDIT LOCK","已锁定"),t("Controls locked","编辑权限已关闭"),t("Unlock to continue.","解锁后再继续。")]
		"denied", "stale": return [t("STOPPED","已停止"),t("Review again","请重新预览"),t("Check the channel and permissions.","请核对推子和权限，再试一次。")]
		"cancelled": return [t("STOPPED","已取消"),t("No pending change","没有待执行的调整"),t("The current levels stay in place.","当前音量保持不变。")]
		"editing": return [t("NEW CUE","输入中"),t("Enter to preview","回车查看预览"),t("Only Apply changes a level.","预览不会改动音量。")]
		"none", "clarify": return [t("NO ACTION","等待指令"),t("Name a channel","请指明通道和动作"),t("Try “Lower the drums.”","例如“把鼓组调低。”")]
		"too_long": return [t("NO ACTION","未执行"),t("Cue too long","指令太长"),t("Shorten the whole line and try again.","请缩短整句后重试。")]
		"expired": return [t("TIMEOUT","已超时"),t("Review expired","本次机会已失效"),t("Preview a fresh cue to continue.","重新预览即可继续。")]
		"unavailable": return [t("OFFLINE","未加载"),t("Reader unavailable","识别器未加载"),t("Check the bundled speech.bin.","请检查随包的 speech.bin。")]
	return ready


func _screen() -> void:
	_rect(923, 170, 446, 163, Color("667068"))
	_rect(923, 167, 446, 164, Color("101a1b"))
	_rect(928, 173, 436, 153, Color("102626"))
	for row in 49:
		_rect(928, 174+row*3, 436, 1, Color("599a8910"))
	var msg := _message()
	var ink := GOLD if board.phase in ["preview","editing","locked","denied","stale","unavailable"] else SEA
	_dot(950, 198, 6, Color(ink,.22))
	_dot(950, 198, 3.8, ink)
	_label(964, 198, 230, msg[0], 17, ink, bold)
	if board.deadline > 0:
		_label(1261, 198, 77, "%02d s" % remaining, 18, ink, mono, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		for j in 32:
			var h := (1+absf(sin(j*.52+seconds*1.4)*cos(j*.13-seconds*.75))*8.0)
			_rect(1214+j*4, 198-h, 2, h*2, Color(ink,.78))
	_label(946, 246, 394, msg[1], 33, PAPER, bold)
	_label(946, 294, 398, msg[2], 18, Color("b8d7cc"), face)
	var title_text := t("Try a cue   /   Preview only","试试这些指令    /    仅预览")
	if board.matches() == 5:
		title_text = t("Free mix   /   Preview only","自由调音    /    仅预览")
	if board.can_follow():
		title_text = t("Change the cue before applying","确认前，你还可以改口")
	_label(926, 427, 435, title_text, 17, Color("d3d5bf"), bold)
	_rect(925, 586, 440, 1, Color("132427"))
	_rect(925, 587, 440, 1, Color("52615d"))


func _draw() -> void:
	if board == null:
		return
	_frame()
	var i := 0
	for id: String in Board.NAMES:
		_channel(i, id)
		i += 1
	_screen()
