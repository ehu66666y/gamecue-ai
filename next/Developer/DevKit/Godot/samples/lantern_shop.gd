extends Control
## One actor. Speech starts on input. Advice may affect a pose only inside the current beat.

const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
const Recollection := preload("res://addons/gamecue_reader/gesture_recollection.gd")
const DIVIDER := "\n~trends~\n"
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Local := preload("res://addons/gamecue_reader/local_story.gd")
const Gesture := preload("res://addons/gamecue_reader/gesture_player.gd")
const Art := preload("lantern_art.gd")
const Actor := preload("lantern_actor.gd")
const Page := preload("lantern_page.gd")

const PAGE := Vector2(1440, 810)
const STORY_SHA256 := "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
const SLOT := "user://gamecue-lantern-memory-v1.gcm"
const SPEECH_MS := 4100
const ACCENT_MS := 910
const EXPIRY_MS := 2350
const LINES := [
	{"plot":"lost_property", "beat":"explain", "tone":"emphatic",
	 "cue":["Explain the bell", "解释银铃的来历"], "delivery":["Emphatic", "郑重"],
	 "line":["Listen. There’s a note inside the bell.", "听好了，这只银铃里头，藏着一张纸条。"],
	 "features":[0.87, 0.4, 0.14, 0.68, 0.82]},
	{"plot":"first_visit", "beat":"welcome", "tone":"calm",
	 "cue":["Welcome a visitor", "招呼客人进门"], "delivery":["Calm", "平和"],
	 "line":["Come in. It’s pouring out there.", "进来避避雨吧。瞧，袖口都湿透了。"],
	 "features":[0.38, 0.43, 0.35, 0.12, 0.55]},
	{"plot":"keep_quiet", "beat":"listen", "tone":"quiet",
	 "cue":["Listen at the door", "听门外的脚步声"], "delivery":["Hushed", "轻声"],
	 "line":["Shh… Someone’s just outside.", "嘘……门外的脚步声，停了。"],
	 "features":[0.24, 0.2, 0.54, 0.6, 0.23]},
	{"plot":"lost_property", "beat":"new_clue", "tone":"excited",
	 "cue":["Reveal a clue", "发现新的线索"], "delivery":["Excited", "惊喜"],
	 "line":["Wait! That’s your name on the note!", "等等！纸条上写的，正是你的名字！"],
	 "features":[1.0, 0.7, 0.08, 0.76, 0.98]}
]
const SHORTCUTS := {
	KEY_1:"0", KEY_2:"1", KEY_3:"2", KEY_4:"3", KEY_ESCAPE:"stop", KEY_SPACE:"manual",
	KEY_S:"save", KEY_L:"load", KEY_R:"clear", KEY_M:"language"
}

signal switch_requested
@export var hosted := false
@export var chinese_ui := true
@export_group("Optional story provider")
## Only enable for a trusted local server. Never read these settings from a player save.
@export var use_local_server := false
@export_range(0, 65535) var local_port := 0
@export var local_model := ""
var server_selected := false
## Empty uses the trusted GameCueStory sibling of the executable or editor project.
var worker_directory := ""
var worker := Worker.new()
var advisor := _new_advisor()
var gesture := Gesture.new(1, null, 17)
var actor := Actor.new()
var sheet := Node2D.new()
var page := Page.new()
var current := -1
var talking := false
var manual := false
var revision := 1
var sequence := 0
var phase := "idle"
var age_ms := 0
var latency_ms := -1
var weight := 0.0
var recent := []
var memory_count := 0
var week_count := 0
var notice := ""
var loaded := false
var unavailable := ""
var _started := 0
var _notice_until := 0
var _next_history := 0
var _ticket: Advisor.Ticket
var _job := 0
var _answer: Worker.Reply
var _awaiting := false
var _desktop := false
var _checking_zero := false
var _sample_frame := -1
var _drawn_ticket: Advisor.Ticket
var _drawn_revision := -1
var _drawn_weight := 0.0
var _pose_submitted := false
var _pressed := ""
var _started_worker := false


static func _new_advisor() -> Recollection:
	var moments := []
	for line: Dictionary in LINES:
		moments.append(line.beat + "/" + line.tone)
	return Recollection.new("lantern_lane", "counter", "ling", ["index_raise"], moments, false, ["expressive"])


func _ready() -> void:
	add_child(sheet)
	sheet.add_child(Art.new())
	sheet.add_child(actor)
	_desktop = DisplayServer.get_name() != "headless"
	if _desktop:
		actor.draw.connect(_on_actor_draw)
		actor.shown.connect(_on_shown)
		actor.visibility_changed.connect(_forget_draw)
		RenderingServer.frame_post_draw.connect(_presented)
	page.scene = self
	sheet.add_child(page)
	resized.connect(_fit)
	mouse_exited.connect(_leave_buttons)
	visibility_changed.connect(_on_visibility)
	_fit()
	server_selected = use_local_server
	if server_selected:
		_started_worker = Local.start(worker, local_port, local_model)
	else:
		_started_worker = worker.start(worker_directory, STORY_SHA256)
	if not _started_worker:
		unavailable = "config" if server_selected else "platform"


func _fit() -> void:
	var factor := minf(size.x / PAGE.x, size.y / PAGE.y)
	sheet.scale = Vector2.ONE * factor
	sheet.position = (size - PAGE * factor) * 0.5
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("211922"))


func _on_visibility() -> void:
	if not is_visible_in_tree():
		_cut()
		phase = "stopped"


func _exit_tree() -> void:
	if RenderingServer.frame_post_draw.is_connected(_presented):
		RenderingServer.frame_post_draw.disconnect(_presented)
	_cut()
	worker.close()
	page.scene = null


func _cancel_advice() -> void:
	_forget_draw()
	_checking_zero = false
	_sample_frame = -1
	worker.cancel()
	advisor.interrupt()
	_ticket = null
	_answer = null
	_awaiting = false
	_job = 0


func _cut() -> void:
	_cancel_advice()
	talking = false
	manual = false
	revision += 1
	gesture.stop()
	gesture.reset(revision)
	weight = 0.0
	actor.weight = 0.0
	actor.revision = revision
	actor.speaking = false
	actor.queue_redraw()


func _update_frame(now: int) -> bool:
	var line: Dictionary = LINES[maxi(0, current)]
	return advisor.update(now, "shop", line.plot, line.beat, line.tone, talking and not manual)


func _begin(index: int, preview: bool, now: int) -> void:
	_cut()
	current = index
	manual = preview
	talking = true
	_started = now
	age_ms = 0
	latency_ms = -1
	notice = ""
	actor.mood = LINES[current].tone
	actor.speaking = true
	if preview:
		phase = "manual"
		return
	if not _update_frame(now):
		phase = "invalid"
		return
	if not unavailable.is_empty():
		phase = "missing"
		return
	_ticket = advisor.request(now, EXPIRY_MS)
	if _ticket == null:
		phase = "guard"
		return
	phase = "waiting"
	_poll_advice(now)


func _play(now: int) -> bool:
	sequence += 1
	var v: Array = LINES[current].features
	return gesture.try_start(revision, sequence, now, v[0], v[1], v[2], v[3], v[4])


func _poll_advice(now: int) -> void:
	if _ticket == null or _awaiting:
		return
	if not talking or manual or age_ms >= EXPIRY_MS or not advisor.pending(_ticket, now):
		_cancel_advice()
		phase = "late"
		return
	if not unavailable.is_empty():
		_cancel_advice()
		phase = "missing"
		return
	if _job == 0 and worker.ready:
		_job = worker.submit(Advisor.INSTRUCTIONS, advisor.prompt(_ticket, now), _ticket.choices.size(),
			EXPIRY_MS - age_ms)
	if _job == 0:
		return
	if _answer == null:
		var reply := worker.poll()
		if reply == null:
			return
		if reply.job != _job or not reply.error.is_empty():
			_cancel_advice()
			phase = "late" if reply.error == "timeout" else "invalid"
			return
		latency_ms = reply.elapsed_ms
		_answer = reply
		phase = "queued"
	# Wait for the accent, never for the model. Late answers are discarded above.
	if age_ms < ACCENT_MS:
		return
	# A canonical zero is a decision even without a display. On a real stage only
	# the current speaking sample can witness it. Never wait a second tick for proof.
	if _answer.wire == '{"choice":0}' and not _checking_zero and _on_stage():
		_checking_zero = true
		return
	_resolve(now, false)


func _resolve(now: int, witnessed_still: bool) -> void:
	_checking_zero = false
	if now - _started >= EXPIRY_MS or not advisor.pending(_ticket, now):
		_cancel_advice()
		phase = "late"
		return
	var still := _answer.wire == '{"choice":0}'
	var allowed := is_visible_in_tree() and talking and not manual and gesture.is_ready()
	var approved := advisor.resolve(_ticket, now, _answer.wire, allowed, witnessed_still)
	_answer = null
	_job = 0
	if approved == "index_raise":
		if (not _desktop or _on_stage()) and _play(now):
			phase = "lifting"
			if _desktop:
				_awaiting = true
				return
			# Simulate the motion headlessly without claiming it was presented.
		else:
			phase = "invalid"
		advisor.report(_ticket, now, false)
	else:
		phase = "still" if still and allowed else "invalid"
	_ticket = null
	_history()


# This sample owns its main window and art bounds. Reject other render targets,
# cropped silhouettes, invisible layers and clipped or transparent ancestors.
func _on_stage() -> bool:
	if not _desktop or not is_inside_tree() or not can_process() or not actor.is_visible_in_tree():
		return false
	var view := get_tree().root
	if (actor.get_viewport() != view or not view.visible or view.mode == Window.MODE_MINIMIZED
			or not RenderingServer.is_render_loop_enabled() or not DisplayServer.window_can_draw(view.get_window_id())):
		return false
	var transform_to_view := actor.get_global_transform_with_canvas()
	var bounds := transform_to_view * Rect2(175, 53, 594, 537)
	if (not transform_to_view.is_finite() or is_zero_approx(transform_to_view.determinant())
			or not view.get_visible_rect().encloses(bounds)):
		return false
	var opacity := actor.self_modulate.a
	var item: Node = actor
	while item != view:
		if item == null or item.is_queued_for_deletion():
			return false
		if item is CanvasItem:
			opacity *= item.modulate.a
			if (item.visibility_layer & view.canvas_cull_mask) == 0 or item.clip_children != CanvasItem.CLIP_CHILDREN_DISABLED:
				return false
			if item is Control and item.clip_contents:
				var clipping: Transform2D = item.get_global_transform_with_canvas()
				if not clipping.is_finite() or is_zero_approx(clipping.determinant()):
					return false
				if not Rect2(Vector2.ZERO, item.size).encloses(clipping.affine_inverse() * bounds):
					return false
		elif item is CanvasLayer and (not item.visible or item.custom_viewport != null):
			return false
		item = item.get_parent()
	return opacity > 0.05


func _forget_draw() -> void:
	_drawn_ticket = null
	_pose_submitted = false


# CanvasItem.draw precedes the actor's drawing commands. Its shown signal
# identifies the raised hand in those commands. Neither signal is a receipt.
func _on_actor_draw() -> void:
	_forget_draw()
	if not (_checking_zero or _awaiting) or _ticket == null or not _on_stage():
		return
	if (_sample_frame != Engine.get_process_frames() or actor.revision != revision
			or not actor.speaking or actor.weight != weight):
		return
	_drawn_ticket = _ticket
	_drawn_revision = revision
	_drawn_weight = weight


func _on_shown(shown_revision: int, visible_weight: float) -> void:
	if (_awaiting and _drawn_ticket != null and shown_revision == _drawn_revision
			and visible_weight == _drawn_weight and visible_weight > 0.024):
		_pose_submitted = true


func _presented() -> void:
	if _ticket == null or not (_checking_zero or _awaiting) or not talking or manual:
		return
	var now := Time.get_ticks_msec()
	var witnessed := (is_same(_ticket, _drawn_ticket) and _drawn_revision == revision
			and actor.revision == revision and _sample_frame == Engine.get_process_frames()
			and actor.speaking and actor.weight == _drawn_weight and weight == _drawn_weight
			and now - _started >= ACCENT_MS and now - _started < SPEECH_MS - 420 and _on_stage())
	var lifted := witnessed and _pose_submitted and gesture.is_active()
	_forget_draw()
	if _checking_zero:
		_resolve(now, witnessed and _drawn_weight == 0.0)
		return
	if not lifted:
		return
	if advisor.report(_ticket, now, true):
		phase = "raised"
	else:
		gesture.stop()
		phase = "invalid"
	_ticket = null
	_awaiting = false
	_history()


func _history() -> void:
	var data: Dictionary = JSON.parse_string(advisor.memory_summary())
	recent = data.recent
	memory_count = 0
	for item: Dictionary in data.habits:
		memory_count += int(item.count)
	# Count local receipts, including deliberate stillness, for display only.
	week_count = 0
	var rows := advisor.export_trends().split("\n")
	for row in range(2,rows.size()):
		var values := rows[row].split("|")
		for column in range(1,values.size()):
			week_count += int(values[column])
	page.queue_redraw()


func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	# The dummy display reports a permanently minimized window once its loop starts.
	if talking and _desktop and (get_window().mode == Window.MODE_MINIMIZED or (_awaiting and not _on_stage())):
		_cut()
		phase = "stopped"
	if _started_worker:
		unavailable = worker.error
		loaded = loaded or worker.ready or worker.busy
	if not notice.is_empty() and now >= _notice_until:
		notice = ""
	age_ms = mini(SPEECH_MS, now - _started) if talking else 0
	if talking and age_ms >= SPEECH_MS:
		if phase in ["waiting", "queued", "lifting"]:
			phase = "late"
		_cut()
	if not _update_frame(now):
		_cut()
		phase = "invalid"
	if talking:
		if manual:
			if phase == "manual" and age_ms >= ACCENT_MS and age_ms < EXPIRY_MS:
				phase = "preview" if _play(now) else "invalid"
		else:
			_poll_advice(now)
	_forget_draw()
	_sample_frame = Engine.get_process_frames()
	weight = gesture.sample(revision, now)
	actor.weight = weight
	actor.seconds = now / 1000.0
	actor.revision = revision
	actor.speaking = talking and age_ms > 90 and age_ms < SPEECH_MS - 420
	if now >= _next_history:
		_history()
		_next_history = now + 500
	actor.queue_redraw()
	page.queue_redraw()


func _save() -> bool:
	var memory := advisor.export_memory()
	var trends := advisor.export_trends()
	if memory.is_empty() or memory.length() > 8192 or trends.is_empty() or trends.length() > Recollection.SAVE_LIMIT:
		return false
	var text := memory + DIVIDER + trends
	var file := FileAccess.open(SLOT + ".part", FileAccess.WRITE)
	if file == null:
		return false
	var ok := file.store_string("L2 " + text.sha256_text() + "\n" + text)
	file.flush()
	ok = ok and file.get_error() == OK
	file.close()
	if not ok:
		return false
	return DirAccess.rename_absolute(ProjectSettings.globalize_path(SLOT + ".part"),
		ProjectSettings.globalize_path(SLOT)) == OK


func _load(now: int) -> String:
	if not FileAccess.file_exists(SLOT):
		return "empty"
	var file := FileAccess.open(SLOT, FileAccess.READ)
	if file == null:
		return "bad"
	if file.get_length() < 69 or file.get_length() > 8192 + 68 + DIVIDER.length() + Recollection.SAVE_LIMIT:
		file.close()
		return "bad"
	var raw := file.get_buffer(file.get_length())
	file.close()
	for code in raw:
		if code != 10 and (code < 32 or code > 126):
			return "bad"
	var record := raw.get_string_from_ascii()
	var text := record.substr(68)
	var version := record.left(3)
	if version not in ["L1 ","L2 "] or record.substr(3,65) != text.sha256_text() + "\n":
		return "bad"
	# The first local preview did not save weekly counts. Never invent them.
	var candidate := _new_advisor()
	var data := text.split(DIVIDER)
	if (version == "L1 " and data.size() != 1) or (version == "L2 " and data.size() != 2):
		return "bad"
	var trends: String = data[1] if version == "L2 " else candidate.export_trends()
	if not candidate.import_memory(data[0], trends, now):
		return "bad"
	advisor = candidate
	return "loaded"


func action(id: String) -> void:
	var now := Time.get_ticks_msec()
	match id:
		"0", "1", "2", "3":
			_begin(int(id), false, now)
		"manual":
			_begin(maxi(0, current), true, now)
		"studio":
			if hosted:
				switch_requested.emit()
		"language":
			chinese_ui = not chinese_ui
		"stop":
			_cut()
			notice = ""
			phase = "stopped"
		"save", "load", "clear":
			_cut()
			_update_frame(now)
			phase = "idle"
			current = -1
			latency_ms = -1
			if id == "save":
				notice = "saved" if _save() else "failed"
			elif id == "load":
				notice = _load(now)
			else:
				notice = "cleared" if advisor.clear_memory(now) else "failed"
			_notice_until = now + 3000
			_history()
	page.queue_redraw()


func _leave_buttons() -> void:
	_pressed = ""
	page.hover = ""
	mouse_default_cursor_shape = Control.CURSOR_ARROW


func _gui_input(event: InputEvent) -> void:
	if not event is InputEventMouse or sheet.scale.x <= 0:
		return
	var local: Vector2 = (event.position - sheet.position) / sheet.scale.x
	page.hover = "studio" if hosted and Page.TAB.has_point(local) else Page.hit(local)
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if page.hover else Control.CURSOR_ARROW
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_pressed = page.hover
		elif not _pressed.is_empty() and _pressed == page.hover:
			action(_pressed)
		if not event.pressed:
			_pressed = ""
		accept_event()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and not event.is_command_or_control_pressed() \
			and not event.alt_pressed and event.keycode in SHORTCUTS:
		action(SHORTCUTS[event.keycode])
		get_viewport().set_input_as_handled()
