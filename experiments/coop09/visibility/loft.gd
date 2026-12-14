extends Node3D
## Host-only packing loft. The Python auditor knows the fixture, never the live receipts.

const Room := preload("res://claims/claim_room.gd")
const P := preload("res://addons/gamecue_ai/perception.gd")
const SCREENS := 32
const GLASS := 64
const BATCH := 8
const TTL := 128
const FRUIT := ["apple", "pear"]
const CASES := ["sort", "tie", "rotate", "screened", "private", "decline", "close_early",
	"close_late", "stop", "shift", "mirror", "replace", "revoke", "sweep", "reopen"]
enum { PREVIEW, CONSENT, SETTLEMENT }

var room: Room
var actors: Array[Dictionary] = []
var bins: Array[Dictionary] = []
var out: FileAccess
var tick := 0
var trial := 0
var phase := PREVIEW
var first := -1
var failed := false


func _require(ok: bool, what: String) -> void:
	if not ok and not failed:
		failed = true
		printerr("FAIL tick %d, %s phase %d: %s" % [tick, CASES[trial], phase, what])
		get_tree().quit(2)


func _box(at: Vector3, size: Vector3, layer: int) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.position = at
	body.collision_layer = layer
	body.collision_mask = 0
	var shape := BoxShape3D.new()
	shape.size = size
	var child := CollisionShape3D.new()
	child.shape = shape
	body.add_child(child)
	add_child(body)
	return body


func _ready() -> void:
	_require(get_world_3d().direct_space_state.get_class() == "GodotPhysicsDirectSpaceState3D",
		"unexpected 3D physics backend")
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or int(args[0]) not in [8, 64, 256]:
		_require(false, "need population and trace path")
		return
	var count := int(args[0])
	out = FileAccess.open(args[1], FileAccess.WRITE)
	_require(out != null, "trace")
	room = Room.new(1, count, count)
	for i in count:
		var bay := i >> 1
		var side := i % 2
		var center := Vector3(12 * (bay % 16), 2, 10 * (bay >> 4))
		var eye := Marker3D.new()
		eye.position = center + Vector3(8 * side - 4, 0, 0)
		add_child(eye)
		# Both target rays cross this pane. A query on all layers would see nothing.
		_box(eye.position.lerp(center, 0.25), Vector3(0.125, 3, 3), GLASS)
		var shutter := _box(center, Vector3(0.25, 0.75, 0.75), SCREENS)
		var actor_id := "packer%d" % i
		_require(room.register(i + 1, actor_id, {"pick": ["pick"]}, false, [], TTL), "register")
		actors.append({"seat": i + 1, "id": actor_id, "eye": eye, "shutter": shutter,
			"pair": i - side, "side": side, "slot": i, "view": {}, "shown": {}})
		# Vertical stacks, lateral racks and diagonal racks exercise both transverse axes.
		var rack := Vector3(0, 0 if bay % 3 == 1 else 1, 0 if bay % 3 == 0 else 2)
		bins.append({"id": "bay%d_%s" % [bay, FRUIT[side]], "kind": FRUIT[side],
			"home": center + rack * (side * 2 - 1), "gen": 0, "node": null})


func _restock(bin: Dictionary) -> void:
	if bin.node != null:
		bin.node.free()
	var crate := Marker3D.new()
	crate.position = bin.home
	crate.set_meta("packed_by", 0)
	add_child(crate)
	bin.node = crate
	bin.gen += 1
	_require(room.publish(bin.id, bin.gen, true, tick), "publish")


func _prepare() -> void:
	# Geometry changes and reads use different physics steps.
	var test: String = CASES[trial]
	for bin in bins:
		if phase == PREVIEW or (phase == SETTLEMENT and test == "replace"):
			_restock(bin)
			if test == "mirror" and bin.home.y == 2.0:
				bin.node.position.y += -0.5 if bin.kind == "apple" else 0.5
		elif phase == SETTLEMENT and test == "shift":
			bin.node.position += Vector3(0, 0.25, 0.25)
		elif phase == SETTLEMENT and test == "mirror":
			# Equal distance, forward alignment and horizontal offset. The public
			# row cannot tell these two heights apart. The host knows the position.
			bin.node.position.y = 4.0 - bin.node.position.y
	for a in actors:
		if phase == PREVIEW:
			a.slot = a.pair if test in ["tie", "rotate"] else a.pair + a.side
			a.shown = {}
			a.can_read_target = test != "private"
			a.can_pack = true
			a.writes = 0
		var eye: Vector3 = a.eye.position
		var at := Vector3(eye.x + 2 - 4 * a.side, 4, eye.z)
		if test == "sort":
			at = eye.lerp(bins[a.slot ^ 1].home, 0.5)
		elif test == "screened" or (test == "close_early" and phase >= CONSENT) or \
				(test == "close_late" and phase == SETTLEMENT):
			at = eye.lerp(bins[a.slot].home, 0.5)
		elif test == "sweep":
			at.y = 2.0 + ((3 * a.seat + 2 * phase) % 11 - 5) * 0.25
			at.z += ((5 * a.seat + 4 * phase) % 9 - 4) * 0.25
		a.shutter.position = at
		if phase == SETTLEMENT and test == "stop":
			room.interrupt(a.seat)
	if phase == SETTLEMENT and test in ["stop", "replace"]:
		_require(room.held == 0, "lease retained")


func _clear(a: Dictionary, slot: int) -> bool:
	var ray := PhysicsRayQueryParameters3D.create(a.eye.global_position,
		bins[slot].node.global_position, SCREENS)
	ray.hit_from_inside = true
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	_require(hit.is_empty() or hit.collider == a.shutter, "unexpected collider")
	a.rays += "c" if hit.is_empty() else "b"
	return hit.is_empty()


func _look(a: Dictionary) -> void:
	a.rays = ""
	a.live = []
	a.seen = []
	for slot in range(a.pair, a.pair + 2):
		if not a.can_read_target and slot == a.slot:
			a.rays += "-"
			continue
		if not _clear(a, slot):
			continue
		var bin: Dictionary = bins[slot]
		var delta: Vector3 = bin.node.global_position - a.eye.global_position
		var row := {"id": bin.id, "generation": bin.gen, "label": bin.kind, "names": [bin.kind],
			"tags": ["fruit"], "verbs": ["pick"], "distance": delta.length(),
			"alignment": absf(delta.normalized().x), "horizontal": delta.z}
		a.live.append(row)
		a.seen.append(P.sight(row, 100, "front"))


func _sample(a: Dictionary, peer: Dictionary) -> void:
	# Negative control. Deliberately misroute a real sighting from the opposite eye.
	# The receiving live list stays private. Sound carries no object identifier.
	a.injected = CASES[trial] in ["screened", "private"]
	if a.injected:
		_require(peer.live.size() == 1 and peer.live[0].id == bins[a.slot].id, "wrong peer sight")
		a.seen.append(P.sight(peer.live[0], 100, "front"))
		a.seen.append(P.sound("front", 45))
	a.view = room.senses(a.seat).sample(a.id, 1, 0, tick, tick, a.seen, a.live)
	var v: Dictionary = a.view
	_require(v.get("valid") == true and v.actor == a.id and v.tick == tick and v.epoch == 1, "frame")
	_require(v.cues == ([P.sound("front", 45)] if a.injected else []), "signal leaked an ID")
	a.mask = 0
	for row in v.items:
		var slot: int = a.pair if row.id == bins[a.pair].id else a.pair + 1
		var bin: Dictionary = bins[slot]
		_require(row.id == bin.id and row.generation == bin.gen and row.label == bin.kind, "foreign row")
		a.mask |= 1 << (slot % 2)
	_require(v.items.size() == a.live.size() and v.items.size() == (a.mask & 1) + (a.mask >> 1), "rows")


func _ask(a: Dictionary, peer: Dictionary) -> void:
	var text: String = "pick " + bins[a.slot].kind
	var input := room.commands(a.seat)
	var foreign := input.ask(text, peer.view)
	_require(foreign.get("reason") == "invalid_frame" and not foreign.can_confirm and \
			foreign.target.is_empty() and foreign.token.is_empty(), "borrowed frame")
	a.swaps += 1
	a.shown = input.ask(text, a.view)
	if a.shown.can_confirm:
		_require(a.shown.route == "preview" and a.shown.target == bins[a.slot].id and \
			a.shown.verb == "pick" and not a.shown.token.is_empty(), "misdirected preview")
		a.gen = bins[a.slot].gen
		a.origin = bins[a.slot].node.global_position
	else:
		_require(a.shown.target.is_empty() and a.shown.token.is_empty(), "concealed target")


func _offer(a: Dictionary, peer: Dictionary) -> void:
	if not a.shown.can_confirm or CASES[trial] == "decline":
		return
	if peer.shown.can_confirm:
		_require(not room.offer(a.seat, peer.shown, a.view), "borrowed consent")
		_require(not room.offer(a.seat, a.shown, peer.view), "borrowed observation")
		a.swaps += 2
	a.offered = room.offer(a.seat, a.shown, a.view, 1, TTL)


func _guard(cmd: Dictionary, a: Dictionary) -> String:
	var bin: Dictionary = bins[a.slot]
	_require(cmd.actor == a.id and cmd.target == bin.id and cmd.generation == a.gen and \
			cmd.epoch == 1 and cmd.tick == tick and cmd.verb == "pick" and \
			cmd.token == a.shown.token and a.guard == "-", "guard binding")
	if not a.can_read_target or not a.can_pack:
		a.guard = "denied"
	elif bin.gen != a.gen or bin.node.global_position != a.origin or \
			bin.node.get_meta("packed_by") != 0 or not _clear(a, a.slot):
		a.guard = "stale"
	else:
		a.guard = "ok"
	return "" if a.guard == "ok" else a.guard


func _pack(cmd: Dictionary, a: Dictionary) -> bool:
	# The sole game write. This synchronous host callback consumes the marked bin once.
	a.writes += 1
	var bin: Dictionary = bins[a.slot]
	if a.guard != "ok" or not a.can_read_target or not a.can_pack or cmd.actor != a.id or cmd.target != bin.id or \
			cmd.generation != bin.gen or cmd.token != a.shown.token or bin.node.get_meta("packed_by"):
		return false
	bin.node.set_meta("packed_by", a.seat)
	return bin.node.get_meta("packed_by") == a.seat


func _settle(a: Dictionary, peer: Dictionary) -> void:
	if CASES[trial] == "revoke":
		# Change the write permission after sampling, without changing the read permission.
		a.can_pack = false
	var guard := _guard.bind(a)
	var effect := _pack.bind(a)
	if a.shown.can_confirm and peer.shown.can_confirm:
		_require(not room.settle(a.seat, peer.shown, a.view, guard, effect), "foreign settlement")
		a.swaps += 1
	a.settled = room.settle(a.seat, a.shown, a.view, guard, effect)
	_require(not room.settle(a.seat, a.shown, a.view, guard, effect), "replayed settlement")
	_require(a.writes == int(a.settled), "callback count")
	_require((bins[a.slot].node.get_meta("packed_by") == a.seat) == a.settled, "wrong owner")


func _batch() -> void:
	var group := range(first, first + BATCH)
	for i in group:
		_look(actors[i])
	for i in group:
		var a := actors[i]
		a.guard = "-"
		a.swaps = 0
		a.offered = false
		a.started = false
		a.settled = false
		_sample(a, actors[i ^ 1])
	var awards := 0
	if phase == CONSENT:
		for i in group:
			_offer(actors[i], actors[i ^ 1])
		awards = room.resolve(tick)
		_require(awards >= 0, "round")
	var rays := 0
	for i in group:
		var a := actors[i]
		match phase:
			PREVIEW: _ask(a, actors[i ^ 1])
			CONSENT: a.started = room.confirm(a.seat, a.shown, a.view, _guard.bind(a))
			SETTLEMENT: _settle(a, actors[i ^ 1])
	# Read back both sides of a contested bin after the whole group has settled.
	for i in group:
		var a := actors[i]
		rays += a.rays.replace("-", "").length()
		out.store_line("%d %s %d %d %d %d %s %d %d %d %d %d %d %s %d %d %d %d" % [
			tick, CASES[trial], phase, a.seat, a.slot, bins[a.slot].gen, a.rays, a.mask,
			int(a.injected), int(a.shown.can_confirm), int(a.offered), int(a.started), int(a.settled),
			a.guard, a.writes, a.swaps, awards, bins[a.slot].node.get_meta("packed_by")])
	_require(rays <= 3 * BATCH, "ray budget")
	out.store_line("held %d %d %d" % [tick, room.held, rays])


func _physics_process(_delta: float) -> void:
	if failed or trial >= CASES.size():
		return
	tick += 1
	_require(room.advance(tick), "clock")
	if first < 0:
		_prepare()
		first = 0
		return
	_batch()
	first += BATCH
	if first != actors.size():
		return
	first = -1
	phase += 1
	if phase <= SETTLEMENT:
		return
	_require(room.held == 0, "lease after settlement")
	if failed:
		return
	phase = PREVIEW
	trial += 1
	if trial == CASES.size():
		out.close()
		room.dispose()
		print("LOFT_OK ", actors.size(), " ", tick)
		get_tree().quit()
