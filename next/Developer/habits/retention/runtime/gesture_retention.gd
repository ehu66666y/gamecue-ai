extends RefCounted
## Optional game-thread owner of a scorer, direction and confirmed receipt history.

const Direction := preload("gesture_direction.gd")
const Habits := preload("gesture_habits.gd")
const Advisor := Direction.Advisor
const Frame := Direction.Frame
const WEEK := Advisor.HORIZON_MS
const WEEKS := 8
const HORIZON := WEEKS * WEEK
const CAPACITY := 64

var status: String:
	get:
		if not _ready:
			return "blocked"
		return "no_candidate" if _quiet and _direction.status == "unavailable" else _direction.status
var gesture: String:
	get: return _direction.gesture if _ready else ""
var weight: float:
	get: return _direction.weight if _ready else 0.0
var played: Array:
	get: return _ids.duplicate() if _ready else []

var _ready := false
var _quiet := false
var _direction: Direction
var _habits: Habits
var _catalog: Array = []
var _traits: Array = []
var _moments: Array = []
var _ids: Array = []
var _times: Array = []
var _turn: Advisor.Ticket
var _clock := 0


func _init(world: Variant, save: Variant, actor: Variant, catalog: Variant, moments: Variant,
		profile: Variant, allow_repeat: Variant = false, traits: Variant = []) -> void:
	_habits = Habits.new(profile, catalog)
	if not _habits.is_ready():
		return
	var d := Direction.new(world, save, actor, catalog, moments, allow_repeat, traits)
	if d.export_memory().is_empty():
		return
	_direction = d
	_catalog = catalog.duplicate()
	_traits = traits.duplicate()
	_moments = moments.duplicate()
	_ready = true


func is_ready() -> bool:
	return _ready


func interrupt() -> void:
	_turn = null
	if _direction != null:
		_direction.interrupt()


func end(turn: Variant) -> bool:
	if turn == null or not is_same(turn, _turn):
		return false
	_turn = null
	return _direction.end(turn)


func _block() -> void:
	interrupt()
	_ready = false
	_ids.clear()
	_times.clear()


func _drop_first() -> void:
	_ids.pop_front()
	_times.pop_front()


static func _number(n: Variant) -> bool:
	return n is int and n >= 0 and n <= Advisor.MAX_CLOCK


func _advance(now_ms: Variant, saving := false) -> bool:
	if not _ready:
		return false
	if not _number(now_ms) or now_ms < _clock:
		_block()
		return false
	if saving and (now_ms != _clock if _turn != null else not _direction.advance_idle(now_ms)):
		return false
	_clock = now_ms
	while not _times.is_empty() and now_ms - _times[0] >= HORIZON:
		_drop_first()
	return true


func _record(id: String, at: int) -> void:
	if _ids.size() == CAPACITY:
		_drop_first()
	_ids.append(id)
	_times.append(at)


func begin(worker: Direction.Worker, now_ms: Variant, frame: Frame, role: Variant = "",
		words: Variant = [], ttl_ms: Variant = 3500, observation: Variant = "") -> Advisor.Ticket:
	if not _advance(now_ms):
		return null
	var scores := {} if frame == null else _habits.scores(
		frame.plot, frame.beat, frame.tone, _traits, played, role, words)
	# Refresh and interrupt as usual, but avoid spending an advisor ticket.
	_quiet = scores.is_empty()
	_turn = _direction.begin(null if _quiet else worker, now_ms, frame, scores, ttl_ms, observation)
	return _turn


func _check_turn() -> void:
	if status not in ["waiting", "prepared", "playing", "visible"]:
		_turn = null


func tick(turn: Variant, now_ms: Variant, frame: Frame, emphasis: Variant, pace: Variant,
		fatigue: Variant, familiarity: Variant, energy: Variant, repeats: Variant = 1,
		witnessed_still: Variant = false) -> float:
	if turn == null or not is_same(turn, _turn) or not _advance(now_ms):
		return 0.0
	var value := _direction.tick(turn, now_ms, frame, emphasis, pace, fatigue, familiarity,
		energy, repeats, witnessed_still)
	if is_same(witnessed_still, true) and status == "still":
		_record("none", now_ms)
	_check_turn()
	return value


func confirm_visible(turn: Variant, now_ms: Variant, frame: Frame) -> bool:
	if turn == null or not is_same(turn, _turn) or not is_same(now_ms, _clock):
		return false
	var ok := _direction.confirm_visible(turn, now_ms, frame)
	if ok:
		_record(gesture, now_ms)
	_check_turn()
	return ok


func _header(checkpoint: int) -> String:
	return "GCHS1|" + str(checkpoint) + "|" + ",".join(_catalog)


## Persist atomically with the game's independent checkpoint number. During a line save
## at the latest tick. An empty result must not replace a save.
func capture(now_ms: Variant, checkpoint: Variant) -> String:
	if not _number(checkpoint) or not _advance(now_ms, true):
		return ""
	var receipts := PackedStringArray()
	for i in _ids.size():
		receipts.append(str(now_ms - _times[i]) + ":" + _ids[i])
	var body := _header(checkpoint) + "~" + _direction.export_memory() + "~" + \
		_direction.export_trends() + "~" + ",".join(receipts)
	return body + "~" + body.sha256_text()


func _column(id: String) -> int:
	return 0 if id == "none" else 1 + _catalog.find(id)


# import_memory already checked both formats. Only witnessed zeros are receipts.
# Each matched decision still has its exact beat and tone.
func _matches_history(memory: String, trends: String) -> bool:
	var width := _catalog.size() + 1
	var stride := _moments.size() * width
	var counts := PackedInt32Array()
	counts.resize(WEEKS * stride)
	var phase := 0
	if stride != 0:
		var weeks := trends.split("\n")
		phase = weeks[1].to_int()
		for i in range(2, weeks.size()):
			var fields := weeks[i].split("|")
			var offset := fields[0].to_int() * width
			for j in width:
				counts[offset + j] = fields[j + 1].to_int()

	var rows := memory.split("\n")
	var r := _ids.size() - 1
	var decisions := 0
	var last := -Advisor.DECISION_GAP_MS
	for i in range(rows.size() - 1, 0, -1):
		var row := rows[i].split("|")
		if row[0] == "observed":
			continue
		var age := row[1].to_int()
		if age - last < Advisor.DECISION_GAP_MS:
			return false
		last = age
		decisions += 1
		if r >= 0 and _clock - _times[r] <= age:
			if _clock - _times[r] != age or _ids[r] != row[6]:
				return false
			var slot := _moments.find(row[4] + "/" + row[5])
			if slot >= 0:
				var index := (0 if age <= phase else stride) + slot * width + _column(_ids[r])
				counts[index] -= 1
				if counts[index] < 0:
					return false
			r -= 1
		elif row[0] == "played":
			return false
	if r >= 0:
		var age: int = _clock - _times[r]
		if age - last < Advisor.DECISION_GAP_MS or (decisions < Advisor.CAPACITY_PER_KIND and age < WEEK):
			return false
	if stride == 0:
		return true

	# Older receipts no longer identify the moment. Each can account for at most one
	# count of the same ID and week, or none for an untracked moment.
	for receipt in range(r, -1, -1):
		@warning_ignore("integer_division")
		var week: int = (_clock - int(_times[receipt]) + WEEK - 1 - phase) / WEEK
		if week >= WEEKS:
			break
		for i in range(week * stride + _column(_ids[receipt]), (week + 1) * stride, width):
			if counts[i] > 0:
				counts[i] -= 1
				break

	# Only a full ring can evict receipts still covered by GCR1. Check the minimum
	# number of missing decisions fits in each bucket, including the gap at both edges.
	var earliest: int = _clock - _times[0] + Advisor.DECISION_GAP_MS if _ids.size() == CAPACITY else HORIZON
	for week in WEEKS:
		var missing := 0
		for i in range(week * stride, (week + 1) * stride):
			missing += counts[i]
		if missing == 0:
			continue
		var upper := phase + week * WEEK
		var oldest := maxi(earliest, upper - WEEK + 1) + (missing - 1) * Advisor.DECISION_GAP_MS
		if oldest > upper:
			return false
		earliest = oldest + Advisor.DECISION_GAP_MS
	return true


## Reject torn or mismatched saves. Failure interrupts and blocks until retry or clear.
func restore(snapshot: Variant, now_ms: Variant, checkpoint: Variant) -> bool:
	_block()
	if (_direction == null or not _number(now_ms) or not _number(checkpoint) or
			not snapshot is String or snapshot.length() > 16384):
		return false
	for i in snapshot.length():
		var c: int = snapshot.unicode_at(i)
		if c != 10 and (c < 32 or c > 126):
			return false
	var p: PackedStringArray = snapshot.split("~", true, 5)
	if (p.size() != 5 or p[0] != _header(checkpoint) or p[1].length() > 8192 or
			p[2].length() > 4096 or p[3].length() > CAPACITY * 44 - 1 or p[4].length() != 64 or
			snapshot.left(-65).sha256_text() != p[4]):
		return false
	var previous := HORIZON + Advisor.DECISION_GAP_MS - 1
	if not p[3].is_empty():
		var rows := p[3].split(",")
		if rows.size() > CAPACITY:
			return false
		for entry in rows:
			var pair := entry.split(":")
			if pair.size() != 2 or pair[0].length() > 10 or not pair[0].is_valid_int():
				return false
			var age := pair[0].to_int()
			if (age < 0 or str(age) != pair[0] or previous - age < Advisor.DECISION_GAP_MS or
					pair[1] != "none" and pair[1] not in _catalog):
				return false
			_record(pair[1], now_ms - age)
			previous = age
	_clock = now_ms
	_ready = _direction.import_memory(p[1], p[2], now_ms) and _matches_history(p[1], p[2])
	return _ready


func clear(now_ms: Variant) -> bool:
	_block()
	if _direction == null or not _direction.clear_memory(now_ms):
		return false
	_clock = now_ms
	_ready = true
	return true
