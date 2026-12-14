extends SceneTree
## Learning example. All text and labels in this room are public, authored fixtures.

const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Perception := preload("res://addons/gamecue_ai/perception.gd")
const Coordinator := preload("res://addons/gamecue_ai/review_coordinator.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Scene := preload("res://addons/gamecue_ai/scene_reference.gd")
const Attributes := preload("res://addons/gamecue_ai/attribute_evidence.gd")
const Client := preload("res://addons/gamecue_ai/review_client.gd")

var world := Ledger.new()
var eyes := Perception.new("guide", 1)
var turns := Coordinator.new()
var visible := [
	{"id": "bay.a", "generation": 1, "label": "Blue terminal at window", "verbs": ["scan"],
		"tags": ["blue"], "names": ["terminal"], "distance": 2, "alignment": 0},
	{"id": "bay.b", "generation": 1, "label": "Amber terminal at door", "verbs": ["scan"],
		"tags": ["amber"], "names": ["terminal"], "distance": 2, "alignment": 0},
]
var tick := 0
var notes := []
var failed := false


func observe() -> Dictionary:
	tick += 1
	var sights := visible.map(func(item): return Perception.sight(item))
	return eyes.sample("guide", 1, 1, tick, tick, sights, visible)


func encode(text: String) -> Array:
	return [1, 2 if "window" in text else 0, 2 if "door" in text else 0]


func guard(action: Dictionary) -> String:
	for item in visible:
		if action.actor == "guide" and action.verb == "scan" and action.target == item.id \
				and action.generation == item.generation and action.verb in item.verbs:
			return ""
	return "unavailable"


func record(action: Dictionary) -> bool:
	notes.append(action.target)
	return notes.back() == action.target


## Godot builds the turn context from frame.actor, frame.revision and frame.items.
## An empty result belongs to an obsolete turn. Keep the latest UI intact.
func propose(input: String, encoder: Callable, service: Client = null, approved_text := "") -> Dictionary:
	var frame := observe()
	var local := turns.ask(input, frame)
	var ids := turns.candidate_ids()
	if local.get("route") != "clarify" or ids.size() < 2:
		return local
	var offered: Array = frame.items.filter(func(item): return item.id in ids)
	var options := offered.map(func(item): return {"target": item.id, "label": item.label})
	if approved_text.strip_edges().is_empty():
		service = null
	var q := turns.begin_review(local, frame, approved_text if service else input, "en", options, 3000)
	if q.is_empty():
		return turns.current()

	# Each fixture has one visible color tag. Preserve the original choice order.
	var rows := []
	var vectors := []
	for choice in q.choices:
		rows.append(Scene.publish(q, choice, [offered[choice.rank - 1].tags]))
		vectors.append(encoder.call(choice.label))
	var color := Attributes.vote(q, rows, ["terminal"], ["scan"])
	var location := Plan.cosines(q, "location", encoder.call(q.text), vectors, 9000, 1000)
	var pending_turn: int = turns.current().turn
	var reply := await turns.decide(q, [color, location], service)
	if turns.current().get("turn") != pending_turn:
		return {}
	return turns.finish(q, reply, observe())


# Stand-in for the broker. No model or socket is used.
class ExampleReviewer extends Client:
	var calls := 0

	func review(payload: Dictionary) -> Dictionary:
		calls += 1
		await get_tree().process_frame
		for choice in payload.choices:
			if choice.rank == 1: # Echo the rank hint solely to exercise the callback.
				return {"id": payload.id, "revision": payload.revision, "decision": "preview",
						"choiceId": choice.id, "source": "gguf", "reason": "ok"}
		return {}


func check(ok: bool, message: String) -> void:
	if ok:
		print(message)
	else:
		failed = true
		printerr("Failed ", message)


func _initialize() -> void:
	run.call_deferred()


# Scripted UI events. In a game bind confirm to a fresh player press on the displayed preview.
func run() -> void:
	if not world.reset(1) or not turns.configure(world, eyes, {"scan": ["scan"]}, true):
		quit(1)
		return
	var fake := ExampleReviewer.new()
	root.add_child(fake)
	var full_line := "Scan the amber terminal at the door"
	var shown := await propose(full_line, encode, fake, full_line)
	check(shown.can_confirm and shown.target == "bay.b" and shown.reason == "consensus" and fake.calls == 0,
			"Local agreement -> amber preview, no service call")
	check(turns.ask("stop", observe()).route == "cancel" and not turns.confirm(shown.token, observe(), guard) \
			and not turns.settle(shown.token, observe(), guard, record) and notes.is_empty(),
			"Stop -> old receipt rejected")

	var short_line := "Scan the amber terminal"
	var missing := await propose(short_line, encode)
	var private_turn := await propose(short_line, encode, fake)
	check(missing.route == "clarify" and missing.reason == "unavailable" and not missing.can_confirm \
			and private_turn.route == "clarify" and not private_turn.can_confirm and fake.calls == 0,
			"Missing service or permission -> clarify")
	var reviewed := await propose(short_line, encode, fake, short_line)
	check(reviewed.can_confirm and reviewed.target == "bay.b" and reviewed.reason == "reviewed" \
			and fake.calls == 1 and notes.is_empty(), "Offline callback -> amber preview only")
	check(turns.confirm(reviewed.token, observe(), guard) and notes.is_empty() \
			and turns.settle(reviewed.token, observe(), guard, record) \
			and not turns.settle(reviewed.token, observe(), guard, record) and notes == ["bay.b"],
			"Simulated player confirmation -> one note, replay rejected")
	var obscured := await propose(full_line, encode)
	visible = [visible[0]]
	check(obscured.can_confirm and not turns.confirm(obscured.token, observe(), guard) and notes.size() == 1,
			"Target leaves view -> confirmation rejected")
	quit(1 if failed else 0)
