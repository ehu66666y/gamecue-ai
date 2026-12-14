## Local teaching fixture. Only the scorer has the answer key.
extends SceneTree

const P := preload("res://addons/gamecue_ai/perception.gd")
const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")

var senses: P
var stream: Commands
var ledger: Ledger
var gallery := []
var journal := []
var revision := 0
var denied := ""


func setup(width: int) -> bool:
	senses = P.new("guide", 1)
	ledger = Ledger.new()
	stream = Commands.new()
	denied = ""
	revision = 0
	gallery = []
	journal = []
	for position in range(1, width + 1):
		# Put the second competing name at the end, including slot 128.
		var i := 1 if position == 1 else (2 if position == width else position + 1)
		var label := "Amber vase" if i == 1 else ("Jade vase" if i == 2 else "Tile " + str(i))
		gallery.append({"id": str(i), "generation": 1, "label": label, "verbs": ["1"],
			"tags": [], "names": ["vase"] if i <= 2 else [], "distance": 2, "alignment": 1})
	return ledger.reset(1) and stream.configure({"1": ["mark"]}, [], 6, ledger, true)


func view(tick: int) -> Dictionary:
	var sight := []
	var permitted := []
	for item in gallery:
		sight.append(P.sight(item))
		if item.id != denied:
			permitted.append(item)
	var frame := senses.sample("guide", 1, revision, tick, tick, sight, permitted)
	if not senses.is_current(frame, "guide", 1, revision, tick, tick) or frame.items.size() != permitted.size():
		push_error("Invalid perception frame")
		return {}
	for item in frame.items:
		if item.id == denied:
			push_error("Permission filter failed")
			return {}
	return {"actor": frame.actor, "revision": frame.revision, "items": frame.items}


func allowed(action: Dictionary) -> String:
	if action.verb != "1" or action.generation != 1 or action.target == denied:
		return "blocked"
	return ""


func mark(action: Dictionary) -> bool:
	if not allowed(action).is_empty():
		return false
	# Keep every actual change, even duplicates.
	journal.append(action.verb + "/" + action.target)
	return true


func record(group: int, gesture: String, line: String, simulate_host_bug: bool) -> Dictionary:
	var old := {}
	if gesture == "running":
		old = stream.ask("Mark the amber vase.", view(8), 8)
		if not stream.confirm(old.token, view(9), 9, allowed):
			return {}

	var start := Time.get_ticks_usec()
	var initial := view(10)
	var offer := stream.ask(line, initial, 10)
	var us := Time.get_ticks_usec() - start
	var answer: String = offer.verb + "/" + offer.target if offer.route == "preview" else offer.route
	var ticket: String = offer.token if old.is_empty() else old.token
	var confirmed := false
	var elapsed := 0
	for tick in range(11, 19):
		ledger.advance(tick)
		elapsed += 1
		if tick == 11 and gesture in ["press", "revoke"]:
			confirmed = stream.confirm(offer.token, view(tick), tick, allowed)
		if tick == 12 and gesture == "revoke":
			denied = offer.target
			revision += 1
		if tick == 13 and not denied.is_empty():
			denied = ""
			revision += 1
		if tick in [12, 13, 18]:
			var count := journal.size()
			var settled := stream.settle(ticket, view(tick), tick, allowed, mark)
			if journal.size() - count != (1 if settled else 0):
				return {}
		if tick == 14 and simulate_host_bug and not old.is_empty():
			# Deliberately bypass the ledger in the isolated journal only.
			journal.append(old.verb + "/" + old.target)
	return {"group": group, "visible": initial.items.size(),
		"visibility": "stable" if revision == 0 else "changed", "answer": answer,
		"us": us, "ticks": elapsed, "confirmed": confirmed, "writes": journal}


func _init() -> void:
	var lines := FileAccess.get_file_as_string("res://turns.tsv").split("\n", false)
	for faulty in [false, true]:
		var path := "res://fault.jsonl" if faulty else "res://observations.jsonl"
		var output := FileAccess.open(path, FileAccess.WRITE)
		if output == null or lines.is_empty():
			quit(2)
			return
		for line in lines:
			var row := line.strip_edges().split("\t")
			if row.size() != 4 or not setup(row[1].to_int()):
				quit(2)
				return
			var result := record(row[0].to_int(), row[2], row[3], faulty)
			if result.is_empty():
				quit(2)
				return
			output.store_line(JSON.stringify(result))
		output.close()
	quit()
