extends SceneTree
const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Port := preload("res://addons/gamecue_reader/dialogue_port.gd")
const Verbs := {"unlock":["unlock","解锁"], "inspect":["inspect","检查"]}
const Line := "unlock copper panel"
const Controls := ["unchanged","copied","reordered","guard_deny","cancel","nested"]
const Changes := [
	"actor","revision","position","orientation","depth","horizontal","id","generation","drop",
	"label","alias","alias_append","tags","permission","target_denied","swapped","duplicate",
	"alias_type","verb_type","tag_type","id_type","label_type","generation_type","bad_tag",
	"inf","nan","verb_empty","alias_long","extra","missing","missing_necessary","invalid",
	"large_generation","zero_generation","null","negative","overwide","typed_name","search"
]
var model: Reader.Head

class Veto extends Reader.Glossary:
	var calls := 0
	var got_copy := false
	func missing(_text: String, sample: Dictionary) -> bool:
		calls += 1
		got_copy = got_copy or sample.is_read_only()
		return true


class Meter extends Reader.Live.Ledger:
	var got_copy := false
	func observe(actor: String, tick: int, visible: Array, sounds: Array = [], ttl: int = 300) -> Dictionary:
		got_copy = got_copy or visible[0].is_read_only()
		return super.observe(actor, tick, visible, sounds, ttl)


class Probe extends RefCounted:
	var frame := {}
	var stage := ""
	var kind := ""
	var port: Port
	var reads := 0
	var gates := 0
	var writes := 0
	func change() -> void:
		var x: Dictionary = frame.items[-1]
		match kind:
			"copied": frame = frame.duplicate(true)
			"reordered": frame.items.reverse()
			"actor": frame.actor = "somebody"
			"revision": frame.revision += 1
			"position": x.distance += 0.00001
			"orientation": x.alignment = -x.alignment
			"depth": x.player_distance += 0.01
			"horizontal": x.horizontal += 2
			"id": x.id += "u"
			"generation": x.generation += 1
			"large_generation": x.generation += 2
			"drop": frame.items.pop_back()
			"label": x.label += "u"
			"alias": x.names[0] = "renamed"
			"alias_append": x.names.append("copper panel")
			"tags": x.tags.append("cold")
			"permission": x.verbs.pop_front()
			"target_denied": frame.items[0].verbs.pop_front()
			"swapped": x.id = frame.items[1].id
			"duplicate": frame.items[-1] = frame.items[1]
			"alias_type": x.names[0] = StringName(x.names[0])
			"verb_type": x.verbs[0] = StringName(x.verbs[0])
			"tag_type": x.tags[0] = StringName(x.tags[0])
			"id_type": x.id = StringName(x.id)
			"label_type": x.label = StringName(x.label)
			"generation_type": x.generation = float(x.generation)
			"bad_tag": x.tags[0] = "bad tag"
			"inf": x.horizontal = INF
			"nan": x.distance = NAN
			"verb_empty": x.verbs.clear()
			"alias_long": x.names[0] = "s".repeat(65)
			"extra": x.unknown = 3
			"missing": x.erase("horizontal")
			"missing_necessary": x.erase("names")
			"invalid": x.label = "<hidden>"
			"zero_generation": x.generation = 0
			"null": frame.items[-1] = null
			"negative": x.distance = -2.0
			"overwide": x.alignment = 1.001
			"typed_name": x.names = PackedStringArray(x.names)
			"search": x.search = "new search"
			"cancel": port.stop()
			"nested": port.ask("inspect copper panel", 4)
			"book": port._reader.set_glossary(Reader.Glossary.new())
			"epoch": port._reader._live._ledger.reset(port._reader._live._ledger._epoch + 1)

	func look() -> Dictionary:
		reads += 1
		if stage == "observe" and reads == 2:
			change()
		return frame

	func gate(_command: Dictionary) -> String:
		gates += 1
		if (stage == "guard_confirm" and gates == 1) or (stage == "guard_settle" and gates == 2):
			change()
			if kind == "guard_deny":
				return "denied"
		return ""

	func apply(_action: Dictionary) -> bool:
		writes += 1
		return kind != "lost_ack"


func make_frame(size: int, style: String) -> Dictionary:
	var rows := []
	for i in size:
		var name := "copper panel" if not i else "fixture %d" % i
		var row := {"id":"switch_%d" % i, "distance":float(2+i)/3, "generation":9007199254740993+i,
			"label":name, "names":[name, "开关%d" % i], "tags":["live"], "verbs":["unlock","inspect"],
			"player_distance":2.3, "horizontal":-1.0+i*0.3, "alignment":0.85}
		match style:
			"optional":
				if i%2 == 0:
					row.search = name+" side"
				if i%3 == 1:
					row.erase("horizontal")
				if i%4 == 2:
					row.erase("player_distance")
			"fold":
				row.label = " " + name.to_upper() + " "
				row.names = [row.label,"开关%d" % i]
			"collision":
				if i == 3:
					row.names.append("copper panel")
			"forbidden":
				if i == 0:
					row.verbs.pop_front()
			"typed":
				var names: Array[String] = []
				names.assign(row.names)
				row.names = names
			"frozen","prepared","part_frozen":
				if style != "part_frozen":
					row.names.make_read_only()
				row.tags.make_read_only()
				row.verbs.make_read_only()
				row.make_read_only()
		rows.append(row)
	return {"actor":"supervisor","revision":9007199254740993,"items":rows}


func probe(kind: String, stage: String, style := "", line := Line, n := 17) -> Array:
	var host := Probe.new()
	host.kind = kind
	host.stage = stage
	host.frame = make_frame(n,style)
	var reader := Reader.new(model)
	var ledger := Meter.new() if style == "ledger" else null
	if ledger != null:
		ledger.reset(1)
	if not reader.configure(Verbs, [], 300,ledger):
		push_error("config")
	var book := Veto.new() if style == "veto" else Reader.Glossary.new()
	var terms := ["copper panel hinge","zinc cabinet"]
	for item: Dictionary in host.frame.items:
		if style == "partial" and item.id != "switch_0":
			continue
		terms.append(item.label)
		terms.append_array(item.names)
	if not book.load_nouns(terms, ["copper panel"] if style == "shared" else []):
		push_error("terms")
	if style != "no_book":
		reader.set_glossary(book)
	if style == "scene" and not reader.prepare_scene(host.frame):
		push_error("scene")
	if style == "prepared" and not reader._live.prepare(host.frame.items):
		push_error("prepared")
	var port := Port.new(reader,host.frame.actor,host.look,host.gate,host.apply,30)
	host.port = port
	if style == "offer":
		if not port.offer("unlock",0):
			push_error("offer")
	elif style == "topic":
		port.ask("inspect fixture 2",0)
	if stage == "before":
		host.change()
	var draft := port.begin(1)
	if stage == "submit":
		host.change()
	var shown := port.submit(draft,line,2)
	var late := port.submit(draft,line,3)
	# Probe for residual temporary state on a successful or failed read.
	var scope: Variant = reader._live.get("_dialogue_read")
	if scope != null and not scope.is_empty():
		push_error("reading retained")
	if stage == "confirm":
		host.change()
	var accepted := port.confirm(shown,4)
	if stage == "settle":
		host.change()
	var settled := port.settle(shown,5)
	var twice := port.settle(shown,6)
	if host.writes > 1 or twice or late.route != "stale":
		push_error("replay")
	if kind in Changes and stage in ["submit","observe"] and (shown.route != "stale" or host.writes):
		push_error("stale "+kind+" "+stage+" "+style)
	if kind in Changes and stage != "before" and host.writes:
		push_error("write after drift "+kind+" "+stage)
	var extra := 0
	if style == "veto":
		extra = book.calls
		if book.got_copy:
			push_error("veto got copy")
	if ledger != null and ledger.got_copy:
		push_error("ledger got copy")
	if style not in ["frozen","prepared","part_frozen"] and host.frame.items.size() > 0:
		var x: Dictionary = host.frame.items[0]
		if host.frame.is_read_only() or host.frame.items.is_read_only() or x.is_read_only() or x.names.is_read_only() or x.verbs.is_read_only():
			push_error("host mutated")
	port.stop()
	host.port = null
	return [kind,stage,style,n,draft != null,shown.route,shown.reason,shown.verb,shown.target,accepted,settled,twice,host.reads,host.gates,host.writes,extra,reader.has_prepared_scene()]


func _init() -> void:
	model = Reader.Head.new()
	if not model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		push_error("head")
	var out := []
	for style: String in ["","scene"]:
		for stage: String in ["before","submit","observe","confirm","guard_confirm","settle","guard_settle"]:
			for kind: String in Changes + Controls + ["lost_ack"]:
				out.append(probe(kind,stage,style))
		for kind: String in ["book","epoch"]:
			for stage: String in ["observe","submit","confirm","settle"]:
				out.append(probe(kind,stage,style))
	for style: String in ["fold","collision","forbidden","optional","typed","no_book","partial","shared","topic","offer","veto","ledger","frozen","prepared","part_frozen"]:
		for line: String in [Line,"解锁开关0","copper panel","cancel","unlock copper panel hinge","unlock zinc cabinet"]:
			for n: int in [4,6,7,16,65,128]:
				out.append(probe("unchanged","submit",style,line,n))
		if style == "part_frozen":
			out.append(probe("alias","submit",style))
			out.append(probe("alias","guard_confirm",style))
	print("REPORT:", JSON.stringify(out))
	quit()
