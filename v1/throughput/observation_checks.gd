extends SceneTree

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Port := preload("res://addons/gamecue_reader/dialogue_port.gd")

var frame: Dictionary
var reader: Reader
var port: Port
var tick := 1
var failures := 0
var checks := 0
var writes := 0
var observed := 0
var guard_mutates := false

func look() -> Dictionary:
	observed += 1
	return frame

func gate(_command: Dictionary) -> String:
	if guard_mutates:
		frame.items.back().generation += 1
	return ""

func apply(_command: Dictionary) -> bool:
	writes += 1
	return true

func check(condition: bool, note: String) -> void:
	checks += 1
	if not condition:
		print("FAILED ", note)
		failures += 1

func ask() -> Dictionary:
	tick += 5
	return port.ask("open amber lamp", tick)

func _init() -> void:
	var head := Reader.Head.new()
	check(head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")), "weights")
	reader = Reader.new(head)
	check(reader.configure({"open":["open"], "close":["close"]},[],300), "commands")
	var words := ["amber lamp","blue lamp","Amber Lamp","琥珀灯"]
	frame = {"actor":"speaker", "revision":17, "items":[]}
	for i in 128:
		var word := "object"+str(i)
		words.append(word)
		frame.items.append({"id":"slot_"+str(i),"label":word,"names":[word],"generation":3,
				"tags":["usable"],"verbs":["close","open"],"horizontal":i-48.0,
				"distance":i+1.0,"player_distance":i+2.0,"alignment":0.75})
	var first: Dictionary = frame.items[0]
	first.label = "Lamp / 琥珀灯"
	first.names = ["amber lamp","Amber Lamp","琥珀灯"]
	var glossary := Reader.Glossary.new()
	check(glossary.load_nouns(words), "lexicon")
	reader.set_glossary(glossary)
	port = Port.new(reader, "speaker", look, gate, apply, 30)
	var pristine := frame.duplicate(true)
	var answer := ask()
	check(answer.route == "preview" and answer.target == first.id,"first read")
	check(observed == 2, "both observations")
	check(port.confirm(answer,tick+1), "confirm")
	check(port.settle(answer,tick+2) and writes == 1, "settle once")
	check(not port.settle(answer,tick+3) and writes == 1, "double settlement")
	frame.items.back().names.append("aMber  lamp")
	var tie := ask()
	check(tie.route == "clarify", "new alias collision")
	frame.items.back().names.pop_back()
	frame.items.back().label = "Amber Lamp"
	check(ask().route == "clarify", "new label collision")
	frame.items.back().label = "object127"
	check(ask().route == "preview", "collision resolved")
	for mutation in [
		func(): frame.actor = &"speaker",
		func(): frame.revision = 17.0,
		func(): frame.items.back().generation = 3.0,
		func(): frame.items.back().generation += 1,
		func(): frame.items.back().verbs.pop_back(),
		func(): frame.items.back().verbs[0] = &"close",
		func(): frame.items.back().tags[0] = &"usable",
		func(): frame.items.back().names[0] = &"object127",
		func(): frame.items.back().names[0] = "renamed",
		func(): frame.items.back().id = "slot_0",
		func(): frame.items.back().label = &"object127",
		func(): frame.items.back().distance = NAN,
		func(): frame.items.back().distance = -1,
		func(): frame.items.back().horizontal += 1,
		func(): frame.items.back().alignment = 2,
		func(): frame.items.back().player_distance = INF,
		func(): frame.items.back().extra = 42,
		func(): frame.items.pop_back(),
		func(): frame.items.append(frame.items.front()),
	]:
		frame = pristine.duplicate(true)
		tick += 5
		var draft := port.begin(tick)
		check(draft != null, "mutable observation")
		mutation.call()
		var rejected := port.submit(draft,"open amber lamp",tick+1)
		check(rejected.route == "stale" and port.pending().is_empty(), "in-place change "+str(checks))
		check(not port.confirm(rejected,tick+2), "no token")
	frame = pristine.duplicate(true)
	tick += 5
	var moving := port.begin(tick)
	frame.items.reverse()
	var reordered := port.submit(moving,"open amber lamp",tick+1)
	check(reordered.route == "preview" and reordered.target == first.id, "same set in reverse")
	check(port.confirm(reordered,tick+2), "confirm reordered")
	frame.items.back().verbs.erase("open")
	check(not port.settle(reordered,tick+3) and writes == 1, "revoked after confirm")
	frame = pristine.duplicate(true)
	var changed := ask()
	guard_mutates = true
	check(not port.confirm(changed,tick+1), "changed in guard")
	guard_mutates = false
	check(writes == 1, "no unintended writes")
	frame = pristine.duplicate(true)
	check(reader.prepare_scene(frame), "prepared scene")
	check(ask().route == "preview", "prepared read")
	frame.items[1].names.append("amber lamp")
	check(ask().route == "clarify", "invalidate prepared aliases")
	reader.clear_scene()
	frame = pristine.duplicate(true)
	# Rebinding the same spellings to different IDs must select today's ID.
	frame.items.front().id = "other_slot"
	check(ask().target == "other_slot", "fresh ID for a familiar spelling")
	frame.items.front().id = "slot_0"
	frame.items.front().verbs = ["close"]
	check(ask().route != "preview", "fresh permission for the same descriptor")
	frame.items.front().verbs = ["open", "close"]
	check(ask().target == "slot_0", "permission restored")
	tick += 5
	var changed_book := port.begin(tick)
	var book := Reader.Glossary.new()
	check(book.load_nouns(words), "replacement lexicon")
	reader.set_glossary(book)
	check(port.submit(changed_book,"open amber lamp",tick+1).route == "stale", "old glossary draft")
	frame = pristine.duplicate(true)
	for item: Dictionary in frame.items:
		item.names.make_read_only()
		item.tags.make_read_only()
		item.verbs.make_read_only()
		item.make_read_only()
	check(ask().route == "preview", "immutable rows")
	tick += 5
	var superseded := port.begin(tick)
	var current := port.begin(tick+1)
	check(port.submit(superseded,"open amber lamp", tick+2).route == "stale", "superseded draft")
	check(port.submit(current,"open amber lamp", tick+3).route == "preview", "latest draft")
	port.stop()
	direct_checks(pristine)
	print("OBSERVATION_CHECKS ",checks," failed=",failures)
	quit(1 if failures else 0)


# Consult the same mutable observation twice, then alter it *between* calls.
# An internal re-read may share prior validation only for the same input.
func direct_checks(pristine: Dictionary) -> void:
	frame = pristine.duplicate(true)
	frame.items.resize(3)
	frame.items[0].label = "amber lamp"
	frame.items[1].label = "blue lamp"
	frame.items[1].names = ["blue lamp"]
	tick += 5
	var turn := reader.ask("Open the blue lamp. No, the amber lamp instead.",frame,tick)
	check(turn.route == "preview" and turn.target == "slot_0","repaired pair")
	check(reader._live._one_read == null, "no input after direct call")
	var token: String = turn.token
	check(not token.is_empty(), "preview token")
	frame.items[0].generation += 1
	check(not reader.confirm(token,frame,tick+1,gate), "generation changed before approval")
	turn = reader.ask("open amber lamp",frame,tick+2)
	check(not turn.token.is_empty() and turn.token != token, "fresh generation has a new ticket")
	check(reader.confirm(turn.token,frame,tick+3,gate),"fresh generation approved")
	frame.items[2].verbs.erase("open")
	check(not reader.settle(turn.token,frame,tick+4,gate,apply),"different candidate changed before commit")
	frame.items[1].names.append("amber lamp")
	turn = reader.ask("open amber lamp",frame,tick+5)
	check(turn.route == "clarify" and turn.token == "", "new ambiguity")
	frame.items[1].names.pop_back()
	frame.items[0].verbs.erase("open")
	turn = reader.ask("Open the blue lamp. No, the amber lamp instead.",frame,tick+6)
	check(turn.route != "preview" and turn.token == "", "forbidden correction does not revert")
	frame.items[0].verbs.append("open")
	turn = reader.ask("open amber lamp",frame,tick+7)
	check(reader.confirm(turn.token,frame,tick+8,gate), "recovered after denial")
	frame.items.back().names.append("amber lamp")
	check(not reader.settle(turn.token,frame,tick+9,gate,apply),"changed alias at settlement")
	check(reader._live._one_read == null and writes == 1,"no stale effect or retained read")
	reader.invalidate()
