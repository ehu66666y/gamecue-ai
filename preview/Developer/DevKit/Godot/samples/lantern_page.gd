extends "lantern_ink.gd"
## The ledger owns all text and hit areas in one coordinate space.

const INK := "273435"
const TEAL := "205653"
const BRASS := "d5a762"
const BROWN := "79593d"
const CINNABAR := "a63727"
const PAPER := "fff0cc"
const NIGHT := "152e38"
const TAB := Rect2(772, 12, 174, 41)
const BUTTONS := {
	"language": Rect2(1329, 40, 72, 45),
	"0": Rect2(998, 168, 405, 54),
	"1": Rect2(998, 224, 405, 54),
	"2": Rect2(998, 280, 405, 54),
	"3": Rect2(998, 336, 405, 54),
	"manual": Rect2(998, 403, 405, 52),
	"save": Rect2(998, 671, 125, 52),
	"load": Rect2(1132, 671, 125, 52),
	"clear": Rect2(1266, 671, 137, 52),
	"stop": Rect2(757, 615, 136, 46)
}
const STATUS := {
	"idle":["Pick a line from the ledger", "在右页选一句台词"],
	"waiting":["Listening · local model working", "说话中 · 本机模型正在判断"],
	"queued":["Reply ready · waiting for the accent", "建议已到 · 等待重音"],
	"guard":["Rest · memory interval, no request", "记忆间隔 · 本轮未请求模型"],
	"late":["Missed the beat · no gesture", "错过重音 · 已丢弃建议"],
	"still":["Model chose stillness", "模型选择 · 保持静止"],
	"lifting":["Gesture accepted", "收到抬手建议"],
	"raised":["Model chose the index lift", "模型选择 · 抬起食指"],
	"manual":["Manual rehearsal · no memory", "手动试演 · 不写入记忆"],
	"preview":["Manual rehearsal · no memory", "手动试演 · 不写入记忆"],
	"stopped":["Interrupted · hand at rest", "已打断 · 手势归零"],
	"invalid":["Unavailable reply · no gesture", "未取得有效建议 · 保持静止"],
	"missing":["Text only · try a manual pose", "仅台词 · 可手动试演"]
}
const NOTICES := {
	"saved":["Gesture memory saved locally", "动作记忆已保存到本机"],
	"loaded":["Saved memory restored", "已恢复存档中的动作记忆"],
	"cleared":["Live memory cleared · save kept", "本轮记忆已清空 · 存档保留"],
	"empty":["No local save yet", "还没有本机存档"],
	"bad":["Invalid save · live memory kept", "存档无效 · 现有记忆已保留"],
	"failed":["Could not write the save", "无法写入存档"]
}
const FILE_ACTIONS := {
	"save":["Save", "保存", "S"], "load":["Load", "读档", "L"], "clear":["Clear live", "清本轮", "R"]
}
var scene
var hover := ""
var _plain := SystemFont.new()
var _display := SystemFont.new()
var _roman := SystemFont.new()
var _cn := true


func _ready() -> void:
	_plain.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC", "Arial"])
	_display.font_names = PackedStringArray(["KaiTi", "STKaiti", "Noto Serif CJK SC", "Microsoft YaHei"])
	_roman.font_names = PackedStringArray(["Georgia", "Cambria", "Liberation Serif"])


static func hit(point: Vector2) -> String:
	for id: String in BUTTONS:
		if BUTTONS[id].has_point(point):
			return id
	return ""


func _word(words: Array) -> String:
	return words[int(_cn)]


func _text(x: float, cy: float, span: float, words: String, px: int, tint: String, face := 0,
		align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var font: Font = _plain
	if face != 0:
		font = _display if _cn and face == 1 else _roman
	while px > 13 and font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > span:
		px -= 1
	var baseline := cy + (font.get_ascent(px) - font.get_descent(px)) * 0.5
	draw_string(font, Vector2(x, roundf(baseline)), words, align, span, px, Color(tint))


func _draw() -> void:
	if scene == null:
		return
	_cn = scene.chinese_ui
	_top()
	_choices()
	_memory()
	_dialogue()
	if scene.hosted:
		var hot := hover == "studio"
		draw_rect(TAB,Color(TEAL if hot else NIGHT))
		draw_rect(TAB,Color(BRASS),false,1.5,true)
		_text(780,32,35,"F2",19,BRASS,2,HORIZONTAL_ALIGNMENT_CENTER)
		pen(819,21,819,43,BRASS,1)
		_text(827,32,111,_word(["Night Mix","深夜调音台"]),18,PAPER,0,HORIZONTAL_ALIGNMENT_CENTER)


func _rule(y: float) -> void:
	pen(998, y, 1190, y, "b69165", 1.2)
	diamond(1200, y, 4, "a67748")
	pen(1210, y, 1402, y, "b69165", 1.2)


func _top() -> void:
	# A small artist's seal based on the hanging lantern.
	brush([1000, 34, 1047, 32, 1048, 96, 1000, 98], CINNABAR)
	pen(1024, 40, 1024, 49, PAPER, 2)
	pen(1013, 49, 1035, 49, PAPER, 2)
	path("1016 49 C 1004 55 1005 73 1015 78 1033 78 C 1042 72 1042 55 1032 49", "", PAPER, 1.9)
	diamond(1024, 64, 8, PAPER)
	diamond(1024, 64, 4, CINNABAR)
	pen(1024, 78, 1024, 89, PAPER, 2)
	pen(1020, 86, 1028, 86, PAPER, 1.8)
	_text(1061, 51, 248, _word(["Lantern Lane", "灯下拾遗"]), 43, INK, 1)
	_text(1065, 85, 248, _word(["LOST & FOUND   /   NIGHT SHIFT", "拾光巷失物铺  ·  夜班手记"]), 16, BROWN)
	var hot := hover == "language"
	draw_rect(BUTTONS.language, Color(TEAL), hot, -1 if hot else 1.5, true)
	_text(1329, 62, 72, "EN" if _cn else "中文", 21, PAPER if hot else TEAL, 0, HORIZONTAL_ALIGNMENT_CENTER)
	_rule(118)


func _choices() -> void:
	_text(1001, 144, 277, _word(["Choose Ling’s line", "给阿翎选一句台词"]), 23, INK, 1)
	_text(1280, 145, 119, _word(["Keys 1–4", "按键 1 – 4"]), 16, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in 4:
		var area: Rect2 = BUTTONS[str(i)]
		var cy := area.get_center().y
		var row: Dictionary = scene.LINES[i]
		var selected: bool = scene.current == i and scene.phase not in ["manual", "preview", "idle"]
		var hot := hover == str(i)
		if selected or hot:
			brush([997, cy - 24, 1403, cy - 25, 1405, cy + 23, 996, cy + 25],
				TEAL if selected else "e1c999")
			if selected:
				box(999, cy - 23, 4, 48, "daac62")
		else:
			pen(1000, cy + 26, 1400, cy + 26, "9d774c75", 1)
		_text(1011, cy, 34, str(i + 1), 25, "ffcb7a" if selected else CINNABAR, 2, HORIZONTAL_ALIGNMENT_CENTER)
		pen(1052, cy - 10, 1052, cy + 10, "e7c280" if selected else "ae845d", 1)
		_text(1070, cy, 219, _word(row.cue), 23, PAPER if selected else INK)
		_text(1297, cy, 90, _word(row.delivery), 17, "fedda2" if selected else BROWN, 0,
			HORIZONTAL_ALIGNMENT_RIGHT)
	var preview: bool = hover == "manual" or scene.phase in ["manual", "preview"]
	draw_rect(BUTTONS.manual, Color(TEAL), preview, -1 if preview else 1.7, true)
	var tint := PAPER if preview else TEAL
	brush([1020, 420, 1035, 429, 1020, 438], tint)
	_text(1051, 429, 257, _word(["Rehearse · no memory", "手动试演 · 不记忆"]), 20, tint)
	_text(1307, 429, 80, _word(["Space", "空格"]), 16, tint, 0, HORIZONTAL_ALIGNMENT_RIGHT)


func _memory() -> void:
	var model := _word(["Local model · on demand", "本机模型 · 按需请求"]) if scene.server_selected else "Qwen 2.5 · 0.5B · CPU"
	var tint := TEAL
	if scene.unavailable != "":
		tint = CINNABAR
		if scene.unavailable == "missing" or scene.unavailable == "platform":
			model = _word(["Local model unavailable", "本机模型不可用"])
		else:
			model = _word(["Model unavailable", "模型不可用"]) + " · " + str(scene.unavailable)
	elif not scene.loaded:
		tint = BROWN
		model = _word(["Opening adapter…", "正在初始化接口…"]) if scene.server_selected else _word(["Loading Qwen…", "正在加载 Qwen…"])
	dot(1010, 488, 5.5, tint)
	_text(1026, 488, 281, model, 18, tint)
	var timing := "%d ms" % scene.latency_ms if scene.latency_ms >= 0 else "— ms"
	if scene.phase == "waiting":
		timing = "%d ms" % scene.age_ms
	_text(1307, 488, 92, timing, 18, tint, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	_rule(515)
	_text(1000, 544, 195, _word(["Gesture log", "动作手记"]), 25, INK, 1)
	var counts := _word(["Recent  %d/16    8 wk  %d", "近期  %d/16    八周  %d"]) % [scene.memory_count,scene.week_count]
	_text(1188, 544, 211, counts,
		16, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	if scene.recent.is_empty():
		_text(1002, 594, 391, _word(["No decisions yet.", "还没记下动作。"]), 20, TEAL)
		var hint := _word(["Try the first line, then the fourth.", "先选第一句，再试试第四句。"])
		if scene.unavailable != "":
			hint = _word(["Space rehearses without a story cue.", "按空格可单独试演，不会记入手记。"])
		_text(1002, 628, 399, hint, 17, BROWN)
	else:
		for j in mini(3, scene.recent.size()):
			var entry: Dictionary = scene.recent[j]
			var y := 580 + 31 * j
			var played: bool = entry.kind == "played"
			var line_title := "—"
			for line: Dictionary in scene.LINES:
				if line.beat == entry.beat:
					line_title = _word(line.cue)
			diamond(1008, y, 4 if played else 2.5, CINNABAR if played else BROWN)
			_text(1022, y, 182, line_title, 17, INK)
			_text(1211, y, 92, _word(["Lift", "抬指"] if played else ["Still", "静止"]), 17,
				CINNABAR if played else TEAL)
			var seconds := int(entry.age_s)
			var stamp := str(seconds) + _word(["s ago", " 秒前"]) if seconds < 60 else \
				str(floori(seconds / 60.0)) + _word(["m ago", " 分前"])
			_text(1291, y, 108, stamp, 16, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	for id: String in FILE_ACTIONS:
		var area: Rect2 = BUTTONS[id]
		var hot := hover == id
		var color := CINNABAR if id == "clear" else TEAL
		draw_rect(area, Color(color), hot, -1 if hot else 1.25, true)
		_text(area.position.x + 9, 697, area.size.x - 45, _word(FILE_ACTIONS[id]), 20,
			PAPER if hot else color, 0, HORIZONTAL_ALIGNMENT_CENTER)
		_text(area.end.x - 31, 696, 21, FILE_ACTIONS[id][2], 17, PAPER if hot else BROWN, 2,
			HORIZONTAL_ALIGNMENT_CENTER)
	var note := _word(["One local save · Clear live keeps it", "本机单存档 · 清本轮会保留存档"])
	if scene.notice in NOTICES:
		note = _word(NOTICES[scene.notice])
	_text(997, 758, 407, note, 16, CINNABAR if scene.notice != "" else BROWN, 0,
		HORIZONTAL_ALIGNMENT_CENTER)


func _dialogue() -> void:
	brush([40, 613, 51, 603, 911, 603, 922, 616, 922, 773, 910, 785, 51, 785, 40, 772], "28191fcc")
	brush([37, 607, 48, 596, 908, 596, 919, 607, 919, 767, 908, 778, 48, 778, 37, 767],
		NIGHT, "8b5d39", 3)
	brush([45, 611, 52, 604, 904, 604, 911, 611, 911, 763, 904, 770, 52, 770, 45, 763],
		NIGHT, BRASS, 1.4)
	for x in [55, 900]:
		for y in [615, 759]:
			diamond(x, y, 3.2, BRASS)
	brush([75, 619, 164, 619, 171, 637, 164, 655, 75, 655, 68, 637], CINNABAR)
	_text(73, 637, 92, _word(["Ling", "阿 翎"]), 25, PAPER, 1, HORIZONTAL_ALIGNMENT_CENTER)
	var state: String = _word(STATUS[scene.phase])
	_text(192, 637, 539, state, 19, "ecd09d")
	var hot := hover == "stop"
	draw_rect(BUTTONS.stop, Color("ab392c" if hot else "deb171"), hot, -1 if hot else 1.4, true)
	box(771, 632, 11, 11, "fdd395")
	_text(790, 637, 55, _word(["Stop", "打断"]), 19, PAPER)
	_text(846, 637, 41, "Esc", 16, "edce94", 2)
	var quote := _word(["Is this the silver bell you lost?", "柜台上的银铃，像不像你丢的那只？"])
	if scene.current >= 0:
		quote = _word(scene.LINES[scene.current].line)
	_text(73, 695, 814, quote, 34 if _cn else 33, "fff4d6", 1)
	var progress: float = float(scene.age_ms) / scene.SPEECH_MS if scene.talking else 0.0
	pen(78, 743, 881, 743, "426067", 2.6)
	if scene.talking:
		pen(78, 743, 78 + progress * 803, 743, "efb85c", 3)
		diamond(78 + progress * 803, 743, 5.5, "fcd477")
		var beat: float = 78.0 + 803.0 * scene.ACCENT_MS / scene.SPEECH_MS
		pen(beat, 735, beat, 751, "ffdc91", 1.8)
	else:
		diamond(479, 743, 4.5, BRASS)
