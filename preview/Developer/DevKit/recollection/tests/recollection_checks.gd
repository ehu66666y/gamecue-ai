extends SceneTree

const Actor := preload("res://addons/gamecue_reader/gesture_recollection.gd")
var actor: Actor
var tickets := {}


func _ids(text: String) -> Array:
	return [] if text == "" else Array(text.split(","))


func _flag(ok: bool) -> String:
	return "1" if ok else "0"


func _decode(text: String) -> String:
	return Marshalls.base64_to_utf8(text).substr(1)


func _run(p: PackedStringArray) -> String:
	match p[0]:
		"new":
			var ids := _ids(p[1])
			var keys := _ids(p[2])
			actor = Actor.new("school", "slot3", "tutor", ids, keys, p[3] == "1", _ids(p[4]))
			if not ids.is_empty():
				ids[0] = "edited"
			if not keys.is_empty():
				keys[0] = "edited"
			return _flag(not actor.export_memory().is_empty())
		"instructions": return Actor.Advisor.INSTRUCTIONS
		"update": return _flag(actor.update(int(p[1]), p[2], p[3], p[4], p[5],
			p[6] == "1", p[7] == "1", p[8] == "1"))
		"observe": return _flag(actor.observe(int(p[1]), p[2]))
		"request":
			tickets[p[1]] = actor.request(int(p[2]), int(p[3]))
			return _flag(tickets[p[1]] != null)
		"mutate":
			tickets[p[1]].choices[0] = "edited"
			tickets[p[1]].prompt = "<edited>"
			tickets[p[1]].expires_ms = 0
			return ""
		"prompt": return actor.prompt(tickets[p[1]], int(p[2]))
		"raw": return tickets[p[1]].prompt
		"pending": return _flag(actor.pending(tickets[p[1]], int(p[2])))
		"resolve": return actor.resolve(tickets[p[1]], int(p[2]), _decode(p[3]), p[4] == "1", p[5] == "1")
		"report": return _flag(actor.report(tickets[p[1]], int(p[2]), p[3] == "1"))
		"interrupt":
			actor.interrupt()
			return ""
		"trends": return actor.export_trends()
		"memory": return actor.export_memory()
		"import": return _flag(actor.import_memory(_decode(p[2]), _decode(p[3]), int(p[1])))
		"clear": return _flag(actor.clear_memory(int(p[1])))
	push_error("Unknown test call")
	return ""


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var lines := FileAccess.get_file_as_string(args[0]).split("\n", false)
	var output := FileAccess.open(args[1], FileAccess.WRITE)
	for line in lines:
		output.store_line(Marshalls.utf8_to_base64("." + _run(line.split("\t"))))
	output.close()
	print("RECOLLECTION_OK ", lines.size())
	quit()
