extends SceneTree
## Godot 4.8 --headless --script res://tests/live_commands.gd
const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const VERBS := {"scan": ["scan", "扫描"], "paint": ["paint", "涂色"]}
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", reason)


func _room(actor := "bot") -> Dictionary:
	return {"actor": actor, "revision": 1, "items": [
		{"id": "item.1", "generation": 2, "label": "Mint box", "names": ["mint", "薄荷箱"],
			"verbs": ["scan"], "tags": [], "distance": 2, "alignment": 0, "player_distance": 4, "horizontal": -2},
		{"id": "item.2", "generation": 1, "label": "Amber box", "names": ["amber", "琥珀箱"],
			"verbs": ["paint"], "tags": [], "distance": 5, "alignment": 0}]}


func _allow(_command: Dictionary) -> String:
	return ""


func _unexpected(_command: Dictionary) -> bool:
	_check(false, "an unauthorized effect ran")
	return false


func _delivery() -> void:
	var schema := VERBS.duplicate(true)
	var commands := Commands.new()
	var room := _room()
	_check(not commands.ask("scan mint", room, 0).can_confirm, "no configuration")
	_check(commands.configure(schema), "configuration")
	schema.scan[0] = ""
	schema.clear()
	var first := commands.ask("scan mint", room, 0)
	_check(first.can_confirm and first.route == "preview" and first.verb == "scan" and
		first.target == "item.1" and first.token != "", "custom schema and ID")
	_check(not commands.settle(first.token, room, 0, _allow, _unexpected), "no early settlement")
	var next := commands.ask("paint amber", room, 1)
	var token: String = next.token
	_check(next.can_confirm and next.verb == "paint" and next.target == "item.2" and
		token != first.token and not commands.confirm(first.token, room, 1, _allow), "stale press")
	next.target = "item.1"
	commands.current().token = first.token
	_check(commands.current().target == "item.2" and commands.current().token == token, "defensive copies")
	var states := []
	var verify := func(command: Dictionary) -> String:
		_check(command.token == token and command.actor == "bot" and command.verb == "paint" and
			command.target == "item.2" and command.generation == 1, "host event")
		states.append(command.state)
		command.target = "item.1"
		return ""
	var deliver := func(command: Dictionary) -> bool:
		states.append("effect")
		return command.target == "item.2"
	room.items.reverse()
	_check(commands.confirm(token, room, 2, verify) and not commands.confirm(token, room, 2, verify),
		"same room in different order, single-use confirmation")
	_check(commands.settle(token, room, 3, verify, deliver) and
		not commands.settle(token, room, 3, verify, _unexpected), "verified exactly once")
	_check(states == ["preview", "running", "effect"] and commands.current().route == "succeeded", "guard order")
	var running := commands.ask("扫描薄荷箱", room, 4)
	_check(commands.confirm(running.token, room, 4, _allow), "localized command")
	var stop := commands.ask("stop", room, 5)
	_check(stop.route == "cancel" and not stop.can_confirm and stop.token == "" and
		not commands.settle(running.token, room, 5, _allow, _unexpected), "running cancellation")
	_check(not commands.ask("scan mint", room, 6, "unknown").can_confirm, "undeclared offer")
	room = _room()
	room.items[0].verbs = ["paint"]
	_check(not commands.ask("scan mint", room, 6).can_confirm, "missing item grant")


func _lifetime() -> void:
	var commands := Commands.new()
	_check(commands.configure(VERBS, [], 3), "three tick lifetime")
	var room := _room()
	for key in ["actor", "revision", "generation", "verbs", "distance", "player_distance", "horizontal", "names"]:
		var changed := _room()
		var token: String = commands.ask("scan mint", changed, 0).token
		match key:
			"actor": changed.actor = "second"
			"revision": changed.revision += 1
			"verbs": changed.items[0].verbs = ["paint"]
			"names": changed.items[0].names.clear()
			_: changed.items[0][key] += 1
		_check(token != "" and not commands.confirm(token, changed, 0, _allow) and
			not commands.confirm(token, room, 0, _allow), "changed before confirmation: " + key)
		token = commands.ask("scan mint", room, 0).token
		_check(commands.confirm(token, room, 0, _allow) and
			not commands.settle(token, changed, 0, _allow, _unexpected) and
			not commands.settle(token, room, 0, _allow, _unexpected), "changed before effect: " + key)
	var preview := commands.ask("scan mint", room, 0)
	_check(not commands.confirm(preview.token, room, 3, _allow), "expired preview")
	preview = commands.ask("scan mint", room, 3)
	_check(commands.confirm(preview.token, room, 5, _allow) and
		not commands.settle(preview.token, room, 6, _allow, _unexpected), "expired running action")
	preview = commands.ask("scan mint", room, 7)
	_check(not commands.confirm(preview.token, room, 6, _allow) and
		not commands.confirm(preview.token, room, 7, _allow), "rollback retained authority")
	preview = commands.ask("scan mint", room, 8)
	_check(not commands.ask("", room, 8).can_confirm and
		not commands.confirm(preview.token, room, 8, _allow), "empty replacement")
	_check(not commands.ask("scan mint", room, 0x7fffffffffffffff).can_confirm, "expiry overflow")


func _validation() -> void:
	var commands := Commands.new()
	commands.configure(VERBS)
	# Compare the fast label/alias path with the full ledger validator.
	for sample in ["", "  ", "X", "   y ", "桥头", "前院 🍏", "🚩".repeat(33), "\n", "a\tb", "a\u202eb", "<tag>", "```", "a".repeat(65)]:
		var draft := _room().items[0] as Dictionary
		draft.names = [sample]
		_check(Commands._valid(draft) == Ledger._valid(draft), "validation parity")
	for field in ["names", "verbs", "tags"]:
		var partial := _room()
		var raw: Dictionary = partial.items[1]
		raw.make_read_only()
		var pending_token: String = commands.ask("scan mint", partial, 0).token
		raw[field].append("different")
		_check(not pending_token.is_empty() and not commands.confirm(pending_token, partial, 0, _allow),
			"frozen dictionary with mutable " + field)
	var stable := _room()
	for item: Dictionary in stable.items:
		item.names.make_read_only()
		item.verbs.make_read_only()
		item.tags.make_read_only()
		item.make_read_only()
	var stable_token: String = commands.ask("scan mint", stable, 0).token
	stable.items.reverse()
	_check(commands.confirm(stable_token, stable, 0, _allow), "permuted immutable records")
	stable.items[0] = stable.items[1]
	_check(not commands.settle(stable_token, stable, 0, _allow, _unexpected), "immutable record replaced by duplicate")
	for field in ["player_distance", "horizontal", "distance", "alignment"]:
		for bad in [NAN, INF, -INF, true, "1"]:
			var invalid := _room()
			invalid.items[0][field] = bad
			_check(not commands.ask("scan mint", invalid, 0).can_confirm, "invalid " + field)
	var room := _room()
	room.items[0].player_distance = -1
	_check(not commands.ask("scan mint", room, 0).can_confirm, "negative player distance")
	room = _room()
	room.items.append(room.items[0])
	_check(not commands.ask("scan mint", room, 0).can_confirm, "duplicate ID")
	room = _room()
	room.items[0].generation = 9007199254740993
	var pending := commands.ask("scan mint", room, 0)
	room.items[0].generation -= 1
	_check(pending.can_confirm and not commands.confirm(pending.token, room, 0, _allow), "large integer identity")
	room = _room()
	pending = commands.ask("scan mint", room, 0)
	room.revision = 1.0
	_check(not commands.confirm(pending.token, room, 0, _allow), "coerced revision")
	room = _room()
	pending = commands.ask("scan mint", room, 0)
	_check(not commands.configure(VERBS, [], 0) and not commands.confirm(pending.token, room, 0, _allow),
		"failed configuration revokes old preview")
	commands.configure(VERBS)
	var fresh := commands.ask("scan mint", room, 0)
	_check(fresh.can_confirm and fresh.token != pending.token, "fresh private ledger")


func _prepared_rows() -> void:
	var commands := Commands.new()
	_check(commands.configure(VERBS), "prepared session")
	var room := _room()
	room.items[1].generation = 9007199254740993
	room.items[1].search = "Amber"
	for row: Dictionary in room.items:
		for field in ["names", "verbs", "tags"]:
			row[field].make_read_only()
		row.make_read_only()
	_check(commands.prepare(room.items), "registered immutable public descriptions")
	var info: Dictionary = commands._prepared["item.1"]
	_check(commands._prepared.is_read_only() and info.is_read_only() and info.size() == 4 and
		info.has_all(["generation", "label", "search", "names"]), "no cached permissions or measurements")
	var token: String = commands.ask("scan mint", room, 0).token
	_check(commands.confirm(token, room, 1, _allow), "ordered immutable rows")
	var replacement: Dictionary = room.items[1].duplicate()
	replacement.generation -= 1
	var during_guard := func(_event):
		room.items[1] = replacement
		return ""
	var original: Dictionary = room.items[1]
	_check(not commands.settle(token, room, 2, during_guard, _unexpected), "other candidate changed inside guard")
	room.items[1] = original
	token = commands.ask("scan mint", room, 2).token
	_check(commands.ask("stop", {}, 2).route == "cancel" and not commands.confirm(token, room, 2, _allow),
		"withdrawal does not need a prepared frame")
	var missing := room.duplicate()
	missing.items = [original]
	_check(not commands.ask("scan mint", missing, 2).can_confirm, "registration grants no visibility")
	for field in ["id", "generation", "search", "names", "verbs", "tags", "alignment", "distance",
			"horizontal", "player_distance", "unknown"]:
		var malformed := original.duplicate()
		malformed[field] = null
		room.items[1] = malformed
		_check(commands.ask("scan mint", room, 2).reason == "invalid_context", "unselected invalid " + field)
	room.items[1] = original
	var removed: Dictionary = room.items[0].duplicate()
	removed.verbs = ["paint"]
	room.items[0] = removed
	_check(not commands.ask("scan mint", room, 2).can_confirm, "prepared item lost the verb")
	for field in ["names", "tags", "verbs"]:
		var shallow := original.duplicate()
		shallow[field] = original[field].duplicate()
		shallow.make_read_only()
		_check(not commands.prepare([shallow]) and commands._prepared.is_empty(), "mutable " + field)
	var oversized := []
	oversized.resize(129)
	_check(not commands.prepare(oversized) and not commands.prepare([original, original]), "bounded unique IDs")
	var injected := original.duplicate()
	injected.label = "<invalid>"
	injected.make_read_only()
	commands.set("_prepared", {"item.2": injected})
	_check(commands._prepared.is_empty(), "direct assignment cannot register unchecked data")
	_check(commands.prepare([original]) and commands.prepare([]) and commands._prepared.is_empty(), "release")
	_check(commands.prepare([original]) and commands.configure(VERBS) and commands._prepared.is_empty(), "reconfigure")


func _callbacks() -> void:
	var commands := Commands.new()
	commands.configure(VERBS)
	var room := _room()
	var token: String = commands.ask("scan mint", room, 0).token
	_check(not commands.confirm(token, room, 0, Callable()) and
		not commands.confirm(token, room, 0, _allow), "missing guard")
	token = commands.ask("scan mint", room, 0).token
	var deny := func(_event): return "locked"
	_check(commands.confirm(token, room, 0, _allow) and
		not commands.settle(token, room, 0, deny, _unexpected), "second guard")
	token = commands.ask("scan mint", room, 0).token
	var interrupt := func(_event):
		commands.ask("stop", room, 0)
		return ""
	_check(commands.confirm(token, room, 0, _allow) and
		not commands.settle(token, room, 0, interrupt, _unexpected), "nested cancellation")
	token = commands.ask("scan mint", room, 0).token
	var move := func(_event):
		room.items[0].generation += 1
		return ""
	_check(commands.confirm(token, room, 0, _allow) and
		not commands.settle(token, room, 0, move, _unexpected), "mutation in guard")
	token = commands.ask("scan mint", room, 0).token
	var nested := func(_event):
		return not commands.settle(token, room, 0, _allow, _unexpected)
	_check(commands.confirm(token, room, 0, _allow) and
		commands.settle(token, room, 0, _allow, nested), "recursive effect")


func _world() -> void:
	var a := Commands.new()
	var b := Commands.new()
	var world := Ledger.new()
	world.reset(1)
	_check(a.configure(VERBS, [], 300, world) and b.configure(VERBS, [], 300, world), "shared ledger")
	var one := _room()
	var two := _room("second")
	var first := a.ask("scan mint", one, 3)
	_check(not b.ask("scan mint", one, 3).can_confirm and a.confirm(first.token, one, 3, _allow),
		"second stream stole an active actor")
	var other := b.ask("scan mint", two, 6)
	_check(not b.confirm(other.token, two, 6, _allow) and b.current().reason == "busy", "double claim")
	a.invalidate()
	_check(not a.settle(first.token, one, 6, _allow, _unexpected) and
		world.receipt("bot", first.token).state == "cancelled", "release at world time")
	other = b.ask("scan mint", two, 6)
	_check(b.confirm(other.token, two, 6, _allow), "claim not released")
	world.reset(2)
	_check(not b.settle(other.token, two, 0, _allow, _unexpected) and
		b.ask("scan mint", two, 0).can_confirm, "load carried over authority")


func _run() -> void:
	_delivery()
	_lifetime()
	_validation()
	_prepared_rows()
	_callbacks()
	_world()
	print("GAMECUE_LIVE_COMMANDS checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
