extends RefCounted
## Optional host-thread wrapper. The underlying StoryAdvisor owns every permission.

const Advisor := preload("story_advisor.gd")
const WEEKS := 8
const WEEK_MS := 604800000
const SAVE_LIMIT := 4096

var _story: Advisor
var _header := ""
var _catalog: Array = []
var _moments: Array = []
var _width := 0
var _stride := 0
var _counts := PackedByteArray()
var _clock := 0
var _phase := 0
var _slot := -1
var _beat := ""
var _tone := ""
var _blocked := true
var _speaking := false
var _ticket: Advisor.Ticket
var _selected := ""
var _prompt := ""
var _choices: Array = []


## Up to eight distinct beat/tone pairs. An empty array disables retention.
func _init(world: Variant, save: Variant, actor: Variant, catalog: Variant, moments: Variant,
		allow_repeat: Variant = false, traits: Variant = []) -> void:
	_story = Advisor.new(world, save, actor, catalog, allow_repeat, traits)
	if _story.export_memory().is_empty() or not moments is Array or moments.size() > 8:
		return
	for i in moments.size():
		var key: Variant = moments[i]
		if not key is String or key.length() > 65 or moments.find(key) != i:
			return
		var pair: PackedStringArray = key.split("/")
		if pair.size() != 2 or not _marker(pair[0]) or not _marker(pair[1]):
			return
	_moments = moments.duplicate()
	_catalog = catalog.duplicate()
	_width = catalog.size() + 1
	_stride = moments.size() * _width
	_counts.resize(WEEKS * _stride)
	_header = "GCR1|" + world + "|" + save + "|" + actor + "|" + ",".join(catalog) + "|" + ",".join(moments)
	_blocked = false


static func _marker(id: String) -> bool:
	if id.is_empty() or id.length() > 32:
		return false
	for c in id:
		if not (c >= "a" and c <= "z" or c >= "A" and c <= "Z" or c >= "0" and c <= "9" or c in "_.-"):
			return false
	return true


func interrupt() -> void:
	_ticket = null
	_selected = ""
	_beat = ""
	_tone = ""
	_speaking = false
	_slot = -1
	_prompt = ""
	_choices = []
	_story.interrupt()


# Most frames only advance the phase. Even a jump of years costs one bounded shift.
func _advance(now_ms: Variant) -> bool:
	if _blocked or not now_ms is int or now_ms < _clock or now_ms > Advisor.MAX_CLOCK:
		interrupt()
		_blocked = true
		return false
	var elapsed: int = now_ms - _clock + _phase
	_clock = now_ms
	_phase = elapsed % WEEK_MS
	if elapsed >= WEEK_MS and _stride != 0:
		@warning_ignore("integer_division")
		var shift := mini(WEEKS, elapsed / WEEK_MS) * _stride
		for i in range(_counts.size() - 1, -1, -1):
			_counts[i] = _counts[i - shift] if i >= shift else 0
	return true


func update(now_ms: Variant, scene: Variant, plot: Variant, beat: Variant, tone: Variant,
		speaking: Variant = true, paused: Variant = false, preparing: Variant = false) -> bool:
	var ok := _advance(now_ms) and _story.update(now_ms, scene, plot, beat, tone, speaking, paused, preparing)
	if not ok or paused:
		interrupt()
	else:
		_speaking = speaking
		if _stride != 0 and (_beat != beat or _tone != tone):
			_beat = beat
			_tone = tone
			_slot = _moments.find(beat + "/" + tone)
	return ok


func observe(now_ms: Variant, marker: Variant) -> bool:
	return _advance(now_ms) and _story.observe(now_ms, marker)


func request(now_ms: Variant, ttl_ms: Variant = 3500) -> Advisor.Ticket:
	if not _advance(now_ms):
		return null
	var ticket := _story.request(now_ms, ttl_ms)
	if ticket != null:
		_ticket = ticket
		_selected = ""
		# Godot ticket fields are display copies. Never read them back from the caller.
		_prompt = ticket.prompt
		_choices = ticket.choices.duplicate()
	return ticket


func pending(ticket: Variant, now_ms: Variant) -> bool:
	return (ticket is Advisor.Ticket and is_same(ticket, _ticket) and _advance(now_ms)
		and _story.pending(ticket, now_ms))


func prompt(ticket: Variant, now_ms: Variant) -> String:
	if not pending(ticket, now_ms):
		return ""
	if _slot < 0:
		return _prompt
	var weights := {}
	var total := 0
	for i in _choices.size() + 1:
		var id: String = "none" if i == 0 else _choices[i - 1]
		var column := 0 if i == 0 else 1 + _catalog.find(id)
		var index := _slot * _width + column
		var weight := 0
		for age in WEEKS:
			weight += _counts[age * _stride + index] * (WEEKS - age)
		weights[id] = weight
		total += weight
	var field := ',"weeks_same_beat_tone_weight":' + JSON.stringify(weights, "", false)
	if total == 0 or _prompt.length() + field.length() > 4096:
		return _prompt
	return _prompt.left(-1) + field + "}"


func _record(column: int) -> void:
	if _slot < 0:
		return
	var index := _slot * _width + column
	if _counts[index] < 255:
		_counts[index] += 1


## Explicit stillness receipt on the speaking frame, only for the worker's canonical zero.
func resolve(ticket: Variant, now_ms: Variant, wire: Variant, host_allows: Variant,
		witnessed_still: Variant = false) -> String:
	if not pending(ticket, now_ms):
		return ""
	_selected = _story.resolve(ticket, now_ms, wire, host_allows)
	if (witnessed_still is bool and witnessed_still and host_allows is bool and host_allows
			and _speaking and wire is String and wire == '{"choice":0}'):
		_record(0)
	return _selected


func report(ticket: Variant, now_ms: Variant, played: Variant) -> bool:
	if (not ticket is Advisor.Ticket or not is_same(ticket, _ticket) or _selected.is_empty()
			or not _advance(now_ms) or not _story.report(ticket, now_ms, played)):
		return false
	if played:
		_record(1 + _catalog.find(_selected))
	_selected = ""
	return true


func export_memory() -> String:
	return "" if _header.is_empty() else _story.export_memory()


func memory_summary() -> String:
	return _story.memory_summary()


func export_trends() -> String:
	if _stride == 0:
		return ""
	var text := _header + "\n" + str(_phase)
	for i in range(0, _counts.size(), _width):
		var any := false
		for j in _width:
			any = any or _counts[i + j] != 0
		if not any:
			continue
		@warning_ignore("integer_division")
		text += "\n" + str(i / _width)
		for j in _width:
			text += "|" + str(_counts[i + j])
	return text


static func _read(text: String, limit: int) -> int:
	if text.length() > 9 or not text.is_valid_int():
		return -1
	var n := text.to_int()
	return n if n >= 0 and n <= limit and str(n) == text else -1


# Return the weekly phase or -1 on failure. Do not mutate live counts while parsing.
func _restore(text: Variant, restored: PackedByteArray) -> int:
	if not text is String or text.length() > SAVE_LIMIT:
		return -1
	if _stride == 0:
		return 0 if text == "" else -1
	var lines: PackedStringArray = text.split("\n")
	var rows := WEEKS * _moments.size()
	if lines.size() < 2 or lines.size() > rows + 2 or lines[0] != _header:
		return -1
	var phase := _read(lines[1], WEEK_MS - 1)
	if phase < 0:
		return -1
	var last := -1
	for i in range(2, lines.size()):
		var row := lines[i].split("|")
		if row.size() != _width + 1:
			return -1
		var key := _read(row[0], rows - 1)
		if key <= last:
			return -1
		last = key
		var any := false
		for j in _width:
			var count := _read(row[j + 1], 255)
			if count < 0:
				return -1
			any = any or count != 0
			restored[key * _width + j] = count
		if not any:
			return -1
	return phase


func clear_memory(now_ms: Variant) -> bool:
	return _load_snapshots(null, "" if _stride == 0 else _header + "\n0", now_ms, true)


func import_memory(memory: Variant, trends: Variant, now_ms: Variant) -> bool:
	return _load_snapshots(memory, trends, now_ms, false)


func _load_snapshots(memory: Variant, trends: Variant, now_ms: Variant, clear: bool) -> bool:
	interrupt()
	_blocked = true
	if _header.is_empty():
		return false
	var restored := PackedByteArray()
	restored.resize(_counts.size())
	var phase := _restore(trends, restored)
	if phase < 0:
		return false
	var ok := _story.clear_memory(now_ms) if clear else _story.import_memory(memory, now_ms)
	if not ok:
		return false
	_counts = restored
	_phase = phase
	_clock = now_ms
	_blocked = false
	return true
