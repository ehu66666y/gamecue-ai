extends RefCounted
## One game-owned receiver per actor. Imported data can select a cosmetic track, never a method or a node.
const Schema := preload("res://addons/gamecue_ai/cuepack_schema.gd")
const Timeline := preload("res://addons/gamecue_ai/motion_timeline.gd")
var _binding: Dictionary
var _encoder: Dictionary
var _current := {}
var _previous := {}
var _pending := {}
var _timeline: RefCounted
var _playing := {}
var _revision := 0
var _clock := -1
var revision: int:
	get:
		return _revision


func _init(binding: Dictionary, encoder: Dictionary = {}) -> void:
	_binding = binding.duplicate(true)
	_encoder = encoder.duplicate(true)


static func _mapping(table: Variant) -> bool:
	if not table is Dictionary or table.size() > 64:
		return false
	var seen := {}
	for name in table:
		if not Schema.identifier(name) or not Schema.identifier(table[name]) or seen.has(table[name]):
			return false
		seen[table[name]] = true
	return true


func _incompatible(meta: Dictionary) -> String:
	if not Schema.fields(_binding, ["role", "actorId", "rig", "unit", "actions", "channels"]) or \
			not Schema.identifier(_binding.actorId) or not _mapping(_binding.actions) or not _mapping(_binding.channels):
		return "invalid_binding"
	for name in ["role", "rig", "unit"]:
		if not _binding[name] is String or meta[name] != _binding[name]:
			return "incompatible_" + name
	return ""


func _head_status(pack: Dictionary, report: Dictionary) -> String:
	if pack.head.is_empty():
		return "absent"
	if report.mode == "curves":
		return "disabled_curves_only"
	if pack.head.bindingSha256 != pack.basis:
		return "disabled_binding"
	if _encoder.is_empty():
		return "disabled_no_encoder"
	if _encoder != pack.head.encoder:
		return "disabled_encoder"
	for event in pack.head.labels:
		if event not in report.enabled:
			return "disabled_event"
	return "ready"


## Staging never changes playback. A failed import also invalidates any earlier staged candidate.
func stage(path: String, mode := "full") -> Dictionary:
	_pending = {}
	if mode not in ["full", "curves"]:
		return {"ok": false, "error": "mode"}
	var pack := Schema.read_pack(path)
	if pack.has("error"):
		return {"ok": false, "error": pack.error}
	var meta: Dictionary = pack.meta
	var report := {"ok": false, "id": meta.id, "revision": int(meta.revision), "mode": mode,
		"author": meta.author, "license": meta.license, "languages": meta.languages,
		"sha256": pack.sha256, "enabled": [], "ignored": {}, "head": "disabled"}
	if not _current.is_empty() and (meta.id != _current.meta.id or meta.revision <= _current.meta.revision):
		report.error = "wrong_id_or_revision"
		return report
	var problem := _incompatible(meta)
	if not problem.is_empty() and mode == "full":
		report.error = problem
		return report
	var missing := {}
	var tracks := {}
	for clip in pack.clips:
		tracks[clip.id] = []
		if mode == "curves":
			continue
		if not _binding.actions.has(clip.id):
			missing[clip.id] = "missing_action:" + clip.id
		for channel in clip.channels:
			if not _binding.channels.has(channel.name):
				missing[clip.id] = "missing_channel:" + channel.name
			tracks[clip.id].append(channel.name)
	# A missing beat disables its entire event, including lower-priority variants of that event.
	for rule in pack.rules:
		if mode == "curves":
			report.ignored[rule.eventId] = "curves_only"
		for beat in rule.beats:
			if missing.has(beat.intentId):
				report.ignored[rule.eventId] = missing[beat.intentId]
	var bound := []
	for rule in pack.rules:
		if not report.ignored.has(rule.eventId):
			bound.append(rule)
			if rule.eventId not in report.enabled:
				report.enabled.append(rule.eventId)
	report.head = _head_status(pack, report)
	if mode == "full" and bound.is_empty():
		report.error = "no_bound_events"
		return report
	report.ok = true
	pack.rules = bound
	pack.tracks = tracks
	pack.report = report
	_pending = pack
	return report.duplicate(true)


func _swap(next: Dictionary) -> bool:
	if next.is_empty() or _revision == 2147483647:
		return false
	var fresh := Timeline.new()
	if not next.rules.is_empty():
		if not fresh.configure(_binding.actorId, _revision + 1, next.rules):
			return false
		fresh.due.connect(_due)
	_timeline = fresh
	_current = next
	_revision += 1
	_pending = {}
	_playing.clear()
	return true


func activate() -> bool:
	var old := _current
	if not _swap(_pending):
		return false
	_previous = old
	return true


func rollback() -> bool:
	if not _swap(_previous):
		return false
	_previous = {}
	return true


func status() -> Dictionary:
	return _current.report.duplicate(true) if not _current.is_empty() else {}


func wording(event_id: String, language: String) -> Dictionary:
	if _current.is_empty() or event_id not in _current.report.enabled:
		return {}
	return _current.words[event_id].get(language, {}).duplicate(true)


## A compatible linear head may suggest an event ID. It never triggers that event.
func suggest(vector: Array) -> String:
	if _current.is_empty() or _current.report.head != "ready":
		return ""
	var head: Dictionary = _current.head
	if vector.size() != head.encoder.width:
		return ""
	var norm := 0.0
	for v in vector:
		if not Schema.numeric(v, -1.0, 1.0):
			return ""
		norm += v * v
	if absf(norm - 1.0) > 0.001:
		return ""
	var best := -INF
	var second := -INF
	var selected := ""
	for i in head.labels.size():
		var score: float = head.bias[i]
		for j in vector.size():
			score += head.weights[i][j] * vector[j]
		if score > best:
			second = best
			best = score
			selected = head.labels[i]
		else:
			second = maxf(second, score)
	return selected if best - second >= head.margin else ""


func trigger(event_id: String, tags: Array, for_revision: int, now_ms: int) -> bool:
	if _current.is_empty() or for_revision != _revision or event_id not in _current.report.enabled or \
			now_ms < 0 or now_ms < _clock or now_ms > Timeline.MAX_STAMP:
		return false
	_clock = now_ms
	return _timeline.trigger(event_id, tags, for_revision, now_ms)


func _due(cue: Dictionary) -> void:
	if cue.actorId != _binding.actorId or cue.revision != _revision:
		return
	for name in _current.tracks[cue.intentId]:
		_playing[name] = {"clip": cue.intentId, "start": cue.issuedMs}


## Keys are host-owned cosmetic slot names. Return neutral once at the end of a track.
func sample(now_ms: int) -> Dictionary:
	if _current.is_empty() or _current.report.mode != "full" or now_ms < 0 or now_ms < _clock or now_ms > Timeline.MAX_STAMP:
		return {}
	_clock = now_ms
	_timeline.tick(now_ms)
	var frame := {}
	for name in _playing.keys():
		var track: Dictionary = _playing[name]
		var value: Variant = _current.bank.sample(track.clip, name, now_ms - track.start)
		frame[_binding.channels[name]] = {"action": _binding.actions[track.clip], "value": 0.0 if value == null else value}
		if value == null:
			_playing.erase(name)
	return frame


func curve(clip: String, channel: String, elapsed_ms: float) -> Variant:
	if _current.is_empty() or _current.report.mode != "curves":
		return null
	return _current.bank.sample(clip, channel, elapsed_ms)
