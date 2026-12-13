extends RefCounted
## Optional vignette. One spare bundle, a straight corridor and a story boundary at x=855.
const World := preload("res://demo/cabin_world.gd")
const Approach := preload("res://addons/gamecue_ai/approach.gd")
var path := Approach.new()
var receipt := {}
var w: World
var delivered := false
var _origin := 0.0
var _epoch := 0
var _generation := 0
var _destination := 0.0
var _clock := 0
var _token := ""


func active() -> bool:
	return _token != ""


func begin(world: World) -> bool:
	if active():
		cancel()
	w = world
	w.cancel()
	if _epoch != w.epoch:
		delivered = false
		path = Approach.new()
		_epoch = w.epoch
	receipt = {}
	_origin = w.body.position.x
	_clock = roundi(w.tick*1000.0/Engine.physics_ticks_per_second)
	if delivered or not w._seen("exit") or _origin >= 795.0 or w.crate:
		return false
	# Simulate two high-level inputs from the scene. A cold guest looks back at Mei.
	var cues := [{"cue":"need","subject":"guest","ms":_clock-800,"visible":true},
		{"cue":"look_back","subject":"guest","ms":_clock,"visible":true}]
	if not path.suggest(cues,_clock,3000):
		return false
	_generation = w.objects.exit.generation
	_destination = w.objects.exit.position.x
	if not path.begin(_epoch,_clock,_destination-_origin,855.0-_origin,60.0,true):
		return false
	var frame := w.book.observe(w.DEMO,w.tick,[{"id":"camp.bundle","label":"Camp bundle","verbs":["deliver"],"tags":["spare"],"distance":_destination-_origin,"names":[],"alignment":1.0,"generation":_generation}],[],900)
	if frame.is_empty():
		return false
	_token = frame.token
	w.book.propose(w.DEMO,_token,w.tick,"deliver",["camp.bundle"])
	receipt = w.book.confirm(w.DEMO,_token,w.tick,_guard)
	if receipt.get("state") != "running":
		_token = ""
		return false
	w.current = {"state":"camp"}
	w.facing = 1
	return true


func _guard(command: Dictionary) -> String:
	if _epoch != w.epoch or delivered or command.generation != _generation or not w._seen("exit") or w.objects.exit.generation != _generation or w.objects.exit.position.x != _destination:
		return "changed"
	return "crate" if w.crate else ""


func _handoff(_command: Dictionary) -> bool:
	if delivered or path.state != "arrived" or absf(w.body.position.x-_destination)>0.01:
		return false
	delivered = true
	return true


func cancel() -> void:
	if active():
		path.cancel()
		receipt = w.book.cancel(w.DEMO,_token,w.tick)
		_token = ""
		w.current = {"state":"cancelled","reason":"cancelled"}
		w.moving = false


func advance(delta: float) -> void:
	if not active():
		return
	if w.epoch != _epoch or not w.book.receipt(w.DEMO,_token).is_empty():
		cancel()
		return
	var distance := w.body.position.x - _origin
	var now := roundi(w.tick*1000.0/Engine.physics_ticks_per_second)
	var step := path.step(w.epoch,now,distance,delta*170.0,_guard(receipt) == "")
	if path.state == "cancelled" or (step>0 and w.body.move_and_collide(Vector2(step,0))):
		receipt = w.book.fail(w.DEMO,_token,w.tick,"path")
	elif path.state == "arrived":
		receipt = w.book.settle(w.DEMO,_token,w.tick,_guard,_handoff)
	else:
		w.moving = step > 0
		w.stride += step*0.115
		w.facing = -1.0 if path.state == "boundary" else 1.0
		return
	_token = ""
	w.current = {"state":"delivered" if delivered else "failed","reason":receipt.get("reason","path")}
