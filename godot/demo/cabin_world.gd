extends Node2D
## A small host adapter shared by the playable room and deterministic tests.
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Match := preload("res://addons/gamecue_ai/affordances.gd")
const Point := preload("res://addons/gamecue_ai/smart_object.gd")
const HOME := 458.0
const DEMO := "mei"
const FLOOR_Y := 306.0

var book := Ledger.new()
var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/cabin.json"))
var objects := {}
var inventory := []
var lit := false
var locked := false
var wet := true
var crate := false
var occluded := false
var focus := ""
var tick := 0
var epoch := 0
var body := CharacterBody2D.new()
var obstacle := StaticBody2D.new()
var current := {}
var returning := false
var facing := 1.0
var stride := 0.0
var moving := false
var en := false
var variant := false
var model_used := false
var _token := ""
var _seq := 0


func _ready() -> void:
	body.collision_layer = 0
	body.collision_mask = 2
	obstacle.collision_layer = 0
	obstacle.collision_mask = 0
	obstacle.position = Vector2(748, FLOOR_Y)
	for node in [body, obstacle]:
		var collider := CollisionShape2D.new()
		collider.shape = RectangleShape2D.new()
		collider.shape.size = Vector2(20 if node == body else 60, 28)
		node.add_child(collider)
		add_child(node)
	restore({})


func place(id: String, x: float, tags: Array, verbs: Array, label: String, aliases: Array = []) -> void:
	if objects.has(id):
		objects[id].queue_free()
	var item := Point.new()
	item.object_id = id
	item.position = Vector2(x, FLOOR_Y)
	item.verbs.assign(verbs)
	item.tags.assign(tags)
	item.names.assign(aliases)
	item.description = label
	add_child(item)
	objects[id] = item


func _key(color: String) -> String:
	return ("loft." if variant else "cabin.") + color


func umbrella(color: String) -> void:
	var red := color == "red"
	var x := 158.0 if red != variant else 303.0
	var label := "Red umbrella" if red else "Blue umbrella"
	if not en:
		label = "红色雨伞" if red else "蓝色雨伞"
	place(_key(color), x, ["rain", "umbrella", color], ["bring"], label,
		["red umbrella", "红伞"] if red else ["blue umbrella", "蓝伞"])
	if red and not variant:
		objects[_key(color)].tags.append("cabinet")
	objects[_key(color)].search_label = label + (" · portable rain cover for wet weather" if en else " · 雨具，下雨天带着出门可以遮雨防水")


func save_state() -> Dictionary:
	return {"version": 1, "variant": variant, "inventory": inventory.duplicate(), "lit": lit,
		"wet": wet, "locked": locked, "crate": crate}


func restore(save: Dictionary) -> bool:
	if not save.is_empty():
		if save.get("version") != 1 or not save.get("inventory") is Array:
			return false
		for field in ["variant", "lit", "wet", "locked", "crate"]:
			if not save.get(field) is bool:
				return false
		var seen := []
		for id in save.inventory:
			var prefix := "loft." if save.variant else "cabin."
			if id not in [prefix + "red", prefix + "blue"] or id in seen:
				return false
			seen.append(id)
	epoch += 1
	book.reset(epoch)
	_seq += 1
	for item in objects.values():
		item.queue_free()
	objects.clear()
	inventory = save.get("inventory", []).duplicate()
	locked = save.get("locked", false)
	wet = save.get("wet", true)
	lit = save.get("lit", false)
	variant = save.get("variant", false)
	set_crate(save.get("crate", false))
	occluded = false
	focus = ""
	current = {}
	_token = ""
	tick = 0
	returning = false
	moving = false
	model_used = false
	stride = 0
	body.position = Vector2(HOME, FLOOR_Y)
	for color in ["red", "blue"]:
		umbrella(color)
	place("wood", 622, ["firewood"], ["warm"], "Firewood" if en else "木柴")
	place("exit", 897, ["exit"], ["visit"], "Front door" if en else "门口")
	return true


func set_crate(on: bool) -> void:
	crate = on
	obstacle.collision_layer = 2 if on else 0


func _seen(id: String) -> bool:
	return objects.has(id) and is_instance_valid(objects[id]) and objects[id].is_inside_tree() and not objects[id].is_queued_for_deletion() and objects[id].enabled and objects[id].is_visible_in_tree() and id not in inventory and not (occluded and id == _key("red"))


func snapshot(actor := DEMO) -> Dictionary:
	var visible := []
	for id in objects:
		if _seen(id):
			var item: Dictionary = objects[id].sample(Vector2(HOME, FLOOR_Y - 110), Vector2.ZERO, 1200)
			if not item.is_empty():
				# Picking an object on screen supplies an unambiguous pointing ray.
				item.alignment = 1.0 if id == focus else 0.0
				visible.append(item)
	return book.observe(actor, tick, visible, [{"direction": "right", "level": "faint"}], 900)


func cancel() -> Dictionary:
	_seq += 1
	moving = false
	returning = false
	if not _token.is_empty():
		current = book.cancel(DEMO, _token, tick)
		_token = ""
	return current


func ask(input: String, client: Node = null, require_choice := false) -> Dictionary:
	cancel()
	var serial := _seq
	var frame := snapshot()
	if frame.is_empty():
		current = {"state": "none", "reason": "invalid"}
		return current
	_token = frame.token
	model_used = false
	var plan := Match.resolve(frame, input, recipe)
	if focus != "" and not frame.objects.has(focus) and plan.state != "none" and Match._any(input.to_lower(), recipe.point):
		plan = {"state":"none", "reason":"unavailable"}
	if plan.state == "search" and client != null:
		current = {"state": "thinking"}
		var started := Time.get_ticks_msec()
		var ids := await Match.shortlist(frame, input, plan, client)
		if not is_inside_tree() or serial != _seq:
			return {}
		if not ids.is_empty() and Time.get_ticks_msec() - started <= 250:
			model_used = true
			plan.ids = ids
	if plan.state == "none":
		book.cancel(DEMO, _token, tick)
		_token = ""
		current = plan
		return current
	if plan.state == "search" and not model_used:
		book.cancel(DEMO, _token, tick)
		_token = ""
		current = {"state": "none", "reason": "unknown"}
		return current
	current = book.propose(DEMO, _token, tick, plan.verb, plan.ids, model_used or require_choice)
	if current.get("state") == "preview":
		_look(current.target)
	return current


func _look(target: String) -> void:
	if _seen(target):
		facing = signf(objects[target].position.x - body.position.x)


func choose(id: String) -> Dictionary:
	# An explicit answer on a later tick starts a fresh preview. First let
	# the old offer validate expiry and membership. Never extend a preview,
	# a pending review or an executing receipt in place.
	var fresh: bool = current.get("state") == "clarify" and tick > int(current.get("tick", tick))
	var result := book.choose(DEMO, _token, tick, id)
	if result.is_empty():
		return {}
	if fresh:
		cancel()
		if not _seen(id) or objects[id].generation != result.generation or result.verb not in objects[id].verbs:
			return {}
		var frame := snapshot()
		if frame.is_empty():
			return {}
		_token = frame.token
		if not frame.objects.has(id) or frame.objects[id].generation != result.generation:
			cancel()
			return {}
		result = book.propose(DEMO, _token, tick, result.verb, [id])
		if result.is_empty():
			cancel()
			return {}
	current = result
	_look(id)
	return result


func guard(cmd: Dictionary) -> Variant:
	if not _seen(cmd.target):
		return null
	var item: Node2D = objects[cmd.target]
	if item.generation != cmd.generation or cmd.verb not in item.verbs:
		return "changed"
	if locked and "red" in item.tags:
		return "locked"
	if cmd.verb == "warm":
		if lit:
			return "already"
		if wet:
			return "wet"
	return ""


func confirm() -> Dictionary:
	var result := book.confirm(DEMO, _token, tick, guard)
	if not result.is_empty():
		current = result
		returning = false
	return result


func _effect(cmd: Dictionary) -> bool:
	var near: bool = absf(body.position.x - objects[cmd.target].position.x) < 0.5
	match cmd.verb:
		"bring":
			if not returning or absf(body.position.x - HOME) > 0.5:
				return false
			inventory.append(cmd.target)
			return inventory.count(cmd.target) == 1
		"warm":
			lit = near and not wet
			return lit
		"visit":
			return near
	return false


func step(delta: float) -> void:
	tick += 1
	moving = false
	for expired in book.advance(tick):
		if expired.token == _token:
			current = expired
			_token = ""
			_seq += 1
	if current.get("state") != "running":
		return
	var reason: Variant = guard(current)
	if reason != "":
		current = book.fail(DEMO, _token, tick, reason if reason is String else "unavailable")
		return
	var x: float = HOME if returning else objects[current.target].position.x
	var dx := x - body.position.x
	if absf(dx) > 0.25:
		facing = signf(dx)
		var travel := facing * minf(absf(dx), 210.0 * delta)
		var hit := body.move_and_collide(Vector2(travel, 0))
		if hit:
			current = book.fail(DEMO, _token, tick, "crate" if hit.get_collider() == obstacle else "path")
			return
		moving = true
		stride += absf(travel) * 0.115
		return
	if current.verb == "bring" and not returning:
		returning = true
		return
	current = book.settle(DEMO, _token, tick, guard, _effect)
	returning = false
