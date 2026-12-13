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


func halt() -> int:
	revision += 1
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
	draw_set_transform(Vector2(0, -bob), 0, Vector2(_facing, 1))
	draw_colored_polygon(PackedVector2Array([Vector2(-6,-31), Vector2(4,-32), Vector2(9,-12), Vector2(-10,-12)]), Color("903f2d"))
	draw_line(Vector2(-5, -28), Vector2(4 - 5 * step, -19), ink, 4)
	draw_line(Vector2(4 - 5 * step, -19), Vector2(15 - 5 * step, -19), ink, 2)
	draw_circle(Vector2(14 - 5 * step, -13), 4, Color("ffd577"))
	draw_circle(Vector2(1,-36), 6, ink)
	draw_colored_polygon(PackedVector2Array([Vector2(-12,-37), Vector2(0,-45), Vector2(14,-37)]), Color("553e2a"))
	draw_line(Vector2(-10,-38), Vector2(12,-38), Color("e8b567"), 2)
