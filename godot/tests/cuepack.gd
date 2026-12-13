extends SceneTree
## Run via tests/cuepack.py. Each disposable project contains one real map and one local binding.
const Pack := preload("res://addons/gamecue_ai/cuepack.gd")
const PACK := "res://rain.cuepack"
var failures := 0
var checks := 0


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("CHECK FAILED ", message)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var main: String = ProjectSettings.get_setting("application/run/main_scene")
	var ferry := main.ends_with("ferry.tscn")
	var scene: Node = load(main).instantiate()
	root.add_child(scene)
	await process_frame
	if ferry:
		scene.call("_select", 1)
		scene.get("_guide").set_process(false) # Let this host own the cosmetic slot for the replay.
	var actor: Node2D = scene.get("_guide") if ferry else scene.get("w").body
	var position := actor.position
	var binding: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://binding.json"))
	var encoder: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://encoder.json"))
	var slot: String = "shift" if ferry else "accent"
	var player := Pack.new(binding, encoder)
	var report := player.stage(PACK)
	check(report.ok and report.head == "ready" and report.enabled.size() == 2, str(report))
	if failures:
		quit(1)
		return
	check(player.status().is_empty() and player.activate(), "trial cannot start a motion")
	var rev := player.revision
	report.enabled.clear()
	check(player.wording("arrive", "zh-CN").prompt == "快进来，肩上都湿透了。", "frozen localized text")
	check(player.wording("wait", "en").terms == ["wait"] and player.wording("wait", "de").is_empty(), "locale")
	check(player.suggest([1, 0]) == "arrive" and player.suggest([0.0, 1.0]) == "wait", "synthetic head")
	check(player.suggest([0, 0]) == "" and player.suggest([1]) == "" and player.suggest([NAN, 0]) == "", "invalid features")
	check(player.suggest([0.707107, 0.707107]) == "" and player.sample(0).is_empty(), "tie or suggestion executed")
	check(not player.trigger("arrive", ["rain", "busy"], rev, 0), "tag exclusion")
	check(player.trigger("arrive", ["rain"], rev, 100), "event")
	check(not player.trigger("arrive", ["rain"], rev, 101), "cooldown")
	check(player.sample(149).is_empty(), "beat fired early")
	var poses := []
	for step in [[150, 0.0], [270, 0.50], [310, 0.75], [690, -0.125], [861, 0.0]]:
		var frame := player.sample(step[0])
		var value: float = frame[slot].value
		var key := "welcome" if step[0] < 600 else "settle"
		check(frame[slot].action == binding.actions[key], "wrong project action")
		if ferry:
			actor.get("_signals").shift = value
			actor.queue_redraw()
		else:
			scene.get("art").accent = value
			scene.get("art").queue_redraw()
		await process_frame
		var shown: float = actor.get("_signals").shift if ferry else scene.get("art").accent
		check(is_equal_approx(shown, step[1]), "wrong pose at " + str(step[0]))
		poses.append(shown)
	check(actor.position == position, "cosmetic pack moved an actor")
	if not ferry:
		check(scene.get("w").inventory.is_empty() and not scene.get("w").lit, "cosmetic pack changed the room")
	_compatibility(binding, encoder)
	_updates(player, rev)
	var summary := {"scene": main, "actor": binding.actorId, "slot": slot,
		"sha256": report.sha256, "poses": poses, "checks": checks, "failures": failures}
	print("CUEPACK_RESULT ", JSON.stringify(summary))
	scene.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)


func _compatibility(binding: Dictionary, encoder: Dictionary) -> void:
	for field in ["modelSha256", "tokenizerSha256", "pooling", "width", "normalization"]:
		var changed := encoder.duplicate(true)
		changed[field] = {"modelSha256": "a".repeat(64), "tokenizerSha256": "b".repeat(64),
			"pooling": "last", "width": 3, "normalization": "none"}[field]
		var probe := Pack.new(binding, changed)
		var r := probe.stage(PACK)
		check(r.ok and r.head == "disabled_encoder" and probe.activate(), "expected encoder rejection " + field)
		check(probe.suggest([1, 0]) == "" and probe.trigger("wait", [], probe.revision, 0), "encoder isolation")
	var plain := Pack.new(binding)
	check(plain.stage(PACK).head == "disabled_no_encoder", "missing encoder")
	check(plain.stage("res://nohead.cuepack").head == "absent", "optional head")
	var wrong := Pack.new(binding, encoder)
	check(wrong.stage("res://stale.cuepack").head == "disabled_binding", "unrelated head")
	for field in ["rig", "unit", "role"]:
		var changed := binding.duplicate(true)
		changed[field] = "other"
		var probe := Pack.new(changed, encoder)
		check(probe.stage(PACK).error == "incompatible_" + field and not probe.activate(), field)
		var trial := probe.stage(PACK, "curves")
		check(trial.ok and trial.head == "disabled_curves_only" and probe.activate(), "explicit curves")
		check(not probe.trigger("wait", [], probe.revision, 0) and probe.sample(0).is_empty(), "curves autoplay")
		check(probe.curve("welcome", "lean", 160) == 0.75, "curve recovery")
	var partial := binding.duplicate(true)
	partial.actions.erase("welcome")
	var mapped := Pack.new(partial, encoder)
	var trial := mapped.stage(PACK)
	check(trial.ok and trial.ignored.arrive == "missing_action:welcome" and trial.head == "disabled_event", "partial binding")
	check(mapped.activate() and not mapped.trigger("arrive", ["rain"], mapped.revision, 0), "silent substitution")
	check(mapped.trigger("wait", [], mapped.revision, 0), "independent event lost")
	partial.channels.clear()
	var unbound := Pack.new(partial, encoder)
	check(unbound.stage(PACK).error == "no_bound_events" and not unbound.activate(), "missing channels")


func _updates(player: RefCounted, rev: int) -> void:
	check(player.trigger("arrive", ["rain"], rev, 1000), "pending beat")
	check(player.stage("res://upgrade.cuepack").ok, "stage update")
	for name in DirAccess.get_files_at("res://invalid"):
		var trial: Dictionary = player.stage("res://invalid/" + name)
		# These fixtures must fail schema validation before the active ID/version guard.
		check(not trial.ok and not trial.has("id") and not player.activate() and player.revision == rev, name)
	check(player.status().revision == 1, "failed import replaced current pack")
	check(player.stage("res://upgrade.cuepack").ok and player.activate(), "activate update")
	check(player.status().revision == 2 and player.sample(1200).is_empty(), "old pending beat survived")
	check(not player.trigger("wait", [], rev, 1200) and not player.stage(PACK).ok, "older cue or pack accepted")
	check(player.rollback() and player.status().revision == 1 and not player.rollback(), "one-step rollback")
	check(player.revision > rev + 1 and player.trigger("wait", [], player.revision, 1200), "rollback revision")
	check(not player.sample(1290).is_empty(), "rollback lost playback")
