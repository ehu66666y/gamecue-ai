extends RefCounted
## One cosmetic channel on the game thread. Begin once per line, sample without waiting.

const Retention := preload("gesture_retention.gd")
const Tendency := preload("gesture_tendency.gd")
const Actor := Retention.Direction.Actor
const Advisor := Retention.Advisor
const Frame := Retention.Frame
const Worker := Retention.Direction.Worker
const Player := Retention.Direction.Player
const Wire := Retention.Direction.Wire
const RECOVERY := 60000
const ZERO := '{"choice":0}'
const ONE := '{"choice":1}'


## Copied on construction. Local only is an explicit host policy, never an error fallback.
class Settings:
	extends RefCounted
	var local_only := false
	var reserve_ms := 650
	var minimum_ms := 120
	var cooldown_ms := 0
	var strength := 1000
	var soften := 120
	var seed := 0
	var model: Variant = null


var status: String:
	get: return _status
## Canonical reviewer vote. -1 means no valid vote, including local mode.
var review_choice: int:
	get: return _review_choice
var candidate: String:
	get: return _candidate
var gesture: String:
	get: return _gesture
var weight: float:
	get: return _weight
var played: Array:
	get: return _ids.duplicate() if _ready else []

var _ready := false
var _status := "blocked"
var _review_choice := -1
var _candidate := ""
var _gesture := ""
var _weight := 0.0
var _speaker: String
var _catalog: Array
var _traits: Array
var _settings: Settings
var _habits: Retention.Habits
var _actor: Actor
var _validator: Callable
var _ids := []
var _times := []
var _worker: Worker
var _turn: Advisor.Ticket
var _frame: Frame
var _player: Player
var _clock := 0
var _deadline := 0
var _wall_deadline := 0
var _end := 0
var _report_until := 0
var _sample_at := 0
var _revision := -1
var _job := 0
var _index := 0
var _speaking := false
var _approved := false
var _nominated := false
var _gain := 0.0


func _init(world: Variant, save: Variant, actor: Variant, catalog: Variant, moments: Variant,
		profile: Variant, allow_repeat: Variant = false, traits: Variant = [], settings: Settings = null) -> void:
	var s := settings if settings != null else Settings.new()
	if (s.reserve_ms < 0 or s.reserve_ms > Player.MAX_ID or s.minimum_ms < 1 or s.minimum_ms > 15000
			or s.cooldown_ms < 0 or s.cooldown_ms > RECOVERY or s.strength < 1 or s.strength > 1000
			or s.soften < 0 or s.soften > 1000 or not Player.new(1, s.model, s.seed).is_ready()):
		return
	_habits = Retention.Habits.new(profile, catalog)
	if not _habits.is_ready():
		return
	_actor = Actor.new(world, save, actor, catalog, moments, allow_repeat, traits)
	if _actor.export_memory().is_empty():
		return
	_settings = Settings.new()
	_settings.local_only = s.local_only
	_settings.reserve_ms = s.reserve_ms
	_settings.minimum_ms = s.minimum_ms
	_settings.cooldown_ms = s.cooldown_ms
	_settings.strength = s.strength
	_settings.soften = s.soften
	_settings.seed = s.seed
	_settings.model = s.model.duplicate() if s.model != null else null
	_speaker = actor
	_catalog = catalog.duplicate()
	_traits = traits.duplicate()
	# Only load-time validation needs another owner. Avoid capturing this object in the factory.
	_validator = _new_validator.bind(world, save, actor, _catalog, moments.duplicate(), profile, allow_repeat, _traits)
	_ready = true
	_status = "idle"


static func _new_validator(world: String, save: String, actor: String, catalog: Array, moments: Array,
		profile: String, allow_repeat: bool, traits: Array) -> Retention:
	return Retention.new(world, save, actor, catalog, moments, profile, allow_repeat, traits)


func is_ready() -> bool:
	return _ready


func _cut(reason: String) -> void:
	if _worker != null:
		_worker.cancel_job(_job)
	_worker = null
	_turn = null
	if _actor != null:
		_actor.interrupt()
	_player = null
	_candidate = ""
	_gesture = ""
	_weight = 0.0
	_status = reason if _ready else "blocked"


func interrupt() -> void:
	_cut("interrupted")


func end(turn: Variant) -> bool:
	if turn == null or not is_same(turn, _turn):
		return false
	interrupt()
	return true


func _block() -> void:
	_ready = false
	_cut("blocked")
	_ids.clear()
	_times.clear()
	_revision = -1
	_review_choice = -1


func _drop() -> void:
	_ids.pop_front()
	_times.pop_front()


func _advance(now_ms: Variant) -> bool:
	if not _ready:
		return false
	if not now_ms is int or now_ms < _clock or now_ms > Advisor.MAX_CLOCK:
		_block()
		return false
	_clock = now_ms
	while not _times.is_empty() and now_ms - _times[0] >= Retention.HORIZON:
		_drop()
	return true


func _record(id: String) -> void:
	if _ids.size() == Retention.CAPACITY:
		_drop()
	_ids.append(id)
	_times.append(_clock)


# Only project the advisor's compact v1 prompt. Narrow the offer and its weekly
# columns together, preserving all original integer text and recent history.
func _offer(text: String, choices: Array) -> String:
	const WEEKS := '"weeks_same_beat_tone_weight":{'
	var original := '"choices":["' + '","'.join(choices) + '"]'
	if not text.contains(original):
		return ""
	text = text.replace(original, '"choices":["' + _candidate + '"]')
	var w := text.find(WEEKS)
	if w >= 0:
		w += WEEKS.length()
		if not text.ends_with("}}") or w > text.length() - 2:
			return ""
		var columns := text.substr(w, text.length() - w - 2).split(",")
		if (columns.size() != choices.size() + 1 or not columns[0].begins_with('"none":')
				or not columns[_index].begins_with('"' + _candidate + '":')):
			return ""
		text = text.left(w) + columns[0] + "," + columns[_index] + "}}"
	return text if Wire.new().permitted(Advisor.INSTRUCTIONS, text, 1) else ""


func _refresh(f: Frame) -> bool:
	return f.speaking is bool and _actor.update(_clock, f.scene, f.plot, f.beat, f.tone,
		f.speaking, false, not f.speaking)


func _same_beat(f: Frame) -> bool:
	return (is_same(f.scene, _frame.scene) and is_same(f.plot, _frame.plot)
		and is_same(f.beat, _frame.beat) and is_same(f.tone, _frame.tone))


func _still_permitted(f: Frame, priority: Variant, remaining_ms: Variant) -> bool:
	# A repeated preparation frame can arrive after speech starts. Tick owns that transition.
	if (not is_same(f.allowed, true) or not _same_beat(f) or not f.speaking is bool
			or _frame.speaking and not f.speaking or not remaining_ms is int or remaining_ms <= 0
			or not priority is Dictionary or priority.size() > _catalog.size()):
		return false
	var permitted := false
	for id in priority:
		if _nominated and (not id is String or id not in _catalog):
			return false
		if not _nominated and not is_same(id, _candidate):
			continue
		var value: Variant = priority[id]
		if _nominated and (not value is int or value < 0 or value > 1000):
			return false
		if is_same(id, _candidate):
			permitted = value is int and value > 0 and value <= 1000
			if not _nominated:
				return permitted
	return permitted


## Consume an observation-only revision. A new revision retires any pending pose.
## Pass only facts perceived by this speaker. Never starts a worker or a gesture.
func witness(now_ms: Variant, frame: Frame, marker: Variant) -> bool:
	if (not _ready or frame == null or not is_same(frame.speaker, _speaker) or not frame.revision is int
			or frame.revision < _revision or frame.revision > Player.MAX_ID):
		return false
	if frame.revision == _revision:
		if (_turn != null and (not is_same(frame.allowed, true) or not _same_beat(frame)
				or _speaking and not is_same(frame.speaking, true))):
			_cut("interrupted")
		return false
	if not _advance(now_ms):
		return false
	_cut("guarded")
	_review_choice = -1
	_revision = frame.revision
	if (not is_same(frame.allowed, true) or not marker is String or marker.is_empty()
			or not _refresh(frame) or not _actor.observe(now_ms, marker)):
		return false
	_status = "observed"
	return true


## Increasing line revision. Missing/zero priorities forbid the pose. Null scores use GCH1.
func begin(worker: Worker, now_ms: Variant, frame: Frame, priority: Variant, remaining_ms: Variant,
		observation: Variant = "", role: Variant = "", words: Variant = [], scores: Variant = null) -> Advisor.Ticket:
	return _begin_line(worker, now_ms, frame, priority, remaining_ms, observation, role, words, scores, null)


## Nominate one authorized pose for review. Local-only settings skip this request.
func begin_cue(worker: Worker, now_ms: Variant, frame: Frame, cue: Variant, priority: Variant,
		remaining_ms: Variant, observation: Variant = "") -> Advisor.Ticket:
	return _begin_line(worker, now_ms, frame, priority, remaining_ms, observation, "", [], null,
			cue if cue is String else "")


# A null cue is reserved for begin. Invalid nominations retire the revision like any other skip.
func _begin_line(worker: Worker, now_ms: Variant, frame: Frame, priority: Variant, remaining_ms: Variant,
		observation: Variant, role: Variant, words: Variant, scores: Variant, cue: Variant) -> Advisor.Ticket:
	# An old onset does not own the active clock or ticket. Never resubmit a revision.
	if (not _ready or frame == null or not is_same(frame.speaker, _speaker) or not frame.revision is int
			or frame.revision < _revision or frame.revision > Player.MAX_ID):
		return null
	var nominated: bool = cue != null
	if frame.revision == _revision:
		if _turn != null and (_nominated != nominated or nominated and not is_same(cue, _candidate)
				or not _still_permitted(frame, priority, remaining_ms)):
			_cut("interrupted")
		return null
	if not _advance(now_ms):
		return null
	_cut("guarded")
	_review_choice = -1
	_revision = frame.revision
	if nominated:
		if cue not in _catalog:
			_status = "invalid"
			return null
		scores = {cue: 1000}
	if (not is_same(frame.allowed, true) or not _refresh(frame) or not observation is String
			or not observation.is_empty() and not _actor.observe(now_ms, observation)):
		return null
	var history := played
	if scores == null:
		scores = _habits.scores(frame.plot, frame.beat, frame.tone, _traits, history, role, words)
	var plan := Tendency.choose(_catalog, scores, priority, history, remaining_ms,
		_settings.reserve_ms, _settings.minimum_ms)
	if plan.reason != "review":
		_status = plan.reason
		return null
	var last := _ids.rfind(plan.candidate)
	var age := RECOVERY if last < 0 else mini(RECOVERY, _clock - _times[last])
	if age < _settings.cooldown_ms:
		_status = "cooldown"
		return null
	if (nominated and _settings.local_only) or (not _settings.local_only and (worker == null or not worker.ready)):
		_status = "unavailable"
		return null
	_wall_deadline = Time.get_ticks_msec() + plan.ttl_ms
	var ticket := _actor.request(now_ms, plan.ttl_ms)
	if ticket == null:
		_status = "cooldown"
		return null
	# Copy the display fields once, before returning the mutable Godot ticket.
	var choices := ticket.choices.duplicate()
	_index = 1 + choices.find(plan.candidate)
	if _index == 0:
		_cut("cooldown")
		return null
	_candidate = plan.candidate
	_nominated = nominated
	_frame = Frame.new(frame.speaker, frame.scene, frame.plot, frame.beat, frame.tone,
		frame.revision, frame.allowed, frame.speaking)
	_speaking = frame.speaking
	_deadline = _clock + plan.ttl_ms
	_end = _clock + remaining_ms
	@warning_ignore("integer_division")
	var loss := _settings.soften * (RECOVERY - age) / RECOVERY
	_gain = _settings.strength * (1000 - loss) / 1000000.0
	_approved = _settings.local_only
	if not _settings.local_only:
		var prompt := _offer(_actor.prompt(ticket, now_ms), choices)
		var left := _wall_deadline - Time.get_ticks_msec()
		if prompt.is_empty() or left <= 0:
			_cut("invalid" if prompt.is_empty() else "late")
			return null
		_job = worker.submit(Advisor.INSTRUCTIONS, prompt, 1, left)
		if _job <= 0:
			_cut("unavailable")
			return null
		_worker = worker
	_status = "prepared" if _worker == null else "waiting"
	_turn = ticket
	return ticket


func _review_expired() -> bool:
	return _clock >= _deadline or not _settings.local_only and Time.get_ticks_msec() >= _wall_deadline


func _live(f: Frame, pose_allowed: Variant) -> bool:
	if (f == null or not is_same(pose_allowed, true) or not is_same(f.allowed, true)
			or not is_same(f.speaker, _speaker) or not is_same(f.revision, _revision)
			or not _same_beat(f) or _speaking and not is_same(f.speaking, true) or not _refresh(f)):
		_cut("interrupted")
		return false
	_speaking = f.speaking
	# A timely start can use the reserved frames for its first visible receipt.
	if (_clock >= _end or _status != "visible"
			and (_review_expired() if _player == null else _clock >= _report_until)):
		_cut("finished" if _status == "visible" else "late")
		return false
	return true


func _receive(witnessed_still: Variant) -> bool:
	if not _actor.pending(_turn, _clock):
		_cut("late")
		return false
	if _worker != null:
		var reply := _worker.poll_job(_job)
		if reply == null:
			return false
		_worker = null
		if reply.error == "cancelled":
			_cut("interrupted")
			return false
		if _review_expired():
			_cut("late")
			return false
		if reply.job != _job or not reply.error.is_empty() or reply.wire not in [ZERO, ONE]:
			_cut("late" if reply.error == "timeout" else "invalid")
			return false
		_approved = reply.wire == ONE
		_review_choice = 1 if _approved else 0
		_status = "prepared"
	if not _speaking:
		return false
	if not _approved:
		if is_same(witnessed_still, true):
			_actor.resolve(_turn, _clock, ZERO, true, true)
			_record("none")
		_cut("still")
		return false
	_gesture = _actor.resolve(_turn, _clock, '{"choice":%d}' % _index, true)
	if _gesture == _candidate:
		return true
	_cut("invalid")
	return false


## Supply live permission for candidate on every sample. Replace the previous weight, including zero.
func tick(turn: Variant, now_ms: Variant, frame: Frame, pose_allowed: Variant, emphasis: Variant,
		pace: Variant, fatigue: Variant, familiarity: Variant, energy: Variant,
		repeats: Variant = 1, witnessed_still: Variant = false) -> float:
	if turn == null or not is_same(turn, _turn) or not _advance(now_ms) or not _live(frame, pose_allowed):
		return 0.0
	if _player == null:
		if not _receive(witnessed_still):
			return 0.0
		_player = Player.new(1, _settings.model, _settings.seed)
		if not _player.try_start(1, 1 + (_revision & 65535), now_ms,
				emphasis, pace, fatigue, familiarity, energy, repeats):
			_actor.report(turn, now_ms, false)
			_cut("invalid")
			return 0.0
		_report_until = now_ms + Advisor.REPORT_WINDOW_MS
		_status = "playing"
	_sample_at = now_ms
	_weight = _player.sample(1, now_ms) * _gain
	if not _player.is_active():
		_cut("finished" if _status == "visible" else "unseen")
	return _weight


## Only call after this exact sample contributed to a visible pose.
func confirm_visible(turn: Variant, now_ms: Variant, frame: Frame, pose_allowed: Variant) -> bool:
	if (turn == null or not is_same(turn, _turn) or _status != "playing" or not is_same(now_ms, _sample_at)
			or not _live(frame, pose_allowed) or _weight <= 0.0):
		return false
	if not _actor.report(turn, now_ms, true):
		_cut("unseen")
		return false
	_record(_gesture)
	_status = "visible"
	return true


## GCHS1, compatible with GestureRetention. Keep the previous save if this returns an empty string.
func capture(now_ms: Variant, checkpoint: Variant) -> String:
	if not _ready or not checkpoint is int or checkpoint < 0 or checkpoint > Advisor.MAX_CLOCK:
		return ""
	if (_turn != null and now_ms is int and now_ms > _clock) or not _advance(now_ms):
		return ""
	if _turn == null and not _actor.update(now_ms, "idle", "idle", "idle", "idle", false):
		return ""
	var rows := PackedStringArray()
	for i in _ids.size():
		rows.append(str(_clock - _times[i]) + ":" + _ids[i])
	var body := ("GCHS1|" + str(checkpoint) + "|" + ",".join(_catalog) + "~"
		+ _actor.export_memory() + "~" + _actor.export_trends() + "~" + ",".join(rows))
	return body + "~" + body.sha256_text()


func restore(snapshot: Variant, now_ms: Variant, checkpoint: Variant) -> bool:
	_block()
	if not _validator.is_valid() or not _validator.call().restore(snapshot, now_ms, checkpoint):
		return false
	var fields: PackedStringArray = snapshot.split("~")
	if not _actor.import_memory(fields[1], fields[2], now_ms):
		return false
	if not fields[3].is_empty():
		for entry in fields[3].split(","):
			var row := entry.split(":")
			_times.append(now_ms - row[0].to_int())
			_ids.append(row[1])
	_clock = now_ms
	_status = "idle"
	_ready = true
	return true


func clear(now_ms: Variant) -> bool:
	_block()
	if not _validator.is_valid() or not _actor.clear_memory(now_ms):
		return false
	_clock = now_ms
	_status = "idle"
	_ready = true
	return true
