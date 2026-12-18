extends "lantern_page.gd"
## Reuse the shop's paper, seal, fonts and language switch. Inputs use the same design space.

const NEXT := Rect2(998, 422, 405, 48)
const NAMES := {
	"index_raise":["Lift", "抬指"], "small_nod":["Nod", "点头"], "none":["Still", "静止"]
}
const CAPTIONS := {
	"idle":["Space turns the page", "按空格往下读"],
	"waiting":["One proposal · waiting for the story", "习惯提议了动作 · 等待剧情判断"],
	"prepared":["Reply ready · waiting for the accent", "剧情已有答复 · 等待重音"],
	"no_candidate":["No local proposal · story skipped", "习惯未提议动作 · 未请求剧情判断"],
	"guarded":["Too soon · no story request", "动作间隔太短 · 未请求剧情判断"],
	"still":["Story declined the gesture", "剧情否决了动作"],
	"playing":["Accepted · waiting for a visible pose", "已采纳 · 等待动作出现在画面里"],
	"visible":["On screen", "画面已确认"],
	"finished":["Gesture complete", "动作结束"],
	"unseen":["No visible pose · no receipt", "动作未显示 · 不记入手记"],
	"late":["Reply expired · no gesture", "错过重音 · 已丢弃建议"],
	"stopped":["Interrupted · pose cleared", "已打断 · 动作归零"],
	"interrupted":["Line changed · pose cleared", "台词已变 · 动作归零"],
	"blocked":["Profile unavailable · dialogue only", "习惯配置不可用 · 仅台词"],
	"invalid":["Invalid reply · dialogue only", "答复无效 · 仅台词"],
	"unavailable":["Provider busy or unavailable · dialogue only", "剧情服务忙或不可用 · 仅台词"]
}


static func row(index: int) -> Rect2:
	return Rect2(998, 168 + index * 49, 405, 48)


static func target(point: Vector2) -> String:
	for i in 5:
		if row(i).has_point(point):
			return str(i)
	for id in ["language", "stop", "save", "load", "clear"]:
		if BUTTONS[id].has_point(point):
			return id
	return "next" if NEXT.has_point(point) else ""


func _draw() -> void:
	if scene == null:
		return
	_cn = scene.chinese_ui
	_top()
	_chapter()
	_logbook()
	_speech()


func _chapter() -> void:
	_text(1000, 144, 284, _word(["The Third Chime", "第三声铃"]), 27, INK, 1)
	_text(1290, 146, 107, _word(["Keys 1–5", "按键 1 – 5"]), 16, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in 5:
		var cy := row(i).get_center().y
		var line: Dictionary = scene.LINES[i]
		var active: bool = scene.current == i
		if active or hover == str(i):
			brush([997, cy - 22, 1404, cy - 23, 1405, cy + 22, 996, cy + 23],
				TEAL if active else "e1c999")
			if active:
				box(999, cy - 21, 4, 42, "daac62")
		else:
			pen(1000, cy + 23, 1400, cy + 23, "9d774c75", 1)
		_text(1010, cy, 33, str(i + 1), 23, "ffcb7a" if active else CINNABAR, 2, HORIZONTAL_ALIGNMENT_CENTER)
		pen(1051, cy - 9, 1051, cy + 9, "e7c280" if active else "ae845d", 1)
		_text(1068, cy, 221, _word(line.cue), 21, PAPER if active else INK)
		_text(1295, cy, 92, _word(line.delivery), 17, "fedda2" if active else BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	var hot := hover == "next"
	draw_rect(NEXT, Color("33746b" if hot else TEAL))
	brush([1019, 437, 1034, 446, 1019, 455], "ffd38a")
	var title := _word(["Next line", "下一句"])
	if scene.current == -1:
		title = _word(["Begin", "开场"])
	elif scene.current == 4:
		title = _word(["Back to the first line", "回到第一句"])
	_text(1051, 446, 255, title, 20, PAPER)
	_text(1310, 446, 75, _word(["Space", "空格"]), 17, "fedda2", 0, HORIZONTAL_ALIGNMENT_RIGHT)
	var label := "Qwen 2.5 · CPU" if scene.live_story else _word(["Offline rehearsal", "离线试演 · 固定答复"])
	var tint := TEAL
	if scene.provider_error != "":
		label = _word(["Unavailable", "不可用"]) + " · " + scene.provider_error
		tint = CINNABAR
	elif not scene.worker.ready and not scene.worker.busy:
		label += _word([" · opening", " · 准备中"])
		tint = BROWN
	dot(1008, 495, 4, tint)
	_text(1023, 495, 236, label, 17, tint)
	_text(1260, 495, 138, _word(["Calls  %d", "请求  %d 次"]) % scene.requests, 17, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	_rule(518)


func _logbook() -> void:
	var played: Array = scene.cues.played
	_text(1000, 547, 249, _word(["On-screen history", "动作手记"]), 24, INK, 1)
	_text(1260, 547, 138, "%d / 64" % played.size(), 18, BROWN, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	if played.is_empty():
		_text(1002, 587, 397, _word(["Try line 1, then 2 and 3.", "先试第一句，再看第二句和第三句。"]), 18, TEAL)
	else:
		var recent := played.slice(-4)
		for i in recent.size():
			var x := 1004 + 100 * i
			var id: String = recent[i]
			diamond(x + 4, 587, 3.5 if id == "none" else 5.0, BROWN if id == "none" else CINNABAR)
			_text(x + 16, 587, 79, _word(NAMES[id]), 19, TEAL)
	_text(1001, 630, 126, _word(["Motion peak", "动作峰值"]), 17, BROWN)
	pen(1129, 630, 1334, 630, "d2b482", 4)
	if scene.peak > 0:
		var x: float = 1129 + scene.peak * 205
		pen(1129, 630, x, 630, CINNABAR, 4)
		diamond(x, 630, 5, CINNABAR)
	_text(1341, 630, 57, "%d%%" % roundi(scene.peak * 100.0), 17, TEAL, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	for id: String in FILE_ACTIONS:
		var area: Rect2 = BUTTONS[id]
		var hot := hover == id
		var tint := CINNABAR if id == "clear" else TEAL
		draw_rect(area, Color(tint), hot, -1 if hot else 1.25, true)
		_text(area.position.x + 9, 697, area.size.x - 45, _word(FILE_ACTIONS[id]), 20,
			PAPER if hot else tint, 0, HORIZONTAL_ALIGNMENT_CENTER)
		_text(area.end.x - 31, 696, 21, FILE_ACTIONS[id][2], 17, PAPER if hot else BROWN, 2,
			HORIZONTAL_ALIGNMENT_CENTER)
	var note := _word(["Saves the line and Ling’s history", "存档会保留当前台词和阿翎的动作手记"])
	if scene.notice in NOTICES:
		note = _word(NOTICES[scene.notice])
	if scene.checkpoint > 0:
		note += "  ·  #%d" % scene.checkpoint
	_text(998, 757, 405, note, 16, BROWN if scene.notice == "" else CINNABAR, 0, HORIZONTAL_ALIGNMENT_CENTER)


func _speech() -> void:
	brush([40,613, 51,603, 911,603, 922,616, 922,773, 910,785, 51,785, 40,772], "28191fcc")
	brush([37,607, 48,596, 908,596, 919,607, 919,767, 908,778, 48,778, 37,767], NIGHT, "8b5d39", 3)
	brush([45,611, 52,604, 904,604, 911,611, 911,763, 904,770, 52,770, 45,763], NIGHT, BRASS, 1.4)
	for x in [55, 900]:
		for y in [615, 759]:
			diamond(x, y, 3.2, BRASS)
	brush([75,619, 164,619, 171,637, 164,655, 75,655, 68,637], CINNABAR)
	_text(73, 637, 92, _word(["Ling", "阿 翎"]), 25, PAPER, 1, HORIZONTAL_ALIGNMENT_CENTER)
	var state := _word(CAPTIONS[scene.phase])
	if scene.phase in ["visible", "finished"] and scene.accepted in NAMES:
		state += "  ·  " + _word(NAMES[scene.accepted])
	_text(192, 637, 539, state, 19, "ecd09d")
	var hot := hover == "stop"
	draw_rect(BUTTONS.stop, Color("ab392c" if hot else "deb171"), hot, -1 if hot else 1.4, true)
	box(771, 632, 11, 11, "fdd395")
	_text(790, 637, 55, _word(["Stop", "打断"]), 19, PAPER)
	_text(846, 637, 41, "Esc", 16, "edce94", 2)
	var quote := _word(["Give that silver bell a shake. Hear it?", "把柜台上那只银铃摇一摇，听见了吗？"])
	if scene.current >= 0:
		quote = _word(scene.LINES[scene.current].line)
	_text(73, 695, 814, quote, 34 if _cn else 33, "fff4d6", 1)
	pen(78, 743, 881, 743, "426067", 2.6)
	if scene.talking:
		var progress: float = float(scene.age_ms) / scene.SPEECH_MS
		pen(78, 743, 78 + progress * 803, 743, "efb85c", 3)
		diamond(78 + progress * 803, 743, 5.5, "fcd477")
		var beat: float = 78.0 + 803.0 * scene.ACCENT_MS / scene.SPEECH_MS
		pen(beat, 735, beat, 751, "ffdc91", 1.8)
	else:
		diamond(479, 743, 4.5, BRASS)
