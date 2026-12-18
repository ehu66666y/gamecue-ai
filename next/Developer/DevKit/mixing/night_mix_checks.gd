extends SceneTree
## Exercise the scene's own controls and the real reader. The only direct
## state changes below simulate events from the game outside the console.
const Scene := preload("res://samples/night_mix.tscn")
const Board := preload("res://samples/night_mix_board.gd")

var desk
var checks := 0
var failed := 0
var switched := 0
var captures := 0
var rendered := false


func _init() -> void:
	call_deferred("_run")


func check(ok: bool, name: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		push_error("Night Mix: " + name)


func press(button: Button) -> void:
	button.button_down.emit()
	button.button_up.emit()
	button.pressed.emit()


func click(button: Button) -> void:
	# Real GUI hit testing, confined to this game's viewport.
	var point := button.get_global_rect().get_center()
	var move := InputEventMouseMotion.new()
	move.position = point
	move.global_position = point
	root.push_input(move, true)
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.global_position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		root.push_input(event, true)


func escape() -> void:
	var event := InputEventKey.new()
	event.pressed = true
	event.keycode = KEY_ESCAPE
	root.push_input(event, true)


func keyboard_cue() -> void:
	desk.line.grab_focus()
	for key in "mute voice\n":
		for down in [true, false]:
			var event := InputEventKey.new()
			event.keycode = KEY_ENTER if key == "\n" else key.to_upper().unicode_at(0)
			event.unicode = key.unicode_at(0)
			event.pressed = down
			root.push_input(event, true)
	check(desk.board.phase == "preview" and desk.board.target == "voice" and desk.board.after == 0 and \
			desk.board.writes == 0, "keyboard Enter previews only")
	escape()
	check(desk.board.view.is_empty() and desk.board.writes == 0, "keyboard escape in field")
	desk.line.release_focus()


func type_line(text: String, enter := true) -> void:
	desk.line.text = text
	desk.line.text_changed.emit(text)
	if enter:
		desk.line.text_submitted.emit(text)


func reset(cn := true) -> void:
	if not desk.board.allowed:
		press(desk.lock)
	press(desk.restart)
	if desk.chinese_ui != cn:
		press(desk.language)
	check(desk.board.phase == "ready" and desk.board.levels == Board.START and desk.board.writes == 0, "restart")


func shot(name: String) -> void:
	if not rendered:
		return
	# Let the physical cap settle before capturing a new readback.
	for i in 9:
		await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	check(frame != null and frame.get_width() == root.size.x and frame.get_height() == root.size.y, name + " size")
	check(frame.save_png("res://shots/" + name + ".png") == OK, name + " capture")
	captures += 1


func adjust_piano() -> void:
	type_line("把钢琴调高。")
	check(desk.board.phase == "preview" and desk.board.target == "piano", "initial command")
	press(desk.apply)
	check(desk.board.phase == "applied" and desk.board.levels.piano == 60 and desk.board.writes == 1, "settled")


func _run() -> void:
	rendered = DisplayServer.get_name() != "headless"
	if rendered:
		DisplayServer.window_set_position(Vector2i(-14000, -14000))
		# Keep the offscreen test window from competing with the user's app for
		# focus. Let the OS finish its focus handoff before opening a preview.
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots"))
		for i in 6:
			await process_frame
	desk = Scene.instantiate()
	desk.hosted = true
	root.add_child(desk)
	await process_frame
	check(desk.board.dialogue != null and desk.board.undo != null, "reader loaded")
	check(desk.board.matches() == 2 and desk.apply.disabled and desk.undo.disabled, "initial permissions")
	check(desk._switch.visible and desk.chinese_ui, "host hint")
	for b in [desk.line, desk.preview, desk.apply, desk.undo, desk.cancel, desk.language,
			desk.lock, desk.restart, desk._switch] + desk.channels + desk.examples:
		check(desk.get_global_rect().encloses(b.get_global_rect()), "viewport bounds")
	await shot("01-studio-cn")
	click(desk.channels[0])
	check(desk.board.phase == "preview" and desk.board.levels.piano == 40 and desk.board.after == 60, "channel click")
	check(not desk.apply.disabled and desk.undo.disabled and desk.board.writes == 0, "no implicit approval")
	await shot("02-preview-cn")
	click(desk.examples[0])
	check(desk.board.target == "piano" and desk.board.after == 20 and desk.board.verb == "lower", "CN pronoun")
	click(desk.examples[1])
	check(desk.board.target == "drums" and desk.board.after == 40 and desk.board.writes == 0, "CN correction")
	escape()
	check(desk.board.phase == "cancelled" and desk.board.writes == 0 and desk.apply.disabled, "escape")
	click(desk.language)
	check(not desk.chinese_ui and desk.examples[0].text == "Raise the piano.", "EN controls")
	click(desk.examples[0])
	check(desk.board.target == "piano" and desk.board.phase == "preview", "English cue button")
	await shot("03-preview-en")
	check(desk.board.phase == "preview", "English preview still pending " + desk.board.phase)
	click(desk.apply)
	check(desk.board.levels.piano == 60 and desk.board.writes == 1 and not desk.undo.disabled, "GUI commit " + desk.board.phase)
	await shot("04-verified-en")
	press(desk.apply)
	check(desk.board.writes == 1 and desk.apply.disabled, "duplicate apply")
	click(desk.undo)
	check(desk.board.phase == "undo_preview" and desk.board.after == 40 and desk.board.writes == 1, "undo preview")
	await shot("05-undo-en")
	click(desk.apply)
	check(desk.board.phase == "restored" and desk.board.levels == Board.START and desk.board.writes == 2, "GUI restore")
	press(desk.apply)
	press(desk.undo)
	check(desk.board.writes == 2 and desk.undo.disabled, "duplicate restore")

	for cn in [true, false]:
		reset(cn)
		for index in 3:
			press(desk.examples[1 if index == 2 else 0])
			check(desk.board.phase == "preview" and desk.board.writes == index, "goal preview")
			if index == 2:
				check(desk.board.target == "voice" and desk.board.verb == "mute" and \
						desk.board.view.reason == "last_affirmed", "in-line correction")
			press(desk.apply)
			check(desk.board.phase == "applied" and desk.board.matches() == index+3, "goal readback")
		check(desk.board.levels == Board.GOAL and desk.board.writes == 3, "three-step soundcheck")
		if cn:
			await shot("06-finish-cn")
		press(desk.undo)
		check(desk.board.phase == "undo_preview" and desk.board.levels.voice == 0, "review mute")
		press(desk.apply)
		check(desk.board.levels.voice == 100 and desk.board.writes == 4, "restore mute")
		reset(cn)
		type_line("把钢琴调高。" if cn else "Raise the piano.", false)
		press(desk.preview)
		check(desk.board.target == "piano" and desk.board.after == 60, "typed button")
		type_line("把它调低。" if cn else "Lower it.")
		check(desk.board.target == "piano" and desk.board.after == 20, "typed pronoun")
		type_line("换成鼓组。" if cn else "No, the drums.")
		check(desk.board.target == "drums" and desk.board.after == 40, "typed correction")
		type_line("取消" if cn else "cancel")
		press(desk.apply)
		check(desk.board.writes == 0 and desk.board.phase == "cancelled", "typed cancellation")
		adjust_piano()
		type_line("撤销" if cn else "Undo")
		press(desk.undo)
		check(desk.board.levels.piano == 60 and desk.undo.disabled and desk.board.writes == 1, "no text restore")
		check(desk.board.phase == "undo_preview" and desk.board.after == 40, "text opens only a review")
		press(desk.apply)
		check(desk.board.levels.piano == 40 and desk.board.writes == 2, "separate approval after text")
		type_line("撤销" if cn else "undo")
		check(desk.board.view.is_empty() and desk.board.writes == 2, "cannot spend the same offer twice")
		reset(cn)
		adjust_piano()
		var retired: Dictionary = desk.board.offer
		type_line("撤" if cn else "un", false)
		check(desk.undo.disabled and not desk.board.review(retired, Time.get_ticks_msec()), "first key revokes the old button")
		type_line("撤回上一步！" if cn else "Please undo that.")
		check(desk.board.phase == "undo_preview" and desk.board.writes == 1, "review survives typing")
		desk.apply.button_down.emit()
		type_line("算了" if cn else "never mind")
		desk.apply.pressed.emit()
		check(desk.board.levels.piano == 60 and desk.board.view.is_empty() and desk.board.writes == 1, "retracted review ignores mouse-up")
		reset(cn)
		adjust_piano()
		type_line("不要撤销" if cn else "don't undo")
		check(desk.board.phase != "undo_preview" and desk.board.writes == 1, "negation is never a review")
		type_line("撤销" if cn else "Undo")
		check(desk.board.view.is_empty() and desk.board.writes == 1, "intervening input retires the offer")
		reset(cn)
		adjust_piano()
		desk.board.edit(desk.board.deadline-1)
		desk.board.submit("撤销" if cn else "Undo", desk.board.deadline)
		check(desk.board.phase == "expired" and desk.board.view.is_empty() and desk.board.writes == 1, "typing cannot extend the undo window")

	reset()
	keyboard_cue()
	type_line("Raise the piano.")
	desk.apply.button_down.emit()
	type_line("Mute the voice.")
	desk.apply.pressed.emit()
	check(desk.board.writes == 0 and desk.board.target == "voice", "changed between press and release")
	type_line("把", false)
	check(desk.board.phase == "editing" and desk.board.dialogue.pending().is_empty() and desk.apply.disabled, "draft revokes")
	desk.apply.pressed.emit()
	check(desk.board.writes == 0, "bare signal")
	type_line("mute voice" + " ".repeat(255) + " cancel")
	check(desk.board.phase == "too_long" and desk.board.writes == 0, "whole input rejected")
	type_line("raise")
	check(desk.board.view.is_empty() and desk.board.writes == 0, "missing target")
	type_line("Raise the voice.")
	check(desk.board.view.is_empty() and desk.board.writes == 0, "already at maximum")
	type_line("Raise the piano.")
	var limit: int = desk.board.deadline
	type_line("Lower it.")
	check(desk.board.deadline == limit and not desk.board.expire(limit-1) and desk.board.expire(limit), "bounded follow-up")
	press(desk.apply)
	check(desk.board.writes == 0 and desk.board.phase == "expired", "expired command")
	type_line("Raise the piano.")
	desk.board.allowed = false
	press(desk.apply)
	check(desk.board.phase == "denied" and desk.board.writes == 0, "lost authority")
	reset()
	adjust_piano()
	desk.board.allowed = false
	press(desk.undo)
	check(desk.board.phase == "denied" and desk.board.writes == 1, "denied review")
	for fault in ["permission", "replace", "aba", "value", "load", "lock", "hide", "focus", "edit", "escape", "timeout"]:
		reset()
		adjust_piano()
		press(desk.undo)
		check(desk.board.phase == "undo_preview", "fresh review " + fault)
		desk.apply.button_down.emit()
		match fault:
			"permission": desk.board.allowed = false
			"replace": desk.board.generation.piano += 1
			"aba": desk.board.revisions.piano += 2
			"value": desk.board.levels.piano = 80
			"load": desk.board.world.reset(desk.board.world._epoch + 1)
			"lock": press(desk.lock)
			"hide":
				desk.hide()
				desk.show()
			"focus": desk.notification(MainLoop.NOTIFICATION_APPLICATION_FOCUS_OUT)
			"edit": type_line("Mute", false)
			"escape": escape()
			"timeout":
				var end: int = desk.board.deadline
				check(not desk.board.expire(end-1) and desk.board.expire(end), "exact expiry")
		desk.apply.pressed.emit()
		press(desk.apply)
		check(desk.board.writes == 1 and desk.board.levels.piano != 40 and desk.board.view.is_empty(), "refuse " + fault)
	reset()
	adjust_piano()
	desk.hide()
	desk.show()
	press(desk.undo)
	check(desk.board.writes == 1 and desk.undo.disabled and desk.board.view.is_empty(), "hidden receipt revoked")
	desk.switch_requested.connect(func(): switched += 1)
	type_line("Mute the voice.")
	press(desk._switch)
	check(switched == 1 and desk.board.view.is_empty() and desk.board.levels.voice == 100, "host switch")
	desk.cancel.pressed.emit()
	check(desk.board.phase == "cancelled", "host cancellation")
	desk.queue_free()
	await process_frame
	desk = Scene.instantiate()
	root.add_child(desk)
	check(not desk._switch.visible and desk.board.levels == Board.START, "standalone")
	desk.hosted = true
	desk.chinese_ui = false
	check(desk._switch.visible and desk.language.text == "中文", "late host settings")
	print("NIGHT_MIX checks=%d failures=%d captures=%d" % [checks,failed,captures])
	quit(1 if failed > 0 else 0)
