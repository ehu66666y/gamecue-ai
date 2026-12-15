extends RefCounted
## One local music channel in an in-memory game. Install no "undo" verb.

const Dialogue := preload("res://addons/gamecue_reader/dialogue_port.gd")
const Reader := Dialogue.Reader
const Undo := preload("res://addons/gamecue_reader/undo_port.gd")
var world: Undo.Ledger:
	set(value):
		if world != value and undo != null:
			stop()
		world = value
var actor: String:
	set(value):
		if actor != value and undo != null:
			stop()
		actor = value
var undo: Undo
var _commands: Dialogue
var level := 65
var revision := 1
var generation := 1
var allowed := true
var restore_allowed := true
var reversible := true


func _init(model: Reader.Head, ledger: Undo.Ledger, actor_id := "dj") -> void:
	world = ledger
	actor = actor_id
	var reader := Reader.new(model)
	var glossary := Reader.Glossary.new()
	if not reader.configure({"mute": ["mute", "静音"]}, [], 300, world) or not glossary.load_nouns(["music", "音乐"]):
		return
	reader.set_glossary(glossary)
	_commands = Dialogue.new(reader, actor, _observe, _check, _apply_and_verify)
	undo = Undo.new(world, actor, _commands.settle, _can_restore, _restore_and_verify, 30)


## Clear immediately, even if recognition later fails or returns "cancel".
func begin(tick: int) -> Dialogue.Draft:
	undo.invalidate()
	return _commands.begin(tick)


func submit(draft: Dialogue.Draft, text: String, tick: int) -> Dictionary:
	return _commands.submit(draft, text, tick)


func ask(text: String, tick: int) -> Dictionary:
	return submit(begin(tick), text, tick)


func confirm(shown: Dictionary, tick: int) -> bool:
	return _commands.confirm(shown, tick)


func settle(shown: Dictionary, tick: int) -> bool:
	return undo.settle(shown, tick)


func stop() -> void:
	undo.invalidate()
	_commands.stop()


## Every writer, including external sliders, advances this version even on A -> B -> A.
func set_level(value: int) -> bool:
	if value < 0 or value > 100 or revision == 0x7fffffffffffffff:
		return false
	level = value
	revision += 1
	return level == value


func replace_channel() -> void:
	generation += 1


func _observe() -> Dictionary:
	var music := {"id": "music", "generation": generation, "label": "music", "verbs": ["mute"],
			"names": ["音乐"], "tags": [], "distance": 0, "alignment": 0}
	return {"actor": actor, "revision": revision, "items": [music] if allowed and level > 0 else []}


func _check(a: Dictionary) -> String:
	if allowed and a.actor == actor and a.epoch == world._epoch and a.verb == "mute" and \
			a.target == "music" and a.generation == generation and level > 0:
		return ""
	return "unavailable"


func _apply_and_verify(a: Dictionary) -> bool:
	if a.state != "running" or _check(a) != "":
		return false
	var before := level
	if not set_level(0) or level != 0:
		return false
	# Only the local setting is eligible. Staging is optional.
	if reversible:
		undo.record(world, a, before, level, revision)
	return true


func _can_restore(c: Dictionary) -> bool:
	return allowed and restore_allowed and reversible and c.actor == actor and c.epoch == world._epoch and \
			c.verb == "mute" and c.target == "music" and c.generation == generation and \
			c.revision == revision and c.after == level and c.before > 0 and c.before <= 100


func _restore_and_verify(c: Dictionary, can_write: Callable) -> bool:
	# Atomic on the game thread. No yields, signals or callbacks between check and write.
	if not _can_restore(c) or not can_write.call():
		return false
	return set_level(c.before) and level == c.before and revision == c.revision + 1
