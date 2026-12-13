extends CharacterBody2D
## Short, obstacle-free pier. Replace the straight segment with navigation on a real map.
signal interaction_requested(target: Node2D)


static func configure_matching(client: Node) -> void:
	# Calibrated for this destination list, separately from dialogue and item search.
	client.min_similarity = 0.55
	client.min_margin = 0.05

var actor_id := "lin"
var revision := 0
var max_speed := 132.0
var _target: Node2D
var _follow := false
var _pace := 0.0
var _stride := 0.0
var _facing := 1.0
var _motion := preload("res://addons/gamecue_ai/micro_motion.gd").new()
var _signals := {"gaze": 0.0, "nod": 0.0, "blink": 0.0, "shift": 0.0, "breath": 0.0}
var _sequence := 0
var _timeline := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
var _clips := preload("res://addons/gamecue_ai/motion_clips.gd").new()
var _clip_id := ""
var _clip_start := 0
var _styles := {}
var _blink_at := 0
var _breath_at := 0


func _ready() -> void:
	var library: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/edge/motion.json"))
	if not _motion.configure(actor_id, revision, library.intents):
		push_error("Invalid motion catalog")
	var patterns: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/edge/personality.json"))
	for style in patterns.styles:
		_styles[style.id] = style.rules
	if not _clips.load_pack(JSON.parse_string(FileAccess.get_file_as_string("res://data/edge/clips.json"))):
		push_error("Invalid demonstration curves")
	set_style("reserved")
	_blink_at = Time.get_ticks_msec() + 1800


func set_style(style_id: String) -> bool:
	var fresh := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
	if not _styles.has(style_id) or not fresh.configure(actor_id, revision, _styles[style_id]):
		return false
	_timeline = fresh
	_timeline.due.connect(_on_motion)
	return true


func react(event_id: String, tags: Array, for_revision: int) -> bool:
	if not is_visible_in_tree():
		return false
	var now := Time.get_ticks_msec()
	var accepted := _timeline.trigger(event_id, tags, for_revision, now)
	_timeline.tick(now)
	return accepted


func _on_motion(cue: Dictionary) -> void:
	if cue.actorId != actor_id or cue.revision != revision:
		return
	if _clips.duration_ms(cue.intentId) > 0:
		_clip_id = cue.intentId
		_clip_start = cue.issuedMs
	else:
		suggest_motion(cue.intentId, cue.revision, cue.issuedMs)


func suggest_motion(intent_id: String, for_revision: int, issued_ms: int) -> bool:
	if for_revision != revision or not is_visible_in_tree():
		return false
	_sequence += 1
	return _motion.try_offer({"actorId": actor_id, "revision": revision, "sequence": _sequence,
		"intentId": intent_id, "issuedMs": issued_ms}, Time.get_ticks_msec())


func _process(_delta: float) -> void:
	if not is_visible_in_tree():
		return
	var now := Time.get_ticks_msec()
	_timeline.tick(now)
	if now >= _breath_at:
		suggest_motion("inhale", revision, now)
		_breath_at = now + 2450
	if now >= _blink_at:
		suggest_motion("blink", revision, now)
		_blink_at = now + 2800 + int(now % 1600)
	_motion.sample_into(now, _signals)
	if not _clip_id.is_empty():
		var age := now - _clip_start
		if age > _clips.duration_ms(_clip_id):
			_clip_id = ""
		else:
			for name in _signals:
				var value: Variant = _clips.sample(_clip_id, name, age)
				if value != null:
					_signals[name] = maxf(0.0, value) if name == "blink" else value
	queue_redraw()


func halt() -> int:
	revision += 1
	_motion.reset(revision)
	_timeline.reset(revision)
	_clip_id = ""
	_motion.sample_into(Time.get_ticks_msec(), _signals)
	_sequence = 0
	_target = null
	velocity = Vector2.ZERO
	_stride = 0.0
	queue_redraw()
	return revision


func apply_decision(reply: Dictionary, targets: Dictionary) -> bool:
	if reply.get("requiresConfirmation", false):
		return false
	if not is_inside_tree() or reply.get("actorId") != actor_id or reply.get("revision") != revision:
		return false
	halt() # Consume this revision once, including interaction requests.
	var action: String = reply.action
	if action in ["idle", "stop"]:
		return true
	var target: Variant = targets.get(reply.targetId)
	if not is_instance_valid(target) or not target is Node2D or not target.is_inside_tree() or target.is_queued_for_deletion():
		return false
	if action in ["face", "interact"]:
		_facing = -1.0 if target.global_position.x < global_position.x else 1.0
		if action == "interact":
			interaction_requested.emit(target) # Recheck range and permissions in game code.
		return true
	if action not in ["walk", "run", "follow"] or not (reply.pace > 0 and reply.pace <= 1):
		return false
	_target = target
	react("guide.confirm", [], revision)
	_follow = action == "follow"
	_pace = reply.pace
	return true


func _exit_tree() -> void:
	halt()


func _physics_process(delta: float) -> void:
	if not is_instance_valid(_target) or not _target.is_inside_tree() or _target.is_queued_for_deletion():
		if velocity != Vector2.ZERO or is_instance_valid(_target):
			halt()
		return
	var offset := _target.global_position - global_position
	var distance := offset.length() - (24.0 if _follow else 0.0)
	if distance <= 0.5:
		if not _follow:
			halt()
		else:
			velocity = Vector2.ZERO
			_stride = 0.0
			queue_redraw()
		return
	velocity = offset.normalized() * minf(max_speed * _pace, distance / delta)
	_facing = -1.0 if velocity.x < 0 else 1.0
	move_and_slide()
	_stride += get_position_delta().length() * 0.23
	queue_redraw()


func _draw() -> void:
	var ink := Color("112e32")
	var step := sin(_stride)
	draw_set_transform(Vector2.ZERO, 0, Vector2(_facing, 1))
	for s in [-1, 1]:
		var foot := Vector2(6 * s * step, -maxf(0, s * cos(_stride) * 3) if velocity != Vector2.ZERO else 0)
		draw_line(Vector2(-1, -14), foot, ink, 4)
		draw_line(foot, foot + Vector2(4, 0), ink, 3)
	var bob := absf(step) * 2
	# Visual offsets layer over the stride. They never touch the body's position or velocity.
	var torso := Vector2(_signals.shift * 3.0, -bob - _signals.breath * 1.8)
	draw_set_transform(torso, 0, Vector2(_facing, 1))
	draw_colored_polygon(PackedVector2Array([Vector2(-6,-31), Vector2(4,-32), Vector2(9,-12), Vector2(-10,-12)]), Color("903f2d"))
	draw_line(Vector2(-5, -28), Vector2(4 - 5 * step, -19), ink, 4)
	draw_line(Vector2(4 - 5 * step, -19), Vector2(15 - 5 * step, -19), ink, 2)
	draw_circle(Vector2(14 - 5 * step, -13), 4, Color("ffd577"))
	var head := torso + Vector2(_signals.gaze * 2.4, _signals.nod * 3.0)
	draw_set_transform(head, _facing * _signals.nod * 0.08, Vector2(_facing, 1))
	draw_circle(Vector2(1,-36), 6, ink)
	var eye := Vector2(3.2 + _signals.gaze * 1.35 * _facing, -34.8)
	draw_line(eye, eye + Vector2(0, 1.7 * (1.0 - _signals.blink)), Color("ffc781"), 1.1)
	draw_colored_polygon(PackedVector2Array([Vector2(-12,-37), Vector2(0,-45), Vector2(14,-37)]), Color("553e2a"))
	draw_line(Vector2(-10,-38), Vector2(12,-38), Color("e8b567"), 2)
