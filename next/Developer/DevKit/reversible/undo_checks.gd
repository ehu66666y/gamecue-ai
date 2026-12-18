extends SceneTree

const Mixer := preload("mixer.gd")
const Ledger := Mixer.Undo.Ledger
var model := Mixer.Reader.Head.new()


class Probe extends Mixer:
	var fault := ""
	var attempts := 0
	var delayed: Callable
	var original := {}

	func _init(head: Reader.Head, mode: String, actor_id := "dj", ledger: Undo.Ledger = null) -> void:
		if ledger == null:
			ledger = Undo.Ledger.new()
			ledger.reset(1)
		super(head, ledger, actor_id)
		fault = mode
		reversible = mode not in ["opt_out", "foreign_owner", "no_change"]

	func check(ok: bool) -> void:
		if not ok:
			push_error("Undo invariant failed " + fault)

	func _apply_and_verify(a: Dictionary) -> bool:
		original = a
		if not super(a):
			return false
		match fault:
			"double_record": check(not undo.record(world, a, 65, 0, revision))
			"foreign_owner": check(not undo.record(Undo.Ledger.new(), a, 65, 0, revision))
			"no_change": check(not undo.record(world, a, 0, 0, revision))
			"stopped_settlement": _commands.stop()
			"nested_settlement": check(undo.review(3).is_empty())
		return fault != "forward_unverified"

	func _can_restore(c: Dictionary) -> bool:
		match fault:
			"nested_review": check(undo.review(4).is_empty())
			"nested_permission": check(not undo.confirm(c, 5))
			"changed_during_review": world.reset(2)
		return super(c)

	func _restore_and_verify(c: Dictionary, can_write: Callable) -> bool:
		attempts += 1
		delayed = can_write
		match fault:
			"no_guard": return true
			"failed_restore": return false
			"nested_restore": check(not undo.confirm(c, 5))
			"late_denial": restore_allowed = false
			"late_aba":
				set_level(30)
				set_level(0)
			"takeover": undo.invalidate()
		var ok := super(c, can_write)
		if ok:
			check(not can_write.call())
		return ok and fault != "missing_ack"


func _start(game: Probe, line: String, tick := 1) -> Dictionary:
	var view := game.ask(line, tick)
	game.check(view.route == "preview" and view.verb == "mute" and view.target == "music")
	game.check(game.confirm(view, tick + 1))
	return view


func _occupy(game: Probe, actor: String) -> Dictionary:
	var item := {"id": "music", "generation": 1, "label": "music", "verbs": ["mix"],
			"tags": [], "names": [], "distance": 0, "alignment": 0}
	var claim := game.world.observe(actor, 4, [item])
	game.check(game.world.propose(actor, claim.token, 4, "mix", ["music"]).get("state") == "preview")
	game.check(game.world.confirm(actor, claim.token, 4, func(_a): return "").get("state") == "running")
	return claim


func _run(test: String) -> void:
	var game := Probe.new(model, "" if test == "nested_permission" else test)
	var u := game.undo
	var command := _start(game, "静音音乐" if test == "chinese" else "mute music")
	game.check(u.review(2).is_empty() and not u.confirm({}, 2) and game.level == 65)
	if test == "cancel_pending":
		game.ask("cancel", 3)
	var forward := game.settle(command, 3)
	game.check(not u.confirm({}, 3))
	if test == "review_denied":
		game.restore_allowed = false
	if test == "duplicate_settle":
		game.check(not game.settle(command, 3))
	if test == "record_replay":
		game.check(not u.record(game.world, game.original, 65, 0, game.revision))
	var view := u.review(4)
	var reviewed := not view.is_empty()
	var restored := false
	if reviewed:
		game.check(view.is_read_only() and not view.has("token") and view.actor == "dj" and \
				view.verb == "mute" and view.target == "music" and view.generation == 1 and \
				view.epoch == 1 and view.before == 65 and view.after == 0 and view.revision == 2 and \
				view.expires == 33 and game.level == 0 and game.revision == 2)
		var tick := 5
		var occupied := {}
		match test:
			"permission": game.restore_allowed = false
			"actor_lost": game.allowed = false
			"opt_out_late": game.reversible = false
			"generation": game.replace_channel()
			"value": game.set_level(42)
			"unversioned": game.level = 42
			"aba":
				game.set_level(30)
				game.set_level(0)
			"reset": game.world.reset(2)
			"deadline":
				tick = 33
				game.check(is_same(u.review(32), view))
			"last_tick": tick = 32
			"rewind": tick = 3
			"world_ahead": game.world.advance(6)
			"input": game.begin(5)
			"cancel_text": game.ask("cancel", 5)
			"undo_text": game.ask("undo", 5)
			"stop": game.stop()
			"actor_busy": occupied = _occupy(game, game.actor)
			"target_busy": occupied = _occupy(game, "other")
			"unrelated_cancel":
				var other_claim := _occupy(game, "other")
				game.check(game.world.cancel("other", other_claim.token, 4).get("state") == "cancelled")
			"nested_permission": game.fault = test
			"other_world", "other_actor":
				var shared := test == "other_actor"
				var other := Probe.new(model, "", "other", game.world) if shared else Probe.new(model, "")
				var start := 3 if shared else 1
				game.check(other.settle(_start(other, "mute music", start), start + 2))
				var foreign := other.undo.review(5)
				game.check(not foreign.is_empty() and not u.confirm(foreign, 5) and not other.undo.confirm(view, 5))
			"copy":
				var clone := view.duplicate(true)
				game.check(not u.confirm(clone, 5))
				clone.before = 99
				game.check(not u.confirm(clone, 5) and view.before == 65)
				game.check(not u._apply({}, view, 5))
			"newer":
				game.set_level(42)
				game.check(game.settle(_start(game, "mute music", 5), 7))
				var newer := u.review(8)
				game.check(not newer.is_empty() and newer.before == 42 and not u.confirm(view, 9))
				view = newer
				tick = 9
		restored = u.confirm(view, tick)
		game.check(not u.confirm(view, tick) and not u.confirm(view, tick + 1))
		if not occupied.is_empty():
			game.check(game.world.cancel(occupied.actor, occupied.token, tick).get("state") == "cancelled")
	game.check(u.review(10).is_empty() and (not game.delayed.is_valid() or not game.delayed.call()))
	print("UNDO %s %d %d %d %d %d %d" % [test, int(forward), int(reviewed), int(restored),
			game.level, game.revision, game.attempts])


func _init() -> void:
	for words: String in [
		"撤销", "撤回", "撤销上一步", "撤回上一步",
		"撤销刚才的调整", "撤销上次调整", "撤销刚才那次调整", "撤销刚才这一步",
		"把刚才那步撤了", "撤掉上一步", "退回上一步", "还原上一步",
		"undo", "undo that", "undo it", "undo the last change",
		"undo last change", "undo my last change", "revert the last change", "revert that change",
		"undo that last step", "undo that please", "please undo that", "please undo",
		"请撤销", "帮我撤销上一步", "请撤销上一步"
	]:
		if not Mixer.Undo.requests_review(" " + words.to_upper() + "！ "):
			push_error("Missing request for a review")
			quit(1)
			return
	for words: String in [
		"不要撤销", "别撤", "你撤销了吗？", "他说撤销",
		"撤销？", "取消", "为什么要撤销", "我要你撤销另一个",
		"撤销钢琴", "撤销。算了。", "undo?", "do not undo",
		"undo that other one", "how do i undo", "undo and mute", "undo never mind",
		"just kidding", "cancel", "wait", "undo that last step after lunch",
		" undo that! no", "forget that", "please stop",
		"", "Undo\n", "undo" + ".".repeat(80)
	]:
		if Mixer.Undo.requests_review(words):
			push_error("Unexpected request for a review")
			quit(1)
			return
	if not model.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		quit(1)
		return
	for test in FileAccess.get_file_as_string("res://cases.txt").split("\n", false):
		_run(test)
	print("GAMECUE_UNDO_OK")
	quit()
