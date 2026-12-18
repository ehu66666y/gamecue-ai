extends RefCounted
## One row of cells. The player can take control between any two moves.

const Motion := preload("res://addons/gamecue_reader/motion_port.gd")
const GATE := 3
var cell := 0
var auto_direction := 0
var writes := 0
var brakes := 0
var verifications := 0
var visible := true
var permitted := true
var revision := 1
var generation := 1
var actor: String


func _init(actor_id := "courier") -> void:
	actor = actor_id


func connect_actor(model: Motion.Reader.Head, world: Motion.Ledger) -> Motion:
	var glossary := Motion.Reader.Glossary.new()
	if not glossary.load_nouns(["gate", "大门"]):
		return null
	return Motion.new(self, model, world, actor, ["walk to", "前往"], glossary, [], 30)


func observe() -> Dictionary:
	var gate := {"id": "gate", "generation": generation, "label": "gate", "verbs": ["walk"],
			"names": ["大门"], "tags": [], "distance": 0, "alignment": 0}
	return {"actor": actor, "revision": revision, "items": [gate] if visible and permitted else []}


func allowed(goal: Dictionary) -> bool:
	return goal.actor == actor and goal.verb == "walk" and goal.target == "gate" and \
			goal.generation == generation and permitted and visible


func move(_goal: Dictionary, can_write: Callable) -> Motion.Progress:
	var direction := signi(GATE - cell)
	if direction == 0 or not can_write.call():
		return Motion.Progress.FAILED
	auto_direction = direction
	cell += direction
	writes += 1
	return Motion.Progress.ARRIVED if cell == GATE else Motion.Progress.MOVED


func halt() -> bool:
	brakes += 1
	auto_direction = 0
	return auto_direction == 0


func verify(goal: Dictionary) -> bool:
	verifications += 1
	return allowed(goal) and cell == GATE and auto_direction == 0
