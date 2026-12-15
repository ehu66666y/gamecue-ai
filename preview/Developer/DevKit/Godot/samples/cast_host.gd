extends Node
## Assign two dedicated Node2D pivots at the base of the characters' index fingers.
## Dialogue owns the words, timing and permissions. This host writes only local rotation.

const Cast := preload("res://addons/gamecue_reader/story_cast.gd")

@export var ling_index: Node2D
@export var mei_index: Node2D
@export_range(-80, 80) var lift_degrees := -32.0
@export var world := "lantern_lane"
@export var save_slot := "counter"
var worker_directory := ""
var cast: Cast
var _fingers := {}
var _elapsed := 0.0
var _focused := true
var _suspended := false


class Finger:
	extends RefCounted
	var actor: Cast.Actor
	var pivot: Node2D
	var allowed := true
	var owned := false
	var neutral := 0.0
	var written := 0.0
	var sampled: RefCounted
	var frame := -1

	func restore() -> void:
		if owned and is_instance_valid(pivot) and pivot.rotation == written:
			pivot.rotation = neutral
		owned = false
		sampled = null

	func apply(weight: float, radians: float) -> bool:
		if weight <= 0.0:
			restore()
			return true
		if not is_finite(pivot.rotation) or (owned and pivot.rotation != written):
			restore()
			return false
		if not owned:
			neutral = pivot.rotation
		pivot.rotation = neutral + radians * weight
		written = pivot.rotation
		owned = true
		sampled = actor.handle
		frame = Engine.get_process_frames()
		pivot.queue_redraw()
		return true


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	cast = Cast.new()
	cast.start(worker_directory)
	bind_actor("ling", ling_index)
	bind_actor("mei", mei_index)


func bind_actor(speaker: String, pivot: Node2D, traits: Array = ["expressive"]) -> bool:
	if not is_instance_valid(pivot) or _fingers.has(speaker):
		return false
	for binding: Finger in _fingers.values():
		if binding.pivot == pivot:
			return false
	var finger := Finger.new()
	finger.actor = cast.add_actor(world, save_slot, speaker, traits)
	if finger.actor == null:
		return false
	finger.pivot = pivot
	pivot.draw.connect(_shown.bind(finger))
	_fingers[speaker] = finger
	return true


func actor(speaker: String) -> Cast.Actor:
	var finger: Finger = _fingers.get(speaker)
	return finger.actor if finger != null else null


func _playing() -> bool:
	return _focused and not _suspended and not get_tree().paused and Engine.time_scale > 0


func _can_act(finger: Finger) -> bool:
	return finger.allowed and _playing() and 0.0 < absf(lift_degrees) and absf(lift_degrees) <= 80.0 and \
		is_instance_valid(finger.pivot) and finger.pivot.is_visible_in_tree() and finger.pivot.modulate.a > 0.0


func speak(speaker: String, scene: String, plot: String, beat: String, tone: String,
		delivery: Array) -> RefCounted:
	var finger: Finger = _fingers.get(speaker)
	if finger == null:
		return null
	finger.restore()
	return cast.speak(finger.actor, int(_elapsed), speaker, scene, plot, beat, tone, delivery, _can_act(finger))


func end_line(speaker: String, handle: RefCounted) -> void:
	var finger: Finger = _fingers.get(speaker)
	if finger != null and cast.end_line(finger.actor, handle):
		finger.restore()


func interrupt(speaker: String) -> void:
	var finger: Finger = _fingers.get(speaker)
	if finger != null:
		cast.interrupt(finger.actor)
		finger.restore()


func set_allowed(speaker: String, allowed: bool) -> void:
	var finger: Finger = _fingers.get(speaker)
	if finger != null:
		finger.allowed = allowed
		if not allowed:
			interrupt(speaker)


func export_memory(speaker: String) -> String:
	interrupt(speaker)
	return cast.export_memory(actor(speaker), int(_elapsed))


func import_memory(speaker: String, snapshot: String) -> bool:
	interrupt(speaker)
	return cast.import_memory(actor(speaker), snapshot, int(_elapsed))


func clear_memory(speaker: String) -> bool:
	interrupt(speaker)
	return cast.clear_memory(actor(speaker), int(_elapsed))


func unbind_actor(speaker: String) -> void:
	var finger: Finger = _fingers.get(speaker)
	if finger == null:
		return
	finger.restore()
	if is_instance_valid(finger.pivot):
		finger.pivot.draw.disconnect(_shown.bind(finger))
	cast.remove_actor(finger.actor)
	_fingers.erase(speaker)


func _shown(finger: Finger) -> void:
	if finger.actor.status != "lifting" or not finger.owned or not _can_act(finger) or \
			finger.frame != Engine.get_process_frames() or finger.pivot.rotation != finger.written:
		return
	var point := finger.pivot.get_global_transform_with_canvas().origin
	if finger.pivot.get_viewport_rect().has_point(point) and finger.written != finger.neutral:
		cast.confirm_visible(finger.actor, finger.sampled, int(_elapsed), true)


func _process(delta: float) -> void:
	if _playing():
		_elapsed += delta * 1000.0
	for speaker: String in _fingers:
		var finger: Finger = _fingers[speaker]
		var weight := cast.tick(finger.actor, int(_elapsed), _can_act(finger))
		if not finger.apply(weight, deg_to_rad(lift_degrees)):
			cast.interrupt(finger.actor)


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_APPLICATION_FOCUS_OUT: _focused = false
		NOTIFICATION_APPLICATION_FOCUS_IN: _focused = true
		NOTIFICATION_APPLICATION_PAUSED: _suspended = true
		NOTIFICATION_APPLICATION_RESUMED: _suspended = false
		_: return
	if not _focused or _suspended:
		for speaker: String in _fingers:
			interrupt(speaker)


func _exit_tree() -> void:
	for speaker: String in _fingers.keys():
		unbind_actor(speaker)
	if cast != null:
		cast.close()
	request_ready()
