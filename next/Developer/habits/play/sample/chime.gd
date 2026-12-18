extends Control
## The Third Chime. The host owns the story. Advice can only move Ling's hand or head.

const Retention := preload("res://addons/gamecue_reader/gesture_retention.gd")
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
const Art := preload("lantern_art.gd")
const Actor := preload("chime_actor.gd")
const Ledger := preload("chime_ledger.gd")
const Slot := preload("chime_slot.gd")
const SEAL := "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
const PAGE := Vector2(1440, 810)
const SPEECH_MS := 3750
const ACCENT_MS := 790
const EXPIRY_MS := 2400
# Motion inputs are emphasis, pace, fatigue, familiarity and energy, in that order.
const LINES := [
	{"plot":"lost_property", "beat":"explain", "tone":"emphatic",
	 "cue":["Count the rings", "数铃声"], "delivery":["Surprise", "惊讶"],
	 "line":["You shook it twice. I heard three rings.", "你只摇了两下，怎么响了三声？"],
	 "style":[0.89, 0.55, 0.14, 0.42, 0.85]},
	{"plot":"door", "beat":"listens_at_the_door", "tone":"intent",
	 "cue":["Listen at the door", "听门外"], "delivery":["Hushed", "屏息"],
	 "line":["Shh. That last one came from out in the rain.", "嘘，最后那声，是从门外头传来的。"],
	 "style":[0.15, 0.26, 0.28, 0.5, 0.2]},
	{"plot":"keep_hidden", "beat":"explains_the_signal_rule", "tone":"clear",
	 "cue":["Give the signal", "对暗号"], "delivery":["Whisper", "低声"],
	 "line":["Just one tap. Let her know we’re here.", "轻轻敲一下就好，让她知道咱们在这儿。"],
	 "style":[0.44, 0.3, 0.33, 0.73, 0.39]},
	{"plot":"reply", "beat":"acknowledges_the_reply", "tone":"relieved",
	 "cue":["Hear her answer", "等回音"], "delivery":["Relief", "释然"],
	 "line":["There. She remembers our signal.", "听见了吧？她还记得咱们的暗号。"],
	 "style":[0.64, 0.26, 0.23, 0.88, 0.58]},
	{"plot":"safe", "beat":"reminds_one_last_ring", "tone":"firm",
	 "cue":["At the latch", "握住门闩"], "delivery":["Soft", "轻声"],
	 "line":["One more ring and I’ll let her in.", "再响一声，我就替她开门。"],
	 "style":[0.57, 0.32, 0.24, 0.91, 0.58]}
]
const KEYS := {
	KEY_1:"0", KEY_2:"1", KEY_3:"2", KEY_4:"3", KEY_5:"4", KEY_SPACE:"next",
	KEY_ESCAPE:"stop", KEY_M:"language", KEY_S:"save", KEY_L:"load", KEY_R:"clear"
}

var slot := Slot.new(LINES)
var cues := slot.new_actor()
var worker := Worker.new()
var actor := Actor.new()
var sheet := Node2D.new()
var page := Ledger.new()
var chinese_ui := true
var live_story := false
var provider_error := ""
var current := -1
var revision := 0
var checkpoint := 0
var phase := "idle"
var notice := ""
var talking := false
var age_ms := 0
var peak := 0.0
var requests := 0
var accepted := ""
var _clock := 0.0
var _now := 0
var _started := 0
var _ticket: Retention.Advisor.Ticket
var _frame: Retention.Frame
var _drawn := -1
var _shown := -1
var _pressed := ""
var _desktop := false


# Explicit offline fixture on the worker thread. Do not touch the scene tree here.
static func _rehearsal(_instructions: String, prompt: String, count: int, _budget: int,
		should_stop: Callable) -> String:
	var data: Variant = JSON.parse_string(prompt)
	if count != 1 or not data is Dictionary or data.get("choices", []).size() != 1:
		return ""
	if should_stop.call():
		return ""
	return '{"choice":0}' if data.plot == "keep_hidden" else '{"choice":1}'


func _ready() -> void:
	add_child(sheet)
	sheet.add_child(Art.new())
	sheet.add_child(actor)
	page.scene = self
	sheet.add_child(page)
	resized.connect(_fit)
	mouse_exited.connect(_leave)
	actor.visibility_changed.connect(_visibility)
	actor.draw.connect(_draw_submitted)
	actor.shown.connect(_pose_submitted)
	_desktop = DisplayServer.get_name() != "headless"
	if _desktop:
		RenderingServer.frame_post_draw.connect(_presented)
	_fit()
	if not cues.is_ready():
		provider_error = "profile"
		return
	for arg in OS.get_cmdline_user_args():
		if arg == "--story" or arg.begins_with("--story="):
			live_story = true
			var directory := "" if arg == "--story" else arg.trim_prefix("--story=")
			if not worker.start(directory, SEAL):
				provider_error = "platform"
			return
	if not worker.start_provider(_rehearsal):
		provider_error = "provider"


func _exit_tree() -> void:
	if RenderingServer.frame_post_draw.is_connected(_presented):
		RenderingServer.frame_post_draw.disconnect(_presented)
	_cut()
	worker.close()
	page.scene = null


func _on_stage() -> bool:
	if not actor.is_visible_in_tree() or sheet.scale.x <= 0.0:
		return false
	if _desktop and get_window().mode == Window.MODE_MINIMIZED:
		return false
	var opacity := actor.modulate.a * actor.self_modulate.a * sheet.modulate.a * modulate.a
	var bounds := actor.get_global_transform_with_canvas() * Rect2(175, 53, 594, 537)
	return opacity > 0.05 and get_viewport_rect().encloses(bounds)


func _visibility() -> void:
	if talking and not _on_stage():
		action("stop")


func _cut() -> void:
	revision += 1
	cues.interrupt()
	_ticket = null
	_frame = null
	_shown = -1
	_drawn = -1
	actor.revision = revision
	actor.speaking = false
	actor.pose("", 0.0)
	talking = false
	age_ms = 0


func _begin(index: int) -> void:
	_cut()
	current = index
	peak = 0.0
	notice = ""
	accepted = ""
	_started = _now
	talking = true
	var line: Dictionary = LINES[current]
	actor.mood = ["excited", "quiet", "quiet", "calm", "calm"][current]
	# Speech starts immediately. The first frame is a preview until the accented word.
	_frame = Retention.Frame.new("ling", "shop", line.plot, line.beat, line.tone, revision,
		_on_stage(), false)
	_ticket = cues.begin(worker, _now, _frame, "", [], EXPIRY_MS)
	phase = cues.status
	if _ticket != null:
		requests += 1


func _sample(witnessed: bool) -> void:
	var v: Array = LINES[current].style
	var weight := cues.tick(_ticket, _now, _frame, v[0], v[1], v[2], v[3], v[4], 1, witnessed)
	actor.pose(cues.gesture, weight)
	peak = maxf(peak, weight)
	phase = cues.status
	if phase not in ["waiting", "prepared", "playing", "visible"]:
		_ticket = null


func _process(delta: float) -> void:
	_clock += delta
	_now = floori(_clock * 1000.0)
	actor.seconds = _clock
	if not worker.error.is_empty():
		provider_error = worker.error
	_visibility()
	if talking:
		age_ms = _now - _started
		if age_ms >= SPEECH_MS:
			if _ticket != null:
				phase = "finished" if phase == "visible" else "late"
			_cut()
		else:
			actor.speaking = age_ms >= 60 and age_ms < SPEECH_MS - 280
			_frame.speaking = age_ms >= ACCENT_MS and actor.speaking
			if _ticket != null and (not _desktop or phase in ["playing", "visible"]):
				_sample(false)
	actor.queue_redraw()
	page.queue_redraw()


# Draw submissions belong to a single line and sample. Wait for the rendered frame.
func _draw_submitted() -> void:
	if actor.revision == revision and talking:
		_drawn = _now


func _pose_submitted(line_revision: int, weight: float) -> void:
	if line_revision == revision and talking and weight > 0.024:
		_shown = _now


func _presented() -> void:
	if _ticket == null or _drawn != _now or not _on_stage() or _frame.revision != revision:
		return
	if phase in ["waiting", "prepared"]:
		# Resolve a zero only on the rendered speaking tick. New pulses start at zero.
		_sample(_frame.speaking and actor.speaking)
	elif phase == "playing" and _shown == _now and cues.confirm_visible(_ticket, _now, _frame):
		accepted = cues.gesture
		phase = "visible"


func _checkpoint(id: String) -> void:
	_cut()
	peak = 0.0
	accepted = ""
	phase = "idle"
	if id == "save":
		var number := slot.write_slot(cues, _now, current, checkpoint)
		if number > 0:
			checkpoint = number
		notice = "saved" if number > 0 else "failed"
	elif id == "load":
		var data := slot.read_slot(_now)
		if not data.is_empty():
			cues = data.owner
			current = data.line
			checkpoint = data.checkpoint
			notice = "loaded"
		else:
			notice = "bad" if FileAccess.file_exists(Slot.SLOT) else "empty"
	else:
		if cues.clear(_now):
			current = -1
			requests = 0
			notice = "cleared"
		else:
			notice = "failed"


func action(id: String) -> void:
	match id:
		"0", "1", "2", "3", "4":
			_begin(int(id))
		"next":
			_begin((current + 1) % LINES.size())
		"stop":
			_cut()
			notice = ""
			phase = "stopped"
		"save", "load", "clear":
			_checkpoint(id)
		"language":
			chinese_ui = not chinese_ui
	page.queue_redraw()


func _fit() -> void:
	var factor := minf(size.x / PAGE.x, size.y / PAGE.y)
	sheet.scale = Vector2.ONE * factor
	sheet.position = (size - PAGE * factor) * 0.5
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("211922"))


func _leave() -> void:
	_pressed = ""
	page.hover = ""
	mouse_default_cursor_shape = Control.CURSOR_ARROW


func _gui_input(event: InputEvent) -> void:
	if not event is InputEventMouse or sheet.scale.x <= 0:
		return
	page.hover = Ledger.target((event.position - sheet.position) / sheet.scale.x)
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if page.hover else Control.CURSOR_ARROW
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_pressed = page.hover
		else:
			if _pressed != "" and _pressed == page.hover:
				action(_pressed)
			_pressed = ""
		accept_event()


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and not event.is_command_or_control_pressed() \
			and not event.alt_pressed and event.keycode in KEYS:
		action(KEYS[event.keycode])
		get_viewport().set_input_as_handled()
