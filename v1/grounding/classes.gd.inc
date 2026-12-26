extends SceneTree

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Port := preload("res://addons/gamecue_reader/command_port.gd")
const NOUNS := ["Mint", "Lily", "Vase", "薄荷", "百合", "瓷瓶"]
const VERBS := {"inspect":["inspect", "检查"], "move":["move", "移动"]}

var errors := 0
var frame := {}
var writes := 0
var denied := false
var tick := 0
var port: Port


func require(ok: bool, note: String) -> void:
	if not ok:
		print("FAIL ", note)
		errors += 1


func reject(classes: Dictionary, nouns := NOUNS) -> void:
	var book := Reader.Glossary.new()
	require(not book.load_nouns(nouns, [], classes), "invalid glossary accepted")
	require(book.count() == 0 and book.load_nouns(NOUNS, [], {"plant":"flora"}), "partial update")


func vocabulary() -> Reader.Glossary:
	var many := {}
	for i in 256:
		many["group"+str(i)] = "Ab_9.-"
	require(Reader.Glossary.new().load_nouns(NOUNS, [], many), "limit")
	many["overflow"] = "flora"
	reject(many)
	reject({12:"flora"})
	reject({"Plant":"flora", " plant ":"decor"})
	for term in ["", "  ", "Mint", "薄荷", "plant\n", "one", "left", "two plants", "两盆植物",
			"some?thing", "a\ue000", "b\ue001", "c\ue002", "d\ue003", "bad\u2028noun",
			"x".repeat(32) + " " + "y".repeat(32)]:
		reject({term:"flora"})
	for tag in [null, 3, "", "bad tag", "植物", "a/b", "a\ue003", "x".repeat(65)]:
		reject({"plant":tag})
	var classes := {" PlAnt ":"flora", "植物":"flora", "绿植":"flora", "Potted\u3000 Plant":"flora"}
	classes["x".repeat(31) + " " + "y".repeat(32)] = "F".repeat(64)
	reject(classes, ["bad\ue003"])
	var book := Reader.Glossary.new()
	require(book.load_nouns(NOUNS, [], classes), "load")
	classes["植物"] = "decor"
	classes.clear()
	require(book.count() == NOUNS.size() and not book.load_nouns(NOUNS), "immutable book")
	require(book._spoken_classes.is_read_only(), "mutable class map")
	return book


static func scene(fields: PackedStringArray) -> Dictionary:
	var items := []
	for pos in range(3, fields.size()):
		var i := fields[pos].split(";")
		var item := {"id":i[0], "generation":1, "label":i[1], "names":[i[2]],
			"tags":Array(i[3].split(",", false)), "verbs":Array(i[4].split(",")),
			"distance":float(i[6]), "alignment":float(i[8])}
		if i[5] != "":
			item.horizontal = float(i[5])
		if i[7] != "":
			item.player_distance = float(i[7])
		items.append(item)
	return {"actor":"helper", "revision":1, "items":items}


func apply(action: Dictionary) -> bool:
	writes += 1
	require(action.verb == "inspect" and action.target == "a", "wrong write")
	return true


func step() -> int:
	tick += 1
	return tick


func preview() -> Dictionary:
	var view := port.ask("Inspect the leftmost plant.", step())
	require(view.reason == "spatial_tag" and view.target == "a" and writes == 0, "preview")
	return view


func _initialize() -> void:
	var head := Reader.Head.new()
	require(head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")), "head")
	var ledger := Reader.Live.Ledger.new()
	require(ledger.reset(8), "ledger")
	var reader := Reader.new(head)
	require(reader.configure(VERBS, [], 300, ledger), "verbs")
	var book := vocabulary()
	var books := {"tag":book, "live":null, "old":Reader.Glossary.new(), "empty":Reader.Glossary.new()}
	require(books.old.load_nouns(NOUNS) and books.empty.load_nouns(NOUNS, [], {}), "legacy")
	var lines := FileAccess.get_file_as_string("res://cases.tsv").replace("\r", "").split("\n")
	for line: String in lines:
		var fields := line.split("\t")
		reader.set_glossary(books[fields[0]])
		var result := reader.ask(fields[2], scene(fields), step(), fields[1])
		print("OBS ", result.route, "|", result.verb, "|", result.target, "|", result.reason)
	reader.set_glossary(book)
	var original := scene(lines[0].split("\t"))
	var changed := scene(lines[0].replace("herb,flora", "herb").split("\t"))
	frame = original
	port = Port.new(reader, func(): return frame, func(_action): return "denied" if denied else "", apply)
	var shown := preview()
	reader.set_glossary(book)
	require(not port.confirm(shown, step()), "reinstalled vocabulary")
	shown = preview()
	frame = changed
	require(not port.confirm(shown, step()), "changed tag")
	frame = original
	shown = preview()
	denied = true
	require(not port.confirm(shown, step()), "permission")
	denied = false
	shown = preview()
	require(port.confirm(shown, step()) and writes == 0, "reservation")
	frame = changed
	require(not port.settle(shown, step()), "changed after confirmation")
	frame = original
	shown = preview()
	require(port.confirm(shown, step()), "reserve for replacement")
	reader.set_glossary(books.empty)
	require(not port.settle(shown, step()), "replaced vocabulary")
	reader.set_glossary(book)
	shown = preview()
	require(port.confirm(shown, step()) and port.ask("Cancel.", step()).route == "cancel"
			and not port.settle(shown, step()), "cancellation")
	shown = preview()
	require(port.confirm(shown, step()) and writes == 0 and port.settle(shown, step())
			and not port.settle(shown, step()) and writes == 1, "one confirmed write")
	if not errors:
		print("CLASSES PASS")
	quit(int(errors > 0))
