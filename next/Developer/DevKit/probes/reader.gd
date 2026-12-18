extends SceneTree
## Independent requests in one process. No game callbacks or answer fields.

const Commands := preload("res://addons/gamecue_reader/speech_reader.gd")


func _init() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://input.json"))
	var setup := Time.get_ticks_usec()
	var model := Commands.Head.new()
	if not model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		push_error("Invalid head")
		quit(2)
		return
	var slots := {}
	for world: Dictionary in data.worlds:
		for item: Dictionary in world.items:
			item.generation = int(item.generation)
		var session := Commands.new(model)
		if not session.configure(world.verbs, world.addresses, 300):
			push_error("Could not configure world")
			quit(1)
			return
		if world.has("public_nouns"):
			var book := Commands.Glossary.new()
			if not book.load_nouns(world.public_nouns):
				push_error("Invalid public vocabulary")
				quit(2)
				return
			session.set_glossary(book)
		var frame := {"actor": world.actor, "revision": 1, "items": world.items}
		slots[world.id] = [session, frame]
	var setup_ticks := Time.get_ticks_usec() - setup

	var warm := 0
	if data.get("prewarm",false):
		var execute := Time.get_ticks_usec()
		if not preload("res://addons/gamecue_reader/reader_warmup.gd").run(model):
			push_error("warmup failed")
			quit(1)
			return
		warm = Time.get_ticks_usec()-execute
	var rows := []
	var tick := 0
	for turn: Array in data.turns:
		if turn.size() != 4:
			push_error("Expected stripped turn")
			quit(1)
			return
		var slot: Array = slots[turn[0]]
		var session: Commands = slot[0]
		var frame: Dictionary = slot[1]
		var text: String = turn[2]
		var offer: String = turn[3]
		tick += 1
		session.invalidate()
		var begin := Time.get_ticks_usec()
		var reply: Dictionary = session.ask(text, frame, tick, offer)
		var elapsed := Time.get_ticks_usec() - begin
		if not reply.get("token") is String:
			push_error("Missing token field")
			quit(1)
			return
		var has_token: bool = not reply.token.is_empty()
		rows.append({
			"tick": tick, "input": turn, "route": reply.route, "reason": reply.reason,
			"verb": reply.verb, "target": reply.target, "hasToken": has_token,
			"canConfirm": reply.get("can_confirm", has_token), "ticks": elapsed,
		})

	var sink := FileAccess.open("res://godot.json", FileAccess.WRITE)
	sink.store_string(JSON.stringify({
		"host": "godot", "frequency": 1000000, "warmTicks": warm, "setupTicks": setup_ticks, "rows": rows,
	}))
	sink.close()
	print("GAMECUE_TRANSFER07 godot rows=", tick)
	quit()
