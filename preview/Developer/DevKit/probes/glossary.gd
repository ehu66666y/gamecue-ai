extends SceneTree
const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Glossary := Reader.Glossary
var checks := 0
var writes := 0
var book := Glossary.new()


func need(ok: bool, label: String) -> void:
	if not ok:
		push_error("check %d: %s" % [checks+1,label])
	checks += 1


func look(with_rack := false) -> Dictionary:
	var spool := {"id":"s", "generation":1, "label":"spool", "verbs":["label"],
		"tags":[], "names":["线轴"], "distance":1.0, "alignment":0.5}
	var rack := {"id":"r", "generation":1, "label":"Spool Rack", "verbs":["label"],
		"tags":[], "names":["线轴架"], "distance":2.0, "alignment":0.5}
	return {"actor":"keeper", "revision":1, "items":[spool, rack] if with_rack else [spool]}


func vocabulary() -> void:
	need(book.load_nouns(["spool","线轴","spool rack","线轴架","  SPOOL　RACK ","spool  rack"]) \
		and book.count() == 4, "fold and deduplicate")
	var all := []
	for i in 4096:
		all.append("bin" + str(i))
	var max_book := Glossary.new()
	need(max_book.load_nouns(all) and max_book.count() == 4096, "maximum count")
	need(not Glossary.new().load_nouns(all + ["bin0"]), "limit before deduplication")
	var wide := String.chr(0x1f341).repeat(48)
	need(Glossary.new().load_nouns([wide]), "96 UTF-16 units")
	for word in [null, "", "   ", wide+"x", "a\tb", "a\u007fb", "a\u0085b",
			"a\ue000b", "a\ue001b", "a\ue002b"]:
		var invalid := Glossary.new()
		need(not invalid.load_nouns(["valid",word]) and invalid.count() == 0 \
			and invalid.missing("valid",look()), "bad noun")
	need(not Glossary.new().load_nouns([]), "empty glossary")
	need(not book.load_nouns(["replacement"]) and book.count() == 4, "no in-place replacement")
	var frame := look()
	need(book.missing("",frame) and book.missing(" ",frame), "blank input")
	need(book.missing("spool",{}) and book.missing("spool",{"items":[{}]}), "bad frame")
	var long_line := wide + "x".repeat(160)
	need(not book.missing(long_line,frame) and book.missing(long_line+"x",frame), "256 UTF-16 units")
	for line: String in ["(SPOOL　RACK)！", "spool, spool rack.", "先看线轴、再看线轴架。"]:
		need(book.missing(line,frame), "longest match or later match")
		need(not book.missing(line,look(true)), "visible label or alias")
		need(book.missing(line,frame), "visibility not retained")
	for line: String in ["respool rack", "spool racks", "spool rack2", "_spool rack", "spool rack_v2"]:
		need(not book.missing(line,frame), "literal ASCII boundary")


func private_receipt(shown: Dictionary) -> void:
	var values := JSON.stringify(shown).to_lower()
	need("spool" not in values and "rack" not in values and "线轴" not in values and "架" not in values,
		"public receipt exposed a name")


func preview(shown: Dictionary, target: String) -> void:
	need(shown.route == "preview" and shown.verb == "label" and shown.target == target \
		and shown.token != "" and shown.can_confirm, "preview " + target)
	private_receipt(shown)


func gate(cmd: Dictionary) -> String:
	return "" if cmd.verb == "label" and cmd.target in ["s","r"] else "wrong"


func apply(cmd: Dictionary) -> bool:
	writes += 1
	return gate(cmd) == "" and cmd.target == "r"


func retired(flow: Reader, shown: Dictionary, tick: int) -> void:
	var before := writes
	# Dictionaries are copies. The current state and the old token are authoritative.
	need(not flow.current().get("can_confirm",false) and not flow.confirm(shown.token,look(),tick,gate), "stale start")
	need(not flow.settle(shown.token,look(),tick+1,gate,apply) and writes == before, "stale write")


func exercise(model: Reader.Head, short_ask: String, long_ask: String, stop: String, inline_stop: String) -> void:
	var flow := Reader.new(model)
	var incomplete := Glossary.new()
	if not flow.configure({"label":["label","贴签"]}) or not incomplete.load_nouns(["spool","线轴"]):
		push_error("configuration")
		return
	flow.set_glossary(incomplete)
	var unknown := flow.ask(long_ask,look(),1)
	preview(unknown,"s")
	flow.set_glossary(book)
	retired(flow,unknown,2)
	var old := flow.ask(short_ask,look(),4)
	preview(old,"s")
	var held := flow.ask(long_ask,look(),5)
	need(held.route == "clarify" and held.reason == "check_reference" \
		and held.token == "" and held.target == "" and held.verb == "", "unavailable term")
	private_receipt(held)
	retired(flow,old,6)
	retired(flow,held,8)

	var t := 10
	for started: bool in [false,true]:
		for mode: String in ["change","remove","stop","inline"]:
			flow.set_glossary(book)
			var ticket := flow.ask(short_ask,look(),t)
			preview(ticket,"s")
			t += 1
			if started:
				need(flow.confirm(ticket.token,look(),t,gate), "start before " + mode)
				t += 1
			if mode in ["stop","inline"]:
				var cancelled := flow.ask(stop if mode == "stop" else inline_stop,look(),t)
				need(cancelled.route == "cancel" and not cancelled.can_confirm and cancelled.token == "", "stop")
				t += 1
			else:
				flow.set_glossary(null if mode == "remove" else incomplete)
				need(flow.current().is_empty(), "glossary invalidates current")
			retired(flow,ticket,t)
			t += 2
			if mode == "remove":
				preview(flow.ask(long_ask,look(),t),"s")
				t += 1

	var fresh := flow.ask(long_ask,look(true),t)
	preview(fresh,"r")
	var before := writes
	need(flow.confirm(fresh.token,look(true),t+1,gate), "fresh start")
	need(flow.settle(fresh.token,look(true),t+2,gate,apply), "fresh acknowledgement")
	need(not flow.settle(fresh.token,look(true),t+3,gate,apply) and writes == before+1, "exactly one write")


func _init() -> void:
	vocabulary()
	var model := Reader.Head.new()
	if not model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		quit(1)
		return
	exercise(model,"Label the spool!","LABEL THE SPOOL RACK！","I take that back.",
		"Please label the spool rack, stop!")
	exercise(model,"给线轴贴签。","请给线轴架贴签！","取消！","帮我把线轴架贴签，算了！")
	print("GLOSSARY ",checks," ",writes)
	quit()
