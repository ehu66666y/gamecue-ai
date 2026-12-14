extends SceneTree
## Exercise the actual scene, physics bodies and UI through the viewport.

const Scene := preload("res://glasshouse/glasshouse.tscn")
const Desk := preload("res://glasshouse/glasshouse.gd")
const L := preload("res://glasshouse/lesson.gd")
const J := preload("res://evidence/clue_journal.gd")
var app: Desk
var game: L
var checks := 0
var failures := 0
var stale_writes := 0


func _initialize() -> void:
	create_timer(80.0).timeout.connect(_timeout)
	_run.call_deferred()


func _timeout() -> void:
	printerr("Glasshouse simulation timed out")
	quit(2)


func _check(expected: bool, name: String) -> void:
	checks += 1
	if not expected:
		failures += 1
		printerr("FAIL ", name, " at tick ", game.tick, " (",game.reason,")")


func _steps(count: int) -> void:
	for i in count:
		await physics_frame


func _key(key: Key, frames := 9) -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.pressed = down
		root.push_input(event, true)
	await _steps(frames)


func _mouse(where: Vector2, down: bool) -> void:
	var move := InputEventMouseMotion.new()
	move.position = where
	move.global_position = where
	root.push_input(move, true)
	var event := InputEventMouseButton.new()
	event.position = where
	event.global_position = where
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = down
	root.push_input(event, true)


func _click(button: Button, frames := 9) -> void:
	var at := button.get_global_rect().get_center()
	_mouse(at, true)
	_mouse(at, false)
	await _steps(frames)


func _send_pair() -> void:
	await _key(KEY_V)
	_check(game.preview != 0 and game.room.held == 0 and not game.winner, "preview with no effects")
	for actor in [1, 2]:
		var shown := game.room.commands(actor).current()
		_check(shown.get("can_confirm") == true and shown.get("target") == L.IDS[game.selected] \
			and shown.get("verb") == "pick", "the displayed target agrees")
	await _key(KEY_C)
	_check(game.winner in [1, 2] and game.room.held == 1 and game.preview == 0, "one basket")
	_check(game.frames[1].tick == game.frames[2].tick and game.budget.count == 0, "one observation step")


func _private_views() -> void:
	_check(game.sees(1) and not game.sees(2) and game.blocked_rays >= 2, "lowered screen blocks real rays")
	_check(game.frames[1].items.size() == 2 and game.frames[2].items.is_empty() \
		and game.frames[2].cues.size() == 1 and game.frames[2].cues[0].kind == "sound", "private frames")
	_check(not game.submit("preview") and not game.submit("confirm", 1), "a sound gives no authority")
	var seen := game.latest_clue(1)
	await _click(app.controls.share)
	var hint := game.latest_clue(2)
	_check(hint.get("origin") == J.HINT and hint.source_actor == 1 and hint.size() == 10 \
		and hint.source_sequence == seen.sequence and hint.observed_tick == seen.observed_tick \
		and hint.expires_tick == seen.expires_tick and hint.received_tick > seen.observed_tick, "age and provenance")
	_check(not game.submit("share") and not game.submit("preview") and game.frames[2].items.is_empty() \
		and game.room.commands(2).current().is_empty(), "no target through a hint")
	await _key(KEY_S)
	_check(game.checkpoint.size() == 5 and game.checkpoint.has_all(["tick","picked","raised","mei","jun"]),
		"only the five checkpoint facts")
	await _click(app.stage_buttons[2], 5)
	_check(game.moving_blind and not game.submit("preview"), "moving screen disables preview")
	await _steps(L.SLIDE + 7)
	_check(game.sees(1) and game.sees(2) and game.latest_clue(2).origin == J.SIGHT,
		"new sight after raising the physical screen")


func _interruptions() -> void:
	await _key(KEY_V)
	var old := game.preview
	var down: Vector2 = app.controls.confirm.get_global_rect().get_center()
	_mouse(down, true)
	await _key(KEY_T)
	await _key(KEY_V)
	_mouse(down, false)
	await _steps(9)
	_check(game.selected == 1 and game.preview != 0 and game.preview != old and not game.winner \
		and not game.submit("confirm",old), "release from a replaced display")
	await _click(app.controls.confirm)
	_check(game.winner == 1 and game.room.held == 1, "first same-priority winner")
	await _click(app.stage_buttons[0])
	_check(game.selected == 0 and not game.winner and game.room.held == 0 and not game.picked,
		"clicking another fruit cancels the moving basket")
	await _send_pair()
	await _steps(L.TRAVEL - 1 - (game.tick - game._start))
	_check(game.tick - game._start == L.TRAVEL - 1, "one step before collection")
	await _key(KEY_ESCAPE)
	_check(game.reason == "stopped" and game.room.held == 0 and game.writes == 0, "last-step manual stop")
	await _send_pair()
	_check(game.winner == 2, "equal-priority turn advances on the same fruit")
	await _key(KEY_P)
	_check(not game.permitted and not game.sees(1) and not game.sees(2) and not game.winner \
		and not game.submit("preview") and game.room.held == 0, "withdraw permission in flight")
	var room := game.room
	await _key(KEY_L)
	_check(room.closed and not game.permitted and game.writes == 0 and not game.raised, "load cannot give access")
	var hint := game.latest_clue(2)
	_check(hint.get("origin") == J.HINT and hint.age == game.tick - hint.observed_tick \
		and hint.received_tick > hint.observed_tick, "the hidden actor remembers the original time")
	await _key(KEY_P)
	await _key(KEY_B, L.SLIDE+9)
	await _key(KEY_V)
	_check(game.submit("confirm",game.preview) and game.submit("stop"), "queued stop preempts confirmation")
	await _steps(10)
	_check(not game.preview and not game.winner and game.room.held == 0, "no delayed confirmation")


func _bad_effect(_command: Dictionary) -> bool:
	stale_writes += 1
	return true


func _reload() -> void:
	await _send_pair()
	var previous := game.room
	var actor := game.winner
	var shown := previous.commands(actor).current()
	var before := game.epoch
	await _key(KEY_S)
	var observed: int = game.latest_clue(2).observed_tick
	await _steps(21)
	await _key(KEY_L)
	_check(game.epoch > before and previous.closed and game.room.held == 0 and game.sees(2) \
		and game.latest_clue(2).observed_tick == observed, "restore the world without the lease")
	_check(not previous.settle(actor,shown,game.frames[actor],func(_c): return "",_bad_effect) \
		and not game.room.settle(actor,shown,game.frames[actor],func(_c): return "",_bad_effect),
		"a previous world cannot settle")
	await _steps(L.TRAVEL+3)
	_check(not game.preview and not game.winner and not game.writes and not game.picked,
		"save and reload during approach never auto-collects")
	await _send_pair()
	await _key(KEY_B, L.SLIDE+9)
	_check(game.room.held == 0 and not game.winner and not game.sees(2) and not game.writes, "close in flight")
	await _key(KEY_B, L.SLIDE+9)
	await _key(KEY_V)
	# A separate blocker appears without pressing a demo control. A cached frame must not confirm.
	var body := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var barrier := RectangleShape2D.new()
	barrier.size = Vector2(30,140)
	shape.shape = barrier
	body.add_child(shape)
	body.position = Vector2(380,300)
	body.collision_layer = L.MASK
	app.add_child(body)
	await _steps(3)
	await _key(KEY_C)
	_check(not game.winner and game.room.held == 0 and not game.writes and not game.preview,
		"confirmation requires new physical evidence")
	body.position = Vector2(380,600)
	await _steps(65)
	await _send_pair()
	body.position = Vector2(380,300)
	await _steps(65)
	_check(not game.sees(1) and game.sees(2) and game.room.held == 0 and not game.writes,
		"unscripted physical obstruction invalidates the offer")
	body.queue_free()
	await _steps(66)


func _collect() -> void:
	await _send_pair()
	var actor := game.winner
	var shown := game.room.commands(actor).current()
	await _steps(L.TRAVEL+4)
	_check(game.last_actor == actor and game.picked == 1 and game.writes == 1 and game.room.held == 0 \
		and game.selected == 1 and not game.preview, "one mandarin and no automatic second request")
	_check(not game.room.settle(actor,shown,game.frames[actor],func(_c): return "",_bad_effect) \
		and not stale_writes and not game.submit("confirm",1), "no repeated write")
	await _click(app.controls.save)
	await _click(app.controls.language)
	_check(not game.chinese, "English controls")
	await _send_pair()
	await _steps(L.TRAVEL+8)
	_check(game.picked == 3 and game.writes == 2 and game.room.held == 0 and not game.submit("preview"),
		"two separate confirmations and two fruits")
	await _click(app.controls.restore)
	_check(game.picked == 1 and game.writes == 1 and not game.preview and not game.winner,
		"checkpoint keeps the committed fruit")
	var epoch := game.epoch
	var damaged: PackedByteArray = game.checkpoint.jun.duplicate()
	damaged[4] ^= 1
	game.checkpoint.jun = damaged
	await _key(KEY_L)
	_check(game.reason == "damaged" and game.epoch == epoch and game.picked == 1,
		"one damaged actor prevents partial restore")
	await _key(KEY_R)
	_check(game.picked == 0 and game.writes == 0 and not game.sees(2) and not game.raised, "restart")


func _run() -> void:
	app = Scene.instantiate()
	root.add_child(app)
	game = app.game
	game.chinese = false
	await _steps(13)
	await _private_views()
	if not failures:
		await _key(KEY_Z)
		_check(game.chinese, "Chinese controls")
		await _interruptions()
	if not failures:
		await _reload()
	if not failures:
		await _collect()
	if failures or checks != 68:
		printerr("GLASSHOUSE_FAILED ", failures, " / ", checks)
		quit(1)
		return
	print("GLASSHOUSE_TRACE checks=",checks," rays=",game.rays," blocked=",game.blocked_rays,
		" stale_writes=",stale_writes)
	print("GLASSHOUSE_OK")
	quit()
