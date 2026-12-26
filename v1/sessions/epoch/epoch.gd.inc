extends SceneTree

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Port := preload("res://addons/gamecue_reader/dialogue_port.gd")
const Undo := preload("res://addons/gamecue_reader/undo_port.gd")
const SCHEMA := {"mark":["mark"]}

var reader: Reader
var ledger := Reader.Live.Ledger.new()
var book := Reader.Glossary.new()
var port: Port
var undo: Undo
var frame := {"actor":"tester", "revision":1, "items":[
	{"id":"a", "generation":1, "label":"tinspool", "names":[], "verbs":["mark"], "tags":[], "distance":0, "alignment":0},
	{"id":"b", "generation":1, "label":"rusktray", "names":[], "verbs":["mark"], "tags":[], "distance":0, "alignment":0}
]}
var words := PackedStringArray()
var checks := 0
var errors := 0
var writes := 0
var restores := 0
var during_read := false
var during_check := false
var reconfigure_on_read := false


func expect(value: bool, test: String) -> void:
	checks += 1
	if not value:
		errors += 1
		print("FAIL ", test)


func switch_book() -> void:
	reader.set_glossary(null)
	reader.set_glossary(book)


func observe() -> Dictionary:
	if during_read:
		switch_book()
	if reconfigure_on_read:
		configure(ledger)
	return frame


func guard(_action: Dictionary) -> String:
	if during_check:
		switch_book()
	return ""


func apply(action: Dictionary) -> bool:
	writes += 1
	return undo.record(ledger, action, 0, 1, writes)


func restore(_change: Dictionary, can_write: Callable) -> bool:
	if not can_write.call():
		return false
	restores += 1
	return true


func pair(tick: int) -> void:
	port.stop()
	expect(port.ask(words[0], tick).target == "a" and port.ask(words[1], tick+1).target == "b", "pair")


func configure(world: Reader.Live.Ledger) -> void:
	expect(reader.configure(SCHEMA, [], 300, world), "valid configuration")


func _initialize() -> void:
	words = FileAccess.get_file_as_string("res://lines.txt").replace("\r", "").split("\n")
	var head := Reader.Head.new()
	expect(head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")), "head")
	reader = Reader.new(head)
	expect(ledger.reset(8), "ledger")
	configure(ledger)
	expect(book.load_nouns(["tinspool", "rusktray"]), "vocabulary")
	reader.set_glossary(book)
	port = Port.new(reader, "tester", observe, guard, apply)
	undo = Undo.new(ledger, "tester", port.settle, func(_change): return true, restore)

	pair(1)
	var draft := port.begin(3)
	switch_book()
	expect(port.submit(draft, words[3], 4).route == "stale", "ABA draft")
	expect(port.pending().is_empty() and not port.is_running(), "ABA draft left a preview")
	pair(5)
	switch_book()
	expect(port.revisit_first(7).reason == "no_previous_choice", "ABA history")
	expect(port.offer("mark", 8), "offer")
	switch_book()
	expect(port.ask(words[2], 9).route != "preview", "ABA topic")

	draft = port.begin(10)
	reader.set_glossary(book)
	expect(port.submit(draft, words[0], 11).route == "stale", "same vocabulary")
	draft = port.begin(12)
	during_read = true
	expect(port.submit(draft, words[0], 13).route == "stale", "ABA inside observation")
	expect(port.begin(14) == null, "ABA inside begin")
	during_read = false
	draft = port.begin(15)
	frame.revision += 1
	expect(port.submit(draft, words[0], 16).route == "stale", "different scene revision")

	var view := port.ask(words[0], 17)
	switch_book()
	expect(port.pending().is_empty() and not port.confirm(view, 18), "stale confirmation")
	view = port.ask(words[0], 19)
	expect(port.confirm(view, 20), "reserve")
	switch_book()
	expect(not port.is_running() and port.pending().is_empty(), "retired reservation")
	expect(not undo.settle(view, 21) and undo.review(22).is_empty() and writes == 0, "stale settlement")
	view = port.ask(words[0], 23)
	expect(port.confirm(view, 24), "reserve before guard")
	during_check = true
	expect(not undo.settle(view, 25) and writes == 0, "ABA inside guard")
	during_check = false

	pair(26)
	expect(port.ask(words[4], 28).route == "cancel" and port.revisit_previous(29).reason == "no_previous_choice",
			"cancel clears choices")
	draft = port.begin(30)
	switch_book()
	expect(port.begin(1) == null, "same ledger rollback")
	draft = port.begin(31)
	expect(ledger.reset(9), "reset")
	expect(port.submit(draft, words[0], 1000).route == "stale", "old world input")
	pair(1)
	view = port.revisit_previous(3)
	expect(view.target == "a" and port.confirm(view, 4) and undo.settle(view, 5), "new world commit")
	var change := undo.review(6)
	expect(not change.is_empty() and writes == 1, "undo staged")
	expect(ledger.reset(10), "second reset")
	expect(not undo.confirm(change, 7) and restores == 0, "stale undo")

	draft = port.begin(1)
	switch_book()
	var fresh := port.begin(2)
	expect(fresh != null and port.submit(draft, words[1], 1000).route == "stale", "late draft")
	var final := port.submit(fresh, words[0], 3)
	expect(not port.confirm(view, 4) and port.confirm(final, 4) and undo.settle(final, 5), "reused port")
	expect(not port.settle(final, 6) and writes == 2, "one write per commit")
	change = undo.review(6)
	expect(undo.confirm(change, 7) and not undo.confirm(change, 8) and restores == 1, "fresh undo once")

	# Different ledgers may legitimately share actor, descriptors, epoch and clock.
	var other := Reader.Live.Ledger.new()
	expect(other.reset(10), "second ledger")
	pair(10)
	draft = port.begin(12)
	configure(other)
	expect(port.submit(draft, words[3], 13).route == "stale", "same epoch, distinct world")
	pair(1)
	configure(ledger)
	configure(other)
	expect(port.revisit_previous(3).reason == "no_previous_choice", "ABA ledger")
	pair(4)
	draft = port.begin(6)
	configure(other)
	expect(port.submit(draft, words[3], 7).route == "stale", "same ledger reconfiguration")
	expect(port.offer("mark", 8), "offer before configure")
	configure(other)
	expect(port.ask(words[2], 9).route != "preview", "obsolete offered action")
	pair(10)
	draft = port.begin(12)
	expect(not reader.configure(SCHEMA, [], 0, other), "failed configuration")
	reader.set_glossary(book)
	expect(port.begin(13) == null, "failed configuration stays unusable")
	configure(other)
	expect(port.submit(draft, words[3], 14).route == "stale", "failed configure draft")
	expect(port.revisit_first(15).reason == "no_previous_choice", "failed configure history")

	pair(16)
	draft = port.begin(18)
	expect(not reader.configure(SCHEMA, [], 0, other), "failure followed by retry")
	configure(other)
	expect(port.submit(draft, words[3], 19).route == "stale", "retry cannot revive draft")
	view = port.ask(words[1], 20)
	expect(port.confirm(view, 21), "reserve before replacement")
	configure(ledger)
	expect(not port.is_running() and not port.settle(view, 22) and writes == 2, "obsolete reservation")
	pair(12)
	view = port.revisit_first(14)
	expect(view.target == "a" and port.confirm(view, 15) and undo.settle(view, 16) and writes == 3, "new session")
	expect(port.offer("mark", 17) and port.ask(words[2], 18).target == "a", "fresh question")
	expect(not port.configure_edits(1) and port.pending().is_empty(), "invalid edit depth retires preview")
	draft = port.begin(19)
	port.stop()
	expect(port.submit(draft, words[0], 20).route == "stale" and writes == 3, "manual stop")
	draft = port.begin(21)
	reconfigure_on_read = true
	expect(port.submit(draft, words[1], 22).route == "stale", "configure inside observation")
	reconfigure_on_read = false
	for i in 128:
		switch_book()
	expect(port.ask(words[1], 23).target == "b", "fresh preview after repeated changes")

	# A dormant port must not pin an entire previous world.
	configure(other)
	draft = port.begin(24)
	var retired: WeakRef = weakref(other)
	configure(ledger)
	other = null
	expect(retired.get_ref() == null, "no stale ledger reference")
	expect(port.submit(draft, words[0], 25).route == "stale", "retired ledger draft")
	port.stop()
	undo = null
	port = null
	if errors == 0:
		print("EPOCH PASS ", checks, " checks, ", writes, " writes, ", restores, " restore")
	quit(0 if errors == 0 else 1)
