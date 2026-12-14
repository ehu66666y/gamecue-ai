extends SceneTree
## Drive the live cabin ledger, character, inventory and save snapshot without a model.
const World := preload("res://demo/cabin_world.gd")
const Scoped := preload("res://demo/scoped_session.gd")
const DT := 1.0 / 60.0

var room := World.new()
var host: Scoped
var checks := 0
var failures := 0
var frames := 0
var stale_clicks := 0
var verified_actions := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label, " | receipt=", room.current, " at=", room.body.position,
			" save=", room.save_state(), " decision=", host.trace.get("decision"),
			" reason=", host.trace.get("reason"))


func _reset(english: bool) -> void:
	room.en = english
	_check(room.restore({"version": 1, "variant": false, "inventory": [], "lit": false,
		"wet": false, "locked": false, "crate": false}), "restore cabin")
	host.setup(room)


func _step() -> void:
	room.step(DT)
	host.poll()
	frames += 1


func _world_state() -> Array:
	return [room.body.position, room.save_state()]


func _quiet(count: int, label: String, before: Array) -> void:
	var stayed: bool = _world_state() == before and not room.moving and room.current.get("state") != "running"
	for i in count:
		_step()
		if _world_state() != before or room.moving or room.current.get("state") == "running":
			stayed = false
	_check(stayed, label)


func _choose() -> void:
	await host.ask("Bring an umbrella" if room.en else "递给我一把伞")
	_check(room.current.get("state") == "clarify" and not host.can_confirm(), "two visible umbrellas")


func _preview(text: String, target: String) -> String:
	var before := _world_state()
	await host.ask(text)
	_check(room.current.get("state") == "preview" and room.current.get("target") == target
		and host.can_confirm(), "confirmable preview for " + text)
	_quiet(20, "preview leaves the cabin unchanged while waiting for a click", before)
	return room.current.get("token", "")


# The player button uses the same gate and confirmation path as the live cabin.
func _click() -> void:
	if host.can_confirm():
		host.clear()
		room.confirm()


func _stale_click(token: String, label: String) -> void:
	stale_clicks += 1
	var receipt := room.book.confirm(room.DEMO, token, room.tick, room.guard)
	var active: bool = room.current.get("token") == token and room.current.get("state") == "running"
	_check(token != "" and not active and receipt.get("state") not in ["preview", "running", "succeeded"], label)


func _withdrawals() -> void:
	for row in [[false, "不用给我拿了，多谢，我自己带了。"],
			[false, "刚才那事就作罢吧。"],
			[false, "先搁着吧，我用不着了。"],
			[true, "Thanks, but I'm all set now."],
			[true, "Leave it be. I can manage."],
			[true, "Let's drop the umbrella request."]]:
		_reset(row[0])
		await _choose()
		var old := await _preview("Blue" if room.en else "拿蓝伞", "cabin.blue")
		var before := _world_state()
		await host.ask(row[1])
		_check(room.current.get("state") == "cancelled" and not host.can_confirm(), "withdraw " + row[1])
		_click()
		_stale_click(old, "withdrawal revokes the original receipt")
		_quiet(195, "withdrawal prevents both movement and delivery", before)


func _stop_running() -> void:
	for row in [[false, "立刻停下"], [true, "Stop right there, please."]]:
		_reset(row[0])
		var old := await _preview("Walk to the door" if room.en else "走到门口", "exit")
		_click()
		for i in 16:
			_step()
		_check(room.current.get("state") == "running" and room.moving
			and room.body.position.x > room.HOME, "walking before the interruption")
		var at_stop := _world_state()
		await host.ask(row[1])
		_check(room.current.get("state") == "cancelled" and not room.moving and not host.can_confirm()
			and _world_state() == at_stop, "stops immediately for " + row[1])
		_click()
		_stale_click(old, "stopped walk cannot be resumed by a delayed click")
		_quiet(180, "stopped walk never reaches the doorway", at_stop)


func _revisions_and_clicks() -> void:
	_reset(false)
	await _choose()
	var first := await _preview("拿蓝伞", "cabin.blue")
	var second := await _preview("改成红伞，麻烦了。", "cabin.red")
	var third := await _preview("改拿蓝伞吧。", "cabin.blue")
	var before := _world_state()
	_check(first != second and first != third and second != third, "A to B to A issues three receipts")
	_stale_click(first, "choosing blue again does not revive the first blue receipt")
	_stale_click(second, "previous red receipt cannot run")
	host.composing = true
	_check(not host.can_confirm(), "confirmation disabled while editing a reply")
	_click()
	_quiet(28, "typing-time click leaves the room and save unchanged", before)
	host.composing = false
	_check(host.can_confirm() and room.current.get("token") == third, "latest valid preview remains intact")
	_click()
	_click()
	for i in 100:
		_step()
	var saved := room.save_state()
	var succeeded: bool = room.current.get("state") == "succeeded" and room.current.get("token") == third \
		and room.inventory == ["cabin.blue"] and saved.inventory == ["cabin.blue"] and not saved.lit \
		and room.body.position == Vector2(room.HOME, room.FLOOR_Y)
	_check(succeeded, "explicit confirmation delivers only the final item once and records it in the save")
	verified_actions += int(succeeded)
	var complete := _world_state()
	_click()
	_quiet(95, "further clicks after completion have no effect", complete)


func _revoked_authority() -> void:
	for change in ["hidden", "replaced", "locked", "wet", "expired"]:
		_reset(true)
		var old := ""
		if change == "wet":
			old = await _preview("Light the stove", "wood")
		else:
			await _choose()
			old = await _preview("Red", "cabin.red")
		match change:
			"hidden":
				room.objects["cabin.red"].hide()
			"replaced":
				var generation: int = room.objects["cabin.red"].generation
				room.umbrella("red")
				_check(room.objects["cabin.red"].generation != generation, "replacement keeps ID but changes generation")
			"locked":
				room.locked = true
			"wet":
				room.wet = true
			"expired":
				_quiet(901, "letting the preview expire never applies an effect", _world_state())
		var before := _world_state()
		_check(not host.can_confirm(), "preview no longer confirmable when " + change)
		_click()
		_stale_click(old, "ledger also refuses the receipt when " + change)
		_quiet(195, "revoked receipt produces no movement, inventory or fire", before)


func _reported_speech() -> void:
	for row in [[false, "她说‘给我红伞’，我只是转述。"],
			[false, "我刚才听她问：“能把蓝伞递给我吗？”"],
			[false, "朋友留言，说想让你去门口看看。"],
			[true, "His note reads: light the stove before dusk."],
			[true, "I told my sister, ‘bring me the blue umbrella.’"],
			[true, "If she asked you to fetch the red umbrella, would you do it?"]]:
		_reset(row[0])
		await _choose()
		var before := _world_state()
		await host.ask(row[1])
		_check(not host.can_confirm() and room.current.get("state") not in ["preview", "running"],
			"reported speech does not authorize an action " + row[1])
		_click()
		_quiet(195, "reported speech leaves movement and save unchanged", before)


func _confirmed_fire() -> void:
	_reset(true)
	await _preview("Light the stove", "wood")
	_click()
	for i in 65:
		_step()
	var saved := room.save_state()
	var succeeded: bool = room.current.get("state") == "succeeded" and room.lit and saved.lit \
		and room.body.position == room.objects.wood.position and saved.inventory.is_empty()
	_check(succeeded, "explicit confirmation reaches the dry wood and records the fire in the save")
	verified_actions += int(succeeded)


func _run() -> void:
	var baseline := "--scoped" in OS.get_cmdline_user_args()
	var path := "res://demo/scoped_session.gd" if baseline else "res://demo/grounded_session.gd"
	var implementation := load(path) as GDScript
	if implementation != null:
		host = implementation.new() as Scoped
	if host == null:
		printerr("Cannot load session under test ", path)
		quit(2)
		return
	root.add_child(room)
	await physics_frame
	await _withdrawals()
	await _stop_running()
	await _revisions_and_clicks()
	await _revoked_authority()
	await _reported_speech()
	await _confirmed_fire()
	host.close()
	room.queue_free()
	await process_frame
	print("GAMECUE_INTERRUPTION session=", path.get_file(), " checks=", checks, " failures=", failures,
		" simulated_frames=", frames, " stale_clicks=", stale_clicks, " verified_actions=", verified_actions)
	quit(1 if failures else 0)
