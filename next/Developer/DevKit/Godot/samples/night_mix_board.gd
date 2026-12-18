extends RefCounted
## An in-memory soundcheck. Each button uses the real, actor-scoped dialogue
## and the same ledger as undo. No player text can call an effect directly.

const Dialogue := preload("res://addons/gamecue_reader/dialogue_port.gd")
const Reader := Dialogue.Reader
const Undo := preload("res://addons/gamecue_reader/undo_port.gd")
const MODEL := "res://addons/gamecue_reader/speech.bin"
const ACTOR := "engineer"
const WINDOW := 30000
const EMPTY := {}
const NAMES := {"piano":"钢琴", "bass":"贝斯", "drums":"鼓组", "rain":"雨声", "voice":"人声"}
const VERBS := {"raise":["raise", "turn up", "调高", "提高", "调大"],
		"lower":["lower", "turn down", "调低", "降低", "调小"], "mute":["mute", "静音", "关闭", "关掉"]}
const CN_VERB := {"raise":"调高", "lower":"调低", "mute":"静音"}
const START := {"piano":40, "bass":80, "drums":60, "rain":20, "voice":100}
const GOAL := {"piano":60, "bass":80, "drums":40, "rain":20, "voice":0}

var world := Undo.Ledger.new()
var dialogue: Dialogue
var undo: Undo
var levels := START.duplicate()
var generation := {}
var revisions := {}
var writes := 0
var allowed := true
var phase := "unavailable"
var target := ""
var verb := ""
var before := 0
var after := 0
var deadline := 0
var view := EMPTY
var offer := EMPTY
var _draft: Dialogue.Draft
var _registered := false
var _review_until := 0


func _init() -> void:
	var model := Reader.Head.new()
	if not FileAccess.file_exists(MODEL) or not model.load_bytes(FileAccess.get_file_as_bytes(MODEL)):
		return
	world.reset(1)
	for id: String in NAMES:
		generation[id] = 1
		revisions[id] = 1
	var reader := Reader.new(model)
	var glossary := Reader.Glossary.new()
	if not reader.configure(VERBS, [], WINDOW, world) or not glossary.load_nouns(NAMES.keys() + NAMES.values()):
		return
	reader.set_glossary(glossary)
	dialogue = Dialogue.new(reader, ACTOR, _observe, _check, _apply_and_verify, WINDOW)
	undo = Undo.new(world, ACTOR, dialogue.settle, _can_restore, _restore_and_verify, WINDOW)
	phase = "ready"


func matches() -> int:
	var count := 0
	for id: String in GOAL:
		count += int(levels[id] == GOAL[id])
	return count


func _next(id: String, action: String) -> int:
	match action:
		"raise": return mini(100, levels[id] + 20)
		"lower": return maxi(0, levels[id] - 20)
		"mute": return 0
	return -1


func _observe() -> Dictionary:
	var items := []
	if allowed:
		for id: String in NAMES:
			var verbs := []
			for action: String in VERBS:
				if _next(id, action) != levels[id]:
					verbs.append(action)
			items.append({"id":id, "generation":generation[id], "label":id, "names":[NAMES[id]],
					"verbs":verbs, "tags":[], "distance":1, "alignment":0})
	return {"actor":ACTOR, "revision":writes, "items":items}


func _owned(a: Dictionary) -> bool:
	return allowed and a.actor == ACTOR and a.epoch == world._epoch and a.target in NAMES and \
			a.generation == generation[a.target] and a.verb in VERBS


func _check(a: Dictionary) -> String:
	if _owned(a) and a.target == target and a.verb == verb and levels[target] == before and \
			_next(target, verb) == after and before != after:
		return ""
	return "unavailable"


func _write(id: String, value: int) -> bool:
	if value < 0 or value > 100 or levels[id] == value:
		return false
	levels[id] = value
	revisions[id] += 1
	writes += 1
	return levels[id] == value


func _apply_and_verify(a: Dictionary) -> bool:
	if a.state != "running" or _check(a) != "" or not _write(a.target, after):
		return false
	_registered = undo.record(world, a, before, after, revisions[a.target])
	return true


func _can_restore(c: Dictionary) -> bool:
	return _owned(c) and revisions[c.target] == c.revision and levels[c.target] == c.after and \
			c.before >= 0 and c.before <= 100


func _restore_and_verify(c: Dictionary, can_write: Callable) -> bool:
	if not _can_restore(c) or not can_write.call():
		return false
	return _write(c.target, c.before) and revisions[c.target] == c.revision + 1


func _clear(keep_unopened := false) -> void:
	_draft = null
	target = ""
	verb = ""
	deadline = 0
	view = EMPTY
	offer = EMPTY
	if not keep_unopened:
		_review_until = 0
		if undo != null:
			undo.invalidate()


func stop(reason := "cancelled") -> void:
	_clear()
	if dialogue != null:
		dialogue.stop()
		phase = reason


func restart() -> void:
	stop("ready" if allowed else "locked")
	world.reset(world._epoch + 1)
	levels = START.duplicate()
	writes = 0
	for id: String in NAMES:
		generation[id] += 1
		revisions[id] = 1


func set_access(value: bool) -> void:
	allowed = value
	stop("ready" if allowed else "locked")


## Revoke previous work at input onset. Begin preserves bounded follow-up
## context while dropping the old proposal, even before Enter is pressed.
func edit(now: int) -> void:
	# The button and any displayed handle are retired on the first key.
	# Only an unopened change may survive while typing an undo request.
	if phase == "applied" and not offer.is_empty():
		_review_until = deadline
	var preserve := now < _review_until and phase in ["applied","editing"]
	_clear(preserve)
	if preserve:
		deadline = _review_until
	if dialogue == null:
		return
	if not allowed:
		stop("locked")
		return
	_draft = dialogue.begin(now)
	if _draft == null:
		stop("stale")
	else:
		phase = "editing"


func submit(line: String, now: int) -> void:
	if _draft == null:
		edit(now)
	if _draft == null:
		return
	if _review_until > 0:
		var ask_review := Undo.requests_review(line)
		var valid := now < _review_until
		_review_until = 0
		deadline = 0
		if ask_review:
			_draft = null
			dialogue.stop()
			if valid:
				_review(now)
			else:
				stop("expired")
			return
		undo.invalidate()
	var reply := dialogue.submit(_draft, line, now)
	_draft = null
	match reply.route:
		"preview":
			view = reply
			target = reply.target
			verb = reply.verb
			before = levels[target]
			after = _next(target, verb)
			deadline = dialogue._expires
			phase = "preview"
		"cancel": stop()
		"clarify": phase = "clarify"
		"none": phase = "none"
		_: stop("too_long" if reply.reason == "too_long" else "stale")


func can_follow() -> bool:
	return phase == "preview" and dialogue._remaining > 0


func expire(now: int) -> bool:
	if deadline <= 0 or now < deadline:
		return false
	stop("expired")
	return true


## This separate action can only display a review. It has no effect callback.
func review(shown: Dictionary, now: int) -> bool:
	if shown.is_empty() or not is_same(offer, shown) or expire(now):
		return false
	offer = EMPTY
	return _review(now)


func _review(now: int) -> bool:
	view = undo.review(now)
	if view.is_empty():
		stop("denied")
		return false
	phase = "undo_preview"
	target = view.target
	before = view.after
	after = view.before
	deadline = view.expires
	return true


## The UI captures this exact handle on button down. Releasing after a
## correction, timeout or replacement may never approve a different change.
func confirm(shown: Dictionary, now: int) -> bool:
	if shown.is_empty() or not is_same(view, shown) or expire(now):
		return false
	view = EMPTY
	deadline = 0
	if phase == "undo_preview":
		if not undo.confirm(shown, now):
			stop("denied")
			return false
		phase = "restored"
		return true
	_registered = false
	if phase != "preview" or not dialogue.confirm(shown, now) or not undo.settle(shown, now):
		stop("denied")
		return false
	phase = "applied"
	if _registered:
		offer = {"target":target}
		offer.make_read_only()
		deadline = now + WINDOW
	return true


func suggestion(id: String) -> String:
	if GOAL[id] == 0 and levels[id] > 0:
		return "mute"
	if levels[id] < GOAL[id] or levels[id] == 0:
		return "raise"
	return "lower"


func cue(id: String, action: String, cn: bool) -> String:
	if cn:
		return "把%s%s。" % [NAMES[id], CN_VERB[action]]
	return "%s the %s." % [action.capitalize(), id]


func suggestions(cn: bool) -> Array:
	if can_follow():
		var next := "lower" if verb != "lower" and levels[target] > 0 else "raise"
		if next == "raise" and levels[target] == 100:
			next = "mute"
		var other := "drums" if target != "drums" else "piano"
		if _next(other, verb) == levels[other]:
			for id: String in NAMES:
				if id != target and _next(id, verb) != levels[id]:
					other = id
					break
		var retarget := "换成%s。" % NAMES[other] if cn else "No, the %s." % other
		if _next(other, verb) == levels[other]:
			retarget = cue(other, suggestion(other), cn)
		return ["把它%s。" % CN_VERB[next] if cn else "%s it." % next.capitalize(),
				retarget, "先别动。" if cn else "Cancel."]
	var result := []
	var last := ""
	for id: String in NAMES:
		if levels[id] != GOAL[id] and result.size() < 3:
			result.append(cue(id, suggestion(id), cn))
			last = id
	if result.is_empty():
		return [cue("rain", "mute", cn), cue("voice", "raise", cn), cue("bass", "lower", cn)]
	# Offer a genuine in-line correction when only one channel remains.
	if result.size() == 1:
		var other := "piano" if last != "piano" else "drums"
		var revised := "调高%s，不，%s%s。" % [NAMES[other], CN_VERB[suggestion(last)], NAMES[last]] if cn else \
				"Raise the %s, no, %s the %s." % [other, suggestion(last), last]
		result.append(revised)
	if result.size() == 2:
		result.append("先别动。" if cn else "Cancel.")
	return result
