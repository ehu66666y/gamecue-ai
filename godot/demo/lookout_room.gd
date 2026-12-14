extends Node2D
## Rain shelter host. Commands enter on the UI thread, observations and effects
## run in the physics step. The cutaway can draw more than Mei is allowed to see.
const P := preload("res://addons/gamecue_ai/perception.gd")
const Sensor := preload("res://addons/gamecue_ai/perception_sensor_2d.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const ACTOR := "mei"
const TARGET := "shelter_umbrella"
const VERB := "open"
const TICKS := 10
const MEMORY := 80
const LIFETIME := 100
const DELAY := 24
const BLOCKERS := 1 << 9
const STOPS := [166, 238, 310, 382, 454]
const CLOSED := Vector2(547, 129)
const RAISED := Vector2(547, -94)
const PANEL := Vector2(78, 204)
const CHIME := Vector2(665, 71)
const RACK := Vector2(732, 151)
const BAG := Vector2(871, 176)

signal refreshed
signal chime

var eye := Sensor.new()
var screen := StaticBody2D.new()
var umbrella: Point
var bag: Point
var senses := P.new(ACTOR, 1, MEMORY, 2)
var ledger := Ledger.new()
var frame := {}
var heard := {}
var ticket := {}
var result := {}
var notice := ""
var epoch := 0
var revision := 0
var tick := 0
var sequence := 0
var stop := 2
var actor_x := float(STOPS[2])
var facing := 1
var raised := false
var permitted := true
var alternate := false
var opened := false
var applied := 0
var cone := PackedVector2Array()
var pulse_time := 0.0
var _commands := []
var _fraction := 0.0
var _started := false


func _ready() -> void:
	eye.sight_range = 600.0
	eye.hearing_range = 920.0
	eye.field_of_view = 25.0
	eye.occluders = BLOCKERS
	add_child(eye)
	var shape := CollisionShape2D.new()
	shape.shape = RectangleShape2D.new()
	shape.shape.size = PANEL
	screen.collision_layer = BLOCKERS
	screen.collision_mask = 0
	screen.add_child(shape)
	add_child(screen)
	bag = _point("private_bag", "Blue satchel", "bag", BAG)
	_reset()


func _point(id: String, label: String, tag: String, at: Vector2) -> Point:
	var point := Point.new()
	point.object_id = id
	point.description = label
	point.tags.assign([tag])
	point.names.assign([label])
	point.verbs.assign([VERB])
	point.position = at
	add_child(point)
	return point


func _replace() -> void:
	if is_instance_valid(umbrella):
		umbrella.queue_free()
	# Same public id, different placement. Point assigns its generation on entry.
	umbrella = _point(TARGET, "Red umbrella", "umbrella", RACK)
	opened = false


func _reset() -> void:
	epoch += 1
	if epoch > 1:
		senses.reset(epoch)
	ledger.reset(epoch)
	tick = 0
	sequence = 0
	revision = 1
	_fraction = 0.0
	stop = 2
	actor_x = STOPS[stop]
	facing = 1
	raised = false
	screen.position = CLOSED
	permitted = true
	alternate = false
	applied = 0
	_replace()
	_pose()
	ticket = {}
	frame = {}
	result = {}
	heard = {}
	notice = ""
	pulse_time = 0.0
	cone = PackedVector2Array()
	_started = false


func walking() -> bool:
	return actor_x != STOPS[stop]


func moving() -> bool:
	return walking() or screen.position != (RAISED if raised else CLOSED)


func _pose() -> void:
	eye.position = Vector2(actor_x + 15 * facing, 151)
	eye.rotation = 0.0 if facing == 1 else PI


func _permitted_points() -> Array:
	# The blue bag is a real, enabled smart point. It stays private even when
	# both items are in the cone. The host, not a language model, decides this.
	var allowed := []
	if permitted and not opened and is_instance_valid(umbrella) and umbrella.enabled \
			and not umbrella.is_queued_for_deletion() and umbrella.is_visible_in_tree() \
			and umbrella.object_id == TARGET and VERB in umbrella.verbs:
		allowed.append(umbrella)
	return allowed


func _scan(pulse := false) -> void:
	sequence += 1
	var sounds := [to_global(CHIME)] if pulse else []
	frame = eye.scan(senses, ACTOR, epoch, revision, tick, sequence, _permitted_points(), sounds)
	if pulse:
		# Hold a *labelled past event* for the HUD. Do not feed it back to scan.
		heard = P.for_signal(frame)
		pulse_time = 1.5
		chime.emit()


func current(proof: Dictionary) -> bool:
	return proof.get("valid", false) and senses.is_current(proof, ACTOR, epoch, revision, tick, sequence)


func can_preview() -> bool:
	return ticket.is_empty() and not moving() and current(frame) and frame.next == "preview" \
		and frame.items.size() == 1 and frame.items[0].id == TARGET and VERB in frame.items[0].verbs


func _preview() -> void:
	_scan()
	if not can_preview():
		return
	var observation := ledger.observe(ACTOR, tick, frame.items, [], LIFETIME)
	if observation.is_empty():
		return
	var proposal := ledger.propose(ACTOR, observation.token, tick, VERB, [frame.items[0].id])
	if proposal.get("state") != "preview":
		ledger.cancel(ACTOR, observation.token, tick)
		return
	ticket = {"token": proposal.token, "generation": proposal.generation, "epoch": epoch,
		"instance": umbrella.get_instance_id(), "position": umbrella.global_position,
		"revision": revision, "expires": observation.expires, "state": "preview"}
	notice = ""
	result = {}


func _invalid() -> String:
	if not current(frame) or ticket.epoch != epoch or tick >= ticket.expires:
		return "stale"
	if not permitted or ticket.revision != revision:
		return "permission"
	if not is_instance_valid(umbrella) or umbrella.generation != ticket.generation \
			or umbrella.get_instance_id() != ticket.instance:
		return "replaced"
	if moving() or umbrella.global_position != ticket.position or frame.next != "preview" or frame.items.size() != 1:
		return "lost"
	var item: Dictionary = frame.items[0]
	if item.id != TARGET or item.generation != ticket.generation or VERB not in item.verbs:
		return "lost"
	return ""


func _guard(command: Dictionary) -> String:
	if ticket.is_empty() or command.actor != ACTOR or command.token != ticket.token \
			or command.epoch != epoch or command.target != TARGET or command.verb != VERB \
			or command.generation != ticket.generation:
		return "stale"
	_scan() # Independent fresh rays at both confirm and settle.
	return _invalid()


func _apply(_command: Dictionary) -> bool:
	# Sole gameplay mutation. No await, input or model callback here.
	if opened:
		return false
	opened = true
	umbrella.enabled = false
	applied += 1
	return opened and not umbrella.enabled


func _finish(receipt: Dictionary, reason: String) -> void:
	result = receipt
	notice = reason
	ticket = {}


func _interrupt(reason: String) -> void:
	if ticket.is_empty():
		return
	var receipt: Dictionary
	if ticket.state == "running" and reason != "cancelled":
		receipt = ledger.fail(ACTOR, ticket.token, tick, reason)
	else:
		receipt = ledger.cancel(ACTOR, ticket.token, tick)
	_finish(receipt, reason)


func _confirm(token: String) -> void:
	if ticket.get("state") != "preview" or token != ticket.token:
		return
	var receipt := ledger.confirm(ACTOR, token, tick, _guard)
	if receipt.get("state") == "running":
		ticket.state = "running"
		ticket.due = tick + DELAY
	else:
		_finish(receipt, receipt.get("reason", "stale"))


func _settle() -> void:
	var receipt := ledger.settle(ACTOR, ticket.token, tick, _guard, _apply)
	_finish(receipt, receipt.get("reason", "stale"))
	if receipt.get("state") == "succeeded":
		revision += 1
		_scan()


func _expire() -> void:
	ledger.advance(tick)
	if not ticket.is_empty() and tick >= ticket.expires:
		_finish(ledger.receipt(ACTOR, ticket.token), "expired")


func _check_pending() -> void:
	if not ticket.is_empty():
		var reason := _invalid()
		if not reason.is_empty():
			_interrupt(reason)


func request(action: String, pressed_token := "") -> void:
	# Carry the token from button-down. Never switch a held press to a new offer.
	_commands.append([action, pressed_token])


func withdraw() -> void:
	# Losing focus or leaving the scene must also revoke unprocessed input.
	_commands.clear()
	_interrupt("cancelled")
	refreshed.emit()


func _execute(action: String, pressed_token: String) -> void:
	match action:
		"cancel":
			_interrupt("cancelled")
			return
		"preview":
			_preview()
			return
		"confirm":
			_confirm(pressed_token)
			return
		"listen":
			_scan(true)
			return
		"left", "right":
			stop = clampi(stop + (1 if action == "right" else -1), 0, STOPS.size() - 1)
		"turn":
			facing *= -1
			_pose()
		"screen":
			raised = not raised
		"swap":
			alternate = not alternate
			_replace()
		"permission":
			permitted = not permitted
			revision += 1
		"skip":
			tick += LIFETIME
			_expire()
		_:
			return
	_scan()
	_check_pending()


func _trace_cone() -> void:
	# Ray fan for the player's cutaway only. The sensor decides what Mei sees.
	cone = PackedVector2Array([eye.position])
	for i in 33:
		var angle := eye.rotation + deg_to_rad(eye.field_of_view * (i / 32.0 - 0.5))
		var end := eye.global_position + Vector2.from_angle(angle) * eye.sight_range
		var query := PhysicsRayQueryParameters2D.create(eye.global_position, end, BLOCKERS)
		var hit := get_world_2d().direct_space_state.intersect_ray(query)
		cone.append(to_local(hit.get("position", end)))


func _physics_process(delta: float) -> void:
	var changed := false
	var dirty := moving() or not _started
	pulse_time = maxf(0.0, pulse_time - delta)
	_fraction += delta * TICKS
	if _fraction >= 1.0:
		var steps := floori(_fraction)
		_fraction -= steps
		tick += steps
		_expire()
		changed = true
	if dirty:
		actor_x = move_toward(actor_x, STOPS[stop], delta * 230.0)
		screen.position = screen.position.move_toward(RAISED if raised else CLOSED, delta * 456.0)
		_pose()
	if changed or dirty:
		_scan(not _started)
		_started = true
		_check_pending()
	var events := _commands
	_commands = []
	for event in events:
		if event[0] == "reset":
			_reset()
			refreshed.emit()
			return
		_execute(event[0], event[1])
	if dirty or not events.is_empty():
		_trace_cone()
		changed = true
	# Input, especially Esc, wins even on the last tick before the effect.
	if ticket.get("state") == "running" and tick >= ticket.due:
		_settle()
		changed = true
	if changed:
		refreshed.emit()
