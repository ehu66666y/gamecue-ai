extends SceneTree
## Optional real CPU reviewer. The test drives a synthetic clock and renderer receipts.
## No expected votes. Print every line, including abstentions and late replies.

const Scene := preload("res://samples/chime.tscn")
const Chime := preload("res://samples/chime.gd")
const Actor := preload("res://addons/gamecue_reader/gesture_performance.gd")
const PRIORITY := {"index_raise":900, "small_nod":700}


func _compare(worker: Actor.Worker) -> void:
	var profile := FileAccess.get_file_as_string("res://samples/studio.gch")
	var rows := FileAccess.get_file_as_string("res://cues.tsv").split("\n", false)
	print("STORY PAIR mode\tid\tpreferred\toffer\tchoice\tstatus\tpose\tbegin_us\treply_ms\tweight_at_80ms")
	for local: bool in [true, false]:
		var settings := Actor.Settings.new()
		settings.local_only = local
		settings.reserve_ms = 1350
		settings.seed = 29
		for row in range(1, rows.size()):
			var cells := rows[row].split("\t")
			var f := Actor.Frame.new("guide", cells[2], cells[3], cells[4], cells[5], 1, true, true)
			var a := Actor.new("study", "fresh", "guide", ["index_raise", "small_nod"],
				[f.beat + "/" + f.tone], profile, true, ["expressive"], settings)
			var start := Time.get_ticks_usec()
			var t := a.begin(worker, 0, f, PRIORITY, 3750, cells[6])
			var cost := Time.get_ticks_usec() - start
			var proposal := a.candidate
			var now := 0
			var reply := "-"
			var value := 0.0
			if t != null:
				while a.status in ["prepared", "waiting"]:
					@warning_ignore("integer_division")
					now = (Time.get_ticks_usec() - start) / 1000
					a.tick(t, now, f, true, 0.89, 0.55, 0.14, 0.42, 0.85)
					if a.status == "waiting":
						OS.delay_msec(2)
				if a.review_choice >= 0:
					reply = str(now)
				if a.status == "playing":
					value = a.tick(t, now + 80, f, true, 0.89, 0.55, 0.14, 0.42, 0.85)
			print("STORY PAIR ", "\t".join(["local" if local else "review", cells[0], cells[1],
				proposal if proposal != "" else "-", str(a.review_choice), a.status,
				a.gesture if value > 0 else "still", str(cost), reply, str(snappedf(value, 0.000001))]))
			a.interrupt()


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var app: Chime = Scene.instantiate()
	var start := Time.get_ticks_msec()
	root.add_child(app)
	app.set_process(false)
	await process_frame
	while not app.worker.ready and app.worker.error == "" and Time.get_ticks_msec() - start < 20000:
		OS.delay_msec(2)
	print("STORY ready_ms=", Time.get_ticks_msec() - start, " error=", app.worker.error)
	var replies := 0
	if app.live_story and app.worker.ready:
		for i in app.LINES.size():
			var base := 5000 * i
			app._now = base
			var issued := Time.get_ticks_usec()
			app.action(str(i))
			var cost := Time.get_ticks_usec() - issued
			var offer := app.cues.candidate
			var elapsed := -1
			if app._ticket != null:
				while app.phase == "waiting":
					@warning_ignore("integer_division")
					elapsed = (Time.get_ticks_usec() - issued) / 1000
					app._now = base + elapsed
					app._frame.speaking = elapsed >= app.ACCENT_MS
					app.actor.speaking = app._frame.speaking
					app._draw_submitted()
					app._presented()
					if app.phase == "waiting":
						OS.delay_msec(2)
				if app.phase == "prepared":
					app._now = base + app.ACCENT_MS
					app._frame.speaking = true
					app.actor.speaking = true
					app._draw_submitted()
					app._presented()
			var result := app.phase
			if result in ["playing", "still"]:
				replies += 1
			if result == "playing":
				app._now += 80
				app._sample(false)
				app._draw_submitted()
				app._pose_submitted(app.revision, app.cues.weight)
				app._presented()
			print("STORY line=", i + 1, " offer=", offer if offer != "" else "-",
				" begin_us=", cost, " reply_ms=", elapsed, " choice=", app.cues.review_choice, " result=", result,
				" weight_at_80ms=", snappedf(app.cues.weight, 0.000001),
				" simulated_receipts=", app.cues.played.size())
			app.action("stop")
	var submissions := app.requests
	if app.live_story and app.worker.ready:
		_compare(app.worker)
	app.queue_free()
	await process_frame
	if replies > 0 and replies == submissions:
		print("STORY PASS submissions=", submissions, " replies=", replies)
	else:
		push_error("Story replies: %d of %d" % [replies, submissions])
	quit()
