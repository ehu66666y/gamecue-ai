extends SceneTree
## Replay the same host calls as StoryChecks.cs.
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var actors := {}
var tickets := {}


func _ids(text: String) -> Array:
	return [] if text == "" else Array(text.split(","))


func _payload(text: String) -> String:
	return Marshalls.base64_to_utf8(text).substr(1)


func _flag(value: bool) -> String:
	return "1" if value else "0"


func _run(p: PackedStringArray) -> String:
	if p[0] == "new":
		var ids := _ids(p[5])
		var traits := _ids(p[7])
		var advisor := Advisor.new(p[2], p[3], p[4], ids, p[6] == "1", traits)
		actors[p[1]] = advisor
		if not ids.is_empty():
			ids[0] = "changed"
		if not traits.is_empty():
			traits[0] = "changed"
		return _flag(not advisor.export_memory().is_empty())
	var a: Advisor = actors[p[1]]
	match p[0]:
		"instructions": return Advisor.INSTRUCTIONS
		"update": return _flag(a.update(int(p[2]), p[3], p[4], p[5], p[6],
			p[7] == "1", p[8] == "1", p[9] == "1"))
		"observe": return _flag(a.observe(int(p[2]), p[3]))
		"request":
			var t := a.request(int(p[3]), int(p[4]))
			tickets[p[2]] = t
			return _flag(t != null)
		"prompt": return tickets[p[2]].prompt
		"generation": return str(tickets[p[2]].generation)
		"expires": return str(tickets[p[2]].expires_ms)
		"mutate":
			tickets[p[2]].choices[0] = "changed"
			tickets[p[2]].generation = -1
			tickets[p[2]].expires_ms = 0
			return ""
		"pending": return _flag(a.pending(tickets[p[2]], int(p[3])))
		"resolve": return a.resolve(tickets[p[2]], int(p[3]), _payload(p[4]), p[5] == "1")
		"report": return _flag(a.report(tickets[p[2]], int(p[3]), p[4] == "1"))
		"interrupt":
			a.interrupt()
			return ""
		"summary": return a.memory_summary()
		"export": return a.export_memory()
		"import": return _flag(a.import_memory(_payload(p[3]), int(p[2])))
		"clear": return _flag(a.clear_memory(int(p[2])))
	push_error("Unknown test call")
	return ""


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var lines := FileAccess.get_file_as_string(args[0]).split("\n", false)
	var output := FileAccess.open(args[1], FileAccess.WRITE)
	for line in lines:
		output.store_line(Marshalls.utf8_to_base64("." + _run(line.split("\t"))))
	output.close()
	print("STORY_OK ", lines.size())
	quit()
