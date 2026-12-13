extends SceneTree
## Headless, offline simulator for reviewed JSON traces. Run from source, never via eval.
const World := preload("res://demo/cabin_world.gd")
var world := World.new()
var slot := {}
var spent := 0


func _initialize() -> void:
	_play.call_deferred()


func _play() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path() or not args[0].ends_with(".json"):
		quit(2)
		return
	var source := FileAccess.open(args[0],FileAccess.READ)
	if source == null or source.get_length() > 1048576:
		quit(2)
		return
	var trace: Variant = JSON.parse_string(source.get_as_text())
	if not trace is Array or trace.is_empty() or trace.size() > 512:
		quit(2)
		return
	root.add_child(world)
	var results := []
	for entry in trace:
		await physics_frame
		if not entry is Array or entry.size() != 2 or not entry[0] is String or not await _command(entry[0], entry[1]):
			printerr("Invalid command at ",results.size())
			quit(2)
			return
		var live := []
		for id in world.objects:
			if world._seen(id):
				live.append([id,world.objects[id].generation])
		results.append({"tick":world.tick,"epoch":world.epoch,"observed":live,
			"result":world.current.duplicate(true),"x":world.body.position.x,"world":world.save_state()})
	print("GAMECUE_TRACE ",JSON.stringify(results))
	quit()


func _command(op: String, arg: Variant) -> bool:
	match op:
		"ask":
			if not arg is String or arg.length() > 256:
				return false
			await world.ask(arg)
		"choose","point":
			if not arg is String or not world._seen(arg):
				return false
			if op == "choose":
				return not world.choose(arg).is_empty()
			world.focus = arg
		"locked","wet","crate","occluded":
			if not arg is bool:
				return false
			match op:
				"crate": world.set_crate(arg)
				"locked": world.locked = arg
				"wet": world.wet = arg
				"occluded": world.occluded = arg
		"respawn":
			if arg not in ["red","blue"]:
				return false
			world.umbrella(arg)
		"step":
			if not (arg is int or arg is float) or not is_finite(arg) or arg < 1 or arg > 3600 or floor(arg) != arg:
				return false
			spent += int(arg)
			if spent > 36000:
				return false
			for i in int(arg):
				world.step(1.0/60)
		"confirm","cancel","save","load":
			if arg != null:
				return false
			match op:
				"confirm": return not world.confirm().is_empty()
				"cancel": world.cancel()
				"save": slot = world.save_state()
				"load": return not slot.is_empty() and world.restore(slot)
		_:
			return false
	return true
