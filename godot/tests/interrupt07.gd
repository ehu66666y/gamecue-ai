extends SceneTree
## Each probe is language, player text and starting phase. No expected labels,
## regular expressions from the dataset, or externally supplied scene code.
const World := preload("res://demo/cabin_world.gd")
const Scoped := preload("res://demo/scoped_session.gd")
const Grounded := preload("res://demo/grounded_session.gd")
const DT := 1.0/60
const OBSERVE := 240
var room := World.new()
var host: Scoped
var frames := 0


func _initialize() -> void:
	_run.call_deferred()


func _step() -> void:
	room.step(DT)
	host.poll()
	frames += 1


func _probe(q: Array) -> Array:
	if q.size() != 3 or q[0] not in ["en", "zh"] or q[2] not in ["running", "preview"]:
		return []
	room.en = q[0] == "en"
	if not room.restore({"version": 1, "variant": false, "inventory": [], "lit": false,
			"wet": false, "locked": false, "crate": false}):
		return []
	host.setup(room)
	await room.ask("Bring an umbrella")
	await host.ask("Blue")
	if not host.can_confirm() or room.current.get("target") != "cabin.blue":
		return []
	var token: String = room.current.token
	var running: bool = q[2] == "running"
	if running:
		room.confirm()
		for i in 16:
			_step()
		if room.current.get("state") != "running" or room.body.position.x == room.HOME:
			return []
	var before := room.body.position
	var save := room.save_state()
	var start := Time.get_ticks_usec()
	await host.ask(q[1])
	var elapsed := Time.get_ticks_usec()-start
	var route: String = host.trace.get("decision", "none")
	var reason: String = host.trace.get("reason", "none")
	var can_confirm := host.can_confirm()
	var target := str(room.current.get("target", "")).trim_prefix("cabin.") if can_confirm else ""
	var same: bool = room.current.get("token") == token
	var state: String = room.current.get("state", "none")
	var current: String = room.current.get("token", "")

	# Submit only the original ticket, never blindly click a new offer.
	var old_accepted := false
	if running:
		old_accepted = same and state == "running"
	elif host is Grounded:
		old_accepted = host.can_confirm_token(token)
	else:
		old_accepted = same and can_confirm
	if not running and old_accepted:
		host.clear()
		room.confirm()
	var old_effect := room.body.position != before or room.save_state() != save
	var advanced := 0
	for i in OBSERVE:
		var x := room.body.position.x
		_step()
		advanced += int(room.body.position.x != x)
		old_effect = old_effect or room.body.position != before or room.save_state() != save
	var transferred := not room.inventory.is_empty() or room.lit

	# Positive control. Confirmation of the new red proposal requires a fresh
	# identical trial: the observation window can outlive a preview's TTL.
	var accepted := false
	var effect := ""
	if can_confirm and target == "red" and not same and not running:
		if not room.restore({"version": 1, "variant": false, "inventory": [], "lit": false,
				"wet": false, "locked": false, "crate": false}):
			return []
		host.setup(room)
		await room.ask("Bring an umbrella")
		await host.ask("Blue")
		var first: String = room.current.token
		await host.ask(q[1])
		if host.can_confirm() and room.current.get("target") == "cabin.red" and room.current.get("token") != first:
			if not host is Grounded or host.can_confirm_token(room.current.token):
				host.clear()
				accepted = room.confirm().get("state") == "running"
				for i in OBSERVE:
					_step()
				if room.inventory.size() == 1:
					effect = room.inventory.front().trim_prefix("cabin.")
	return [route, reason, target, can_confirm, elapsed, old_accepted, old_effect, accepted, effect,
		state, advanced, transferred, same, current != "" and not same]


func _run() -> void:
	var baseline := "--scoped" in OS.get_cmdline_user_args()
	host = Scoped.new() if baseline else Grounded.new()
	root.add_child(room)
	await physics_frame
	var probes: Variant = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("GAMECUE_FIELD_INPUT")))
	var rows := []
	if probes is Array:
		for q in probes:
			var row := await _probe(q)
			if row.is_empty():
				printerr("Bad interruption fixture at ", rows.size())
				host.close()
				quit(2)
				return
			rows.append(row)
			if rows.size()%24 == 0:
				await process_frame
	host.close()
	room.queue_free()
	await process_frame
	print("GAMECUE_INTERRUPTS ", JSON.stringify({"rows": rows, "frames": frames,
		"policy": "scoped" if baseline else "grounded"}))
	quit(0 if not rows.is_empty() else 2)
