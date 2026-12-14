extends Node2D
## Teaching room. Only this host samples the scene or changes the two fruit bits.

const Room := preload("res://claims/claim_room.gd")
const Journal := preload("res://evidence/clue_journal.gd")
const Budget := preload("res://budget/observation_budget.gd")
const P := preload("res://addons/gamecue_ai/perception.gd")

const EYES := [Vector2.ZERO, Vector2(218, 302), Vector2(1062, 302)]
const FRUIT := [Vector2(548, 293), Vector2(719, 287)]
const PEOPLE := ["", "mei", "jun"]
const IDS := ["mandarin", "pear"]
const NAMES := ["橘子", "梨子"]
const BLIND_X := 878.0
const BLIND_WIDTH := 102.0
const MASK := 32
const SLIDE := 32
const TRAVEL := 240
const TICKET := 3600
const MEMORY := 1800

signal returning(actor: int, fruit: int, position: float, filled: bool)

var room: Room
var budget: Budget
var journals := []
var frames := [{}, {}, {}]
var checkpoint := {}
var tick := 0
var epoch := 0
var selected := 0
var picked := 0
var permitted := true
var raised := false
var chinese := false
var reason := "start"
var last_actor := 0
var last_fruit := 0
var winner := 0
var preview := 0
var writes := 0
var rays := 0
var blocked_rays := 0
var saved_at := -1
var progress: float:
	get: return clampf(float(tick - _start) / TRAVEL, 0.0, 1.0) if winner else 0.0
var blind_edge: float:
	get: return lerpf(414.0, 164.0, smoothstep(0.0, SLIDE, _blind_step))
var moving_blind: bool:
	get: return _blind_step != (SLIDE if raised else 0) or _sync

var _blind := StaticBody2D.new()
var _blind_step := 0
var _sync := true
var _sound := true
var _record := true
var _revision := 0
var _seq := [0, 0, 0]
var _last_pair := -1
var _shown := [{}, {}, {}]
var _serial := 0
var _deadline := 0
var _start := 0
var _pending := ""
var _pressed := 0


func _ready() -> void:
	_blind.name = "ReedScreen"
	_blind.collision_layer = MASK
	_blind.collision_mask = 0
	var blocker := CollisionShape2D.new()
	var slats := RectangleShape2D.new()
	slats.size = Vector2(BLIND_WIDTH, 300)
	blocker.shape = slats
	_blind.add_child(blocker)
	add_child(_blind)
	_open({})


func _exit_tree() -> void:
	if room:
		room.dispose()


func _open(save: Dictionary) -> bool:
	# The in-memory checkpoint belongs to the host. It contains no request, selected
	# target, permission, lease, running basket or preview. Load all actors together.
	var session := Journal.Session.new(1)
	var memories := [null, Journal.new(1, 1, 1, session), Journal.new(1, 2, 1, session)]
	if not save.is_empty():
		if save.size() != 5 or not save.get("tick") is int or not save.get("picked") is int \
				or save.picked < 0 or save.picked > 3 or not save.get("raised") is bool \
				or not memories[1].restore(save.get("mei"), save.tick) \
				or not memories[2].restore(save.get("jun"), save.tick):
			return false
		if memories[1].save(save.tick) != save.mei or memories[2].save(save.tick) != save.jun:
			return false
	if room:
		room.dispose()
	epoch += 1
	room = Room.new(epoch, 2, 2)
	budget = Budget.new(epoch, 2, 2, 2)
	journals = memories
	tick = save.get("tick", 0)
	picked = save.get("picked", 0)
	writes = (picked & 1) + (picked >> 1)
	selected = 1 if picked == 1 else 0
	raised = save.get("raised", false)
	_blind_step = SLIDE if raised else 0
	_blind.position = Vector2(BLIND_X, blind_edge - 150)
	_sync = true
	_sound = save.is_empty()
	_record = save.is_empty()
	_pending = ""
	_last_pair = -1
	_revision = 0
	_seq = [0, 0, 0]
	frames = [{}, {}, {}]
	_shown = [{}, {}, {}]
	winner = 0
	preview = 0
	saved_at = -1
	if save.is_empty():
		permitted = true
		checkpoint = {}
	reason = "start" if save.is_empty() else "restored"
	for actor in [1, 2]:
		if not room.register(actor, PEOPLE[actor], {"pick": ["pick", "采摘"]}, false, [], TICKET) \
				or not budget.bind(epoch, actor, 1, _revision):
			return false
	for index in 2:
		if not room.publish(IDS[index], 1, available(index), tick):
			return false
	return true


func _save() -> void:
	checkpoint = {"tick": tick, "picked": picked, "raised": raised,
		"mei": journals[1].save(tick), "jun": journals[2].save(tick)}


func available(index: int) -> bool:
	return (picked & (1 << index)) == 0


func sees(actor: int) -> bool:
	for item in frames[actor].get("items", []):
		if item.id == IDS[selected]:
			return true
	return false


func latest_clue(actor: int) -> Dictionary:
	var rows: Array = journals[actor].read(tick)
	return {} if rows.is_empty() else rows.back()


func can(action: String) -> bool:
	match action:
		"reset", "permit": return true
		"restore": return not checkpoint.is_empty()
		"stop": return preview != 0 or winner != 0
		"switch": return picked == 0
	if moving_blind:
		return false
	match action:
		"save", "blind": return true
		"share": return sees(1) and not raised and latest_clue(2).get("origin") != Journal.HINT
		"preview": return not preview and not winner and sees(1) and sees(2)
		"confirm": return preview != 0 and winner == 0
	return false


## One pending input. Withdrawal and world changes preempt a queued confirmation.
## The UI supplies the preview serial captured on button down.
func submit(action: String, stamp := 0) -> bool:
	if not can(action) or (action == "confirm" and stamp != preview):
		return false
	if not _pending.is_empty() and action not in ["stop", "restore", "reset", "permit", "switch", "blind"]:
		return false
	_pending = action
	_pressed = stamp
	return true


func _interrupt(why: String) -> void:
	var actor := winner
	var at := progress
	for peer in [1, 2]:
		room.interrupt(peer)
		budget.stop(epoch, peer, 1, _revision)
	_revision += 1
	for peer in [1, 2]:
		budget.bind(epoch, peer, 1, _revision)
	_last_pair = -1
	frames = [{}, {}, {}]
	_shown = [{}, {}, {}]
	preview = 0
	winner = 0
	reason = why
	if actor:
		returning.emit(actor, selected, at, false)


func _physics_process(_delta: float) -> void:
	var action := _pending
	_pending = ""
	if action == "restore" or action == "reset":
		_interrupt("restoring")
		if not _open(checkpoint if action == "restore" else {}):
			reason = "damaged"
		return
	tick += 1
	if not room.advance(tick):
		_interrupt("stale")
		return

	# Controls run before any possible settlement on the same physics step.
	match action:
		"stop": _interrupt("stopped")
		"permit":
			permitted = not permitted
			_interrupt("allowed" if permitted else "revoked")
			_record = permitted
		"switch":
			_interrupt("switched")
			selected = 1 - selected
			_record = true
		"blind":
			raised = not raised
			_interrupt("opened" if raised else "closed")
			_sound = not raised
			_record = true

	if _blind_step != (SLIDE if raised else 0):
		_blind_step += 1 if raised else -1
		_blind.position.y = blind_edge - 150
		_sync = true
		return
	# Wait for the physics server to see the last transform before the ray query.
	_sync = false
	if (preview and tick >= _deadline) or (winner and room.held != 1):
		_interrupt("expired")
	var refresh := _last_pair < 0 or tick - _last_pair >= 60 or progress >= 1.0 \
		or action in ["share", "preview", "confirm", "save"]
	if refresh:
		if not _observe_both(action in ["preview", "confirm"] or progress >= 1.0):
			_interrupt("stale")
			return
		if (preview or winner) and (not sees(1) or not sees(2)):
			_interrupt("stale")
			return
	if checkpoint.is_empty():
		_save()
	match action:
		"save":
			_save()
			saved_at = tick
		"share": _share()
		"preview": _preview_both()
		"confirm":
			if _pressed == preview and preview:
				_confirm_both()
	if winner and progress >= 1.0:
		_settle()


func _clear(actor: int, index: int) -> bool:
	var query := PhysicsRayQueryParameters2D.create(to_global(EYES[actor]), to_global(FRUIT[index]), MASK)
	rays += 1
	var visible := get_world_2d().direct_space_state.intersect_ray(query).is_empty()
	if not visible:
		blocked_rays += 1
	return visible


func _observe_both(urgent: bool) -> bool:
	for actor in [1, 2]:
		if budget.offer(epoch, actor, 1, _revision, 1, tick, tick + 2, 1, urgent) != "queued":
			return false
	var report := budget.step(tick, _sample)
	if report.dispatched != 2 or not frames[1].get("valid", false) or not frames[2].get("valid", false):
		return false
	if _record:
		for actor in [1, 2]:
			if sees(actor):
				journals[actor].observe(tick, MEMORY, Journal.SIGHT, Journal.EAST if actor == 1 else Journal.WEST, 1)
	if _sound and permitted and not raised and available(selected):
		journals[2].observe(tick, MEMORY, Journal.SOUND, Journal.WEST)
	_sound = false
	_record = false
	_last_pair = tick
	return true


func _sample(job: Budget.ObservationRequest) -> void:
	var actor := job.actor
	var allowed := []
	var pulses := []
	for index in 2:
		if not permitted or not available(index) or not _clear(actor, index):
			continue
		# The fixed lookout measures this distance. The basket moves, not the eyes.
		var eye: Vector2 = EYES[actor]
		var facing := Vector2.RIGHT if actor == 1 else Vector2.LEFT
		var row := {"id": IDS[index], "generation": 1, "label": IDS[index].capitalize(),
			"names": [IDS[index], NAMES[index]], "tags": ["fruit"], "verbs": ["pick"],
			"distance": eye.distance_to(FRUIT[index]), "alignment": eye.direction_to(FRUIT[index]).dot(facing)}
		allowed.append(row)
		pulses.append(P.sight(row, 100, "right" if actor == 1 else "left"))
	if actor == 2 and _sound and permitted and not raised and available(selected):
		pulses.append(P.sound("left", 45))
	_seq[actor] += 1
	frames[actor] = room.senses(actor).sample(PEOPLE[actor], epoch, _revision, tick, _seq[actor], pulses, allowed)


func _share() -> void:
	if not sees(1) or sees(2):
		return
	var direct := latest_clue(1)
	var seq: int = direct.get("sequence", 0)
	if not seq:
		seq = journals[1].observe(tick, MEMORY, Journal.SIGHT, Journal.EAST, 1)
	if journals[2].hear_from(journals[1], seq, tick):
		reason = "shared"


func _preview_both() -> void:
	if not sees(1) or not sees(2):
		_interrupt("stale")
		return
	var phrase: String = "采摘" + NAMES[selected] if chinese else "pick " + IDS[selected]
	for actor in [1, 2]:
		var display := room.commands(actor).ask(phrase, frames[actor])
		if not display.get("can_confirm", false) or display.get("target") != IDS[selected] \
				or display.get("verb") != "pick":
			_interrupt("stale")
			return
		_shown[actor] = display
	_serial += 1
	preview = _serial
	_deadline = tick + TICKET - TRAVEL - 2
	reason = "preview"


func _confirm_both() -> void:
	if not sees(1) or not sees(2):
		_interrupt("stale")
		return
	for actor in [1, 2]:
		if not room.offer(actor, _shown[actor], frames[actor], 1, TRAVEL + 2):
			_interrupt("stale")
			return
	if room.resolve(tick) != 1:
		_interrupt("stale")
		return
	for actor in [1, 2]:
		if room.confirm(actor, _shown[actor], frames[actor], _guard.bind(actor)):
			winner = actor
	if not winner or room.held != 1:
		_interrupt("stale")
		return
	preview = 0
	_start = tick
	reason = "moving"


func _guard(command: Dictionary, actor: int) -> String:
	if command.epoch != epoch or command.actor != PEOPLE[actor] or command.tick != tick \
			or command.verb != "pick" or command.target != IDS[selected] or command.generation != 1 \
			or command.token != _shown[actor].token or not available(selected) or not permitted \
			or not raised or moving_blind or not _clear(actor, selected):
		return "stale"
	if winner and (winner != actor or progress < 1.0):
		return "out_of_reach"
	return ""


func _apply(command: Dictionary) -> bool:
	if not winner or not _guard(command, winner).is_empty():
		return false
	picked |= 1 << selected
	writes += 1
	return not available(selected)


func _settle() -> void:
	if not room.settle(winner, _shown[winner], frames[winner], _guard.bind(winner), _apply):
		_interrupt("stale")
		return
	room.publish(IDS[selected], 1, false, tick)
	last_actor = winner
	last_fruit = selected
	winner = 0
	_interrupt("picked")
	returning.emit(last_actor, last_fruit, 1.0, true)
	if picked != 3:
		selected = 1 - selected
		_record = true
