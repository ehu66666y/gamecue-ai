extends SceneTree
## Headless host exercise. Only the explicitly simulated rendering callback below can record a pose.

const Scene := preload("res://samples/chime.tscn")
const Chime := preload("res://samples/chime.gd")


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)


func _run() -> void:
	var app: Chime = Scene.instantiate()
	root.add_child(app)
	await process_frame
	app.set_process(false)
	_check(app.cues.is_ready() and not app.live_story and not app.worker.busy, "local slot")
	app.action("hand")
	app.action("0")
	_check(app.talking and app.phase == "blocked" and app.requests == 0, "blocked lift, dialogue continues")
	app.action("3")
	_check(app.talking and app.cues.candidate == "small_nod" and app.phase == "prepared", "nod available")
	app._process(0.81)
	app._process(0.09)
	_check(app.actor.nod_weight > 0 and app.actor.weight == 0 and app.cues.played.is_empty(), "unseen nod")
	app.action("stop")
	app.action("hand")
	app._process(2.0)
	app.action("0")
	app._process(0.81)
	app._process(0.09)
	_check(app.actor.weight > 0 and app.phase == "playing" and app.cues.played.is_empty(), "unseen lift")
	app.action("hand")
	_check(app.talking and app.actor.weight == 0 and app.cues.played.is_empty(), "mid-line occupation")
	app.action("hand")
	app._process(2.0)
	app.action("0")
	app._process(0.81)
	app._process(0.09)
	app._draw_submitted()
	app._pose_submitted(app.revision - 1, app.actor.weight)
	app._presented()
	_check(app.cues.played.is_empty(), "stale render")
	app._pose_submitted(app.revision, app.actor.weight)
	app._presented()
	_check(app.cues.played == ["index_raise"] and app.phase == "visible", "simulated render receipt")
	app.action("save")
	_check(app.notice == "saved" and app.checkpoint == 1, "atomic save")
	app.action("clear")
	_check(app.cues.played.is_empty(), "clear session")
	app.action("load")
	_check(app.notice == "loaded" and app.current == 0 and app.cues.played == ["index_raise"]
		and app.actor.weight == 0 and app.requests == 0, "restore at rest")
	app.queue_free()
	await process_frame
	print("CHIME PASS")
	quit()
