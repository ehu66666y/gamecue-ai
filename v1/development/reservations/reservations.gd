extends SceneTree

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Port := preload("res://addons/gamecue_reader/dialogue_port.gd")
const VERBS := {"mark": ["mark"], "paint": ["paint"]}
const NOUNS := ["tinspool", "rusktray", "mintwheel", "steelbox", "pinkspool", "raincase"]

var head := Reader.Head.new()
var book := Reader.Glossary.new()
var world: Reader.Live.Ledger
var ports := {}
var views := {}
var owner := {}
var draft: Port.Draft
var shared := false
var swapped := false
var generation := 1
var events := []
var op := ""
var hook := ""


func item(id: String, label: String, names: Array, gen := 1) -> Dictionary:
	return {"id": id, "generation": gen, "label": label, "names": names,
		"verbs": ["mark", "paint"], "tags": [], "distance": 0, "alignment": 0}


func observe(actor: String) -> Dictionary:
	if op in ["begin", "offer"]:
		events.append("read")
	return {"actor": actor, "revision": 1, "items": [
		item("a", "steelbox" if shared else "tinspool", ["raincase" if swapped else "pinkspool"], generation),
		item("b", "steelbox" if shared else "rusktray", ["pinkspool" if swapped else "raincase"]),
		item("c", "mintwheel", [])]}


func status(ok: bool) -> String:
	return "yes" if ok else "no"


func callback(action: Dictionary, phase: String) -> void:
	if action.actor == "owner":
		owner = action
	if hook == "cancel-" + phase:
		var cancelled := world.cancel(owner.actor, owner.token, action.tick)
		events.append("cancel/" + status(not cancelled.is_empty()))
	if hook == "stop-" + phase or (hook == "stop-self" and phase == "guard"):
		var who: String = action.actor if hook == "stop-self" else "owner"
		ports[who].stop()
		events.append("stop/" + who)


func check(action: Dictionary) -> String:
	callback(action, "guard")
	return ""


func apply(action: Dictionary) -> bool:
	callback(action, "effect")
	events.append("write/%s/%s/%s/%d" % [action.actor, action.verb, action.target, action.generation])
	return true


func run_step(s: Array) -> String:
	op = s[0]
	var tick := int(s[1])
	var port: Port = ports[s[2]]
	var slot: String = s[3]
	var arg: String = s[4]
	hook = arg if op in ["confirm", "settle"] else ""
	var view: Dictionary
	match op:
		"ask": view = port.ask(arg, tick)
		"previous": view = port.revisit_previous(tick)
		"first": view = port.revisit_first(tick)
		"submit": view = port.submit(draft, arg, tick)
		"begin":
			draft = port.begin(tick)
			return status(draft != null)
		"offer": return status(port.offer("mark", tick))
		"confirm": return status(port.confirm(views[slot], tick))
		"settle": return status(port.settle(views[slot], tick))
		"advance": world.advance(tick); return "ok"
		"respawn": generation += 1; return "ok"
		"swap-aliases": swapped = true; return "ok"
		"state":
			if port.pending().is_empty():
				return "inconsistent" if port.is_running() else "idle"
			return "running" if port.is_running() else "preview"
		_: return "unknown operation " + op
	views[slot] = view
	if view.reason == "timeout":
		return "timeout"
	if view.route == "preview":
		return "preview/" + view.verb + "/" + view.target
	return "hold" if view.route == "none" else view.route


func run_case(plan: Dictionary) -> Array:
	world = Reader.Live.Ledger.new()
	shared = plan.shared
	swapped = false
	generation = 1
	draft = null
	owner = {}
	views.clear()
	ports.clear()
	if not world.reset(1):
		return [["ledger reset failed"]]
	for actor in ["owner", "partner"]:
		var reader := Reader.new(head)
		if not reader.configure(VERBS, [], int(plan.ttl), world):
			return [["reader configuration failed"]]
		reader.set_glossary(book)
		var port := Port.new(reader, actor, observe.bind(actor), check, apply, int(plan.window))
		if not port.configure_edits(8):
			return [["invalid edit limit"]]
		ports[actor] = port
	var trace := []
	for step in plan.steps:
		events = []
		events.push_front(run_step(step))
		trace.append(events)
	for port in ports.values():
		port.stop()
	return trace


func _initialize() -> void:
	if not head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")) \
			or not book.load_nouns(NOUNS):
		quit(1)
		return
	var plans: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://plans.json"))
	var results := {}
	for key in plans:
		results[key] = run_case(plans[key])
	var file := FileAccess.open("res://trace.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(results))
	file.close()
	quit()
