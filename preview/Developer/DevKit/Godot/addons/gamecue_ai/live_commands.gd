extends RefCounted
## One game-thread command stream per actor. Only supply visible, permitted objects.
## The host owns the world, permissions and effects. Actors can share one world ledger.
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Rules := preload("res://addons/gamecue_ai/rules.gd")
const Language := preload("res://addons/gamecue_ai/command_language.gd")
const ITEM_FIELDS := ["id", "generation", "label", "search", "verbs", "tags", "names",
	"distance", "alignment", "player_distance", "horizontal"]
const MAX_ITEMS := 128
const EMPTY := {}

# Keep only public descriptors. Never retain distances, available actions,
# permissions or observations. Revalidate even assignments via Object.set().
var _prepared: Dictionary = EMPTY:
	set(source):
		if source.size() > MAX_ITEMS:
			_prepared = EMPTY
			return
		var checked := {}
		for row in source.values():
			if not _valid_row(row) or not _frozen(row) or checked.has(row.id):
				checked.clear()
				break
			var info := {"generation": row.generation, "label": row.label,
				"search": row.get("search", row.label), "names": row.names}
			info.make_read_only()
			checked[row.id] = info
		checked.make_read_only()
		_prepared = checked
const Lexicon := preload("res://addons/gamecue_reader/scene_lexicon.gd")
# The only assignment accepted here is a full, validated live frame.
# Object.set cannot inject a manufactured index or a permission grant.
var _scene: Dictionary = EMPTY:
	set(source):
		_scene = EMPTY
		if not source.is_empty() and not _in_callback and _language != null and _ledger != null and \
				not _view(source).is_empty():
			_scene = Lexicon.compile_frame(source, _ledger._epoch)
# Negative after an explicit choice or after one build. A changing roster
# must never force a rebuild on every input. Stale entries are dropped before use.
var _auto_reads := 0
var _language: Language
var _verbs := {}
var _ledger: Ledger
var _snapshot := {}
var _current := {}
var _epoch := 0
var _ttl := 300
var _in_callback := false
var _revoked := false


## Optional, after configure. Pass at most 128 deeply frozen public rows
## (e.g. from Perception.Catalog.prepare). Reconfigure or prepare([]) to release.
## No permissions are cached. Still pass a fresh, permitted list each time.
func prepare(rows: Array) -> bool:
	if _in_callback:
		_revoked = true
		return false
	if rows.size() > MAX_ITEMS:
		_prepared = EMPTY
		return false
	var source := {}
	for i in rows.size():
		source[i] = rows[i]
	_prepared = source
	return _prepared.size() == rows.size()


## Copy the offline vocabulary. For shared claims, pass one ledger initialized
## with world.reset(1). Reset it with a higher epoch on load. Private ledgers
## get a fresh epoch on each configuration.
## Failed configuration also revokes the previous command.
func configure(verbs: Dictionary, addresses: Array = [], ttl: int = 300, world: Ledger = null,
		strict_reference: bool = false) -> bool:
	if _in_callback:
		_revoked = true
		return false
	invalidate()
	_scene = EMPTY
	_auto_reads = 0
	_language = null
	_prepared = EMPTY
	_verbs = {}
	if ttl < 1 or ttl > 36000:
		return false
	var schema := {}
	for verb in verbs:
		if not verbs[verb] is Array:
			return false
		schema[verb] = verbs[verb].duplicate()
	var language := Language.new()
	if not language.configure(schema, addresses.duplicate(), strict_reference):
		return false
	if world == null:
		world = Ledger.new()
		world.reset(world.get_instance_id() & 0x7fffffffffffffff)
	if world._epoch < 1:
		return false
	_ledger = world
	_language = language
	_verbs = schema
	_ttl = ttl
	return true


## Read-only from the host's perspective. Keep the displayed token from button down.
func current() -> Dictionary:
	return _current.duplicate()


## Call on manual takeover, disable or scene exit. No effect runs on cancellation.
func invalidate() -> void:
	if _in_callback:
		_revoked = true
		return
	_release()
	_current = {}


func _release() -> void:
	# Another actor can advance the shared clock while this actor waits.
	if not _snapshot.is_empty() and _ledger._epoch == _epoch:
		_ledger.cancel(_snapshot.actor, _current.token, _ledger._now)
	_snapshot = {}



# Common labels, names and IDs stay in native String methods. Unusual
# characters, including non-BMP names, use the full validator. This checks
# precisely the ledger fields; do not skip validation on unselected items.
static var _ordinary := RegEx.create_from_string("[^a-zA-Z0-9 ._:/()\\-\\x{3400}-\\x{9fff}]")


static func _plain(input: Variant, limit: int) -> bool:
	if not input is String:
		return false
	var value: String = input
	if value.length() > limit or value.strip_edges().is_empty():
		return false
	return _ordinary.search(value) == null or Rules.plain(value, limit)


static func _ids(values: Variant) -> bool:
	if not values is Array or values.size() > 32:
		return false
	for input in values:
		if not input is String:
			return false
		var entry: String = input
		if entry.length() > 64:
			return false
		if not entry.is_valid_ascii_identifier() and not Rules.valid_id(entry, 64):
			return false
	return true


static func _measured(value: Variant) -> bool:
	return (value is float or value is int) and is_finite(value)


static func _description(item: Dictionary) -> bool:
	if not item.id.is_valid_ascii_identifier() and not Rules.valid_id(item.id, 64):
		return false
	if not item.get("generation") is int or item.generation < 1 or not _plain(item.get("label"), 128):
		return false
	if item.has("search") and not _plain(item.search, 128):
		return false
	if not item.get("names") is Array or item.names.size() > 16:
		return false
	for alias in item.names:
		if not _plain(alias, 64):
			return false
	return true


static func _valid(source: Variant, prepared: Dictionary = EMPTY, expected: Variant = null) -> bool:
	if not source is Dictionary:
		return false
	var item: Dictionary = source
	if not item.get("id") is String or item.id.length() > 64:
		return false
	var info: Variant = null if expected != null else prepared.get(item.id)
	if expected != null:
		if not Lexicon.agrees(item, expected):
			return false
	elif info == null or not is_same(info.generation, item.get("generation")) or \
			not is_same(info.label, item.get("label")) or not is_same(info.search, item.get("search", info.label)) or \
			not is_same(info.names, item.get("names")):
		if not _description(item):
			return false
	if not _ids(item.get("verbs")) or item.verbs.is_empty() or not _ids(item.get("tags")):
		return false
	return _measured(item.get("distance")) and item.distance >= 0 and \
			_measured(item.get("alignment")) and absf(item.alignment) <= 1


static func _frozen(item: Dictionary) -> bool:
	return item.is_read_only() and item.verbs.is_read_only() and item.names.is_read_only() and item.tags.is_read_only()


static func _valid_row(source: Variant, prepared: Dictionary = EMPTY, expected: Variant = null) -> bool:
	if not _valid(source, prepared, expected):
		return false
	var item: Dictionary = source
	# _valid checked all eight required fields and search, if present.
	var horizontal: bool = item.has("horizontal")
	var distance: bool = item.has("player_distance")
	if item.size() != ITEM_FIELDS.size() - 3 + int(item.has("search")) + int(horizontal) + int(distance):
		return false
	if horizontal and not _measured(item.horizontal):
		return false
	return not distance or (_measured(item.player_distance) and item.player_distance >= 0)


# Compare by ID, independent of sensor iteration order. Keep integer generations
# and revisions intact. A JSON or float round trip can lose identity bits.
static func _view(frame: Dictionary, prepared: Dictionary = EMPTY, scene: Dictionary = EMPTY) -> Dictionary:
	if frame.size() != 3 or not Rules.valid_id(frame.get("actor"), 64):
		return {}
	if not frame.get("revision") is int or frame.revision < 0:
		return {}
	if not frame.get("items") is Array or frame.items.size() > MAX_ITEMS:
		return {}
	var prepared_scene := not scene.is_empty()
	if prepared_scene and (frame.actor != scene.actor or frame.items.size() != scene.rows.size()):
		return {}
	var objects := {}
	for item in frame.items:
		var expected: Variant = scene.rows[objects.size()] if prepared_scene else null
		if not _valid_row(item, prepared, expected) or objects.has(item.id):
			return {}
		objects[item.id] = item
	return {"actor": frame.actor, "revision": frame.revision, "items": objects}


func _reply(route: String, reason: String, receipt := {}) -> Dictionary:
	_current = {"route": route, "reason": reason, "can_confirm": route == "preview",
		"token": receipt.get("token", ""), "verb": receipt.get("verb", ""), "target": receipt.get("target", "")}
	return current()


## Every new input revokes the previous preview or running action. A frame has
## actor, revision and items. Each ledger item may add player_distance and horizontal.
## offered_verb supplies context when the player answers a host question.
func ask(text: String, frame: Dictionary, tick: int, offered_verb: String = "") -> Dictionary:
	return _read(text, frame, tick, offered_verb, null)


func _read(text: String, frame: Dictionary, tick: int, offered_verb: String, scope: Variant, scan: Variant = null) -> Dictionary:
	if _in_callback:
		_revoked = true
		return {"route": "stale", "reason": "reentrant", "can_confirm": false, "token": "", "verb": "", "target": ""}
	invalidate()
	_forget_foreign_scene(frame)
	if _language == null:
		return _reply("stale", "unconfigured")
	if tick < _ledger._now or tick > 0x7fffffffffffffff - _ttl:
		return _reply("stale", "invalid_tick")
	_ledger.advance(tick)
	if Language._withdrawn(text):
		return _reply("cancel", "withdrawn")
	var view := _view(frame, _prepared, _scene)
	if view.is_empty() and not _scene.is_empty():
		# A missing row, permutation, bad field or changed descriptor drops the
		# complete index. Retry the normal validation path on this same input.
		_scene = EMPTY
		view = _view(frame, _prepared)
	if view.is_empty():
		return _reply("stale", "invalid_context")
	if scan != null:
		# Include registration in the third Ask. No idle-time work or prewarming.
		if _auto_reads >= 0 and _scene.is_empty() and frame.items.size() <= 24:
			_auto_reads += 1
			if _auto_reads >= 3:
				_auto_reads = -1
				var terms: int = frame.items.size()
				for item: Dictionary in frame.items:
					terms += item.names.size()
				if terms >= 16 and terms <= 256:
					_scene = frame
		scan.scene = _scene
	var choice := _language._read(text, frame.items, offered_verb, scope, scan, _scene)
	if choice.route != "preview":
		return _reply(choice.route, choice.reason)
	if offered_verb != "" and not _verbs.has(offered_verb):
		return _reply("clarify", "unavailable")
	return _issue(choice, view, tick)


func _issue(choice: Dictionary, view: Dictionary, tick: int) -> Dictionary:
	if view.is_empty() or _in_callback or not _snapshot.is_empty() or tick < _ledger._now or tick > 0x7fffffffffffffff - _ttl:
		return _reply("stale", "invalid_context")
	if not _verbs.has(choice.verb) or not view.items.has(choice.target) or \
			choice.verb not in view.items[choice.target].verbs:
		return _reply("clarify", "unavailable")
	# The receipt only needs the proposed target. Retain the entire perceived
	# frame privately below to detect any changes, including other candidates.
	var observed := _ledger.observe(view.actor, tick, [view.items[choice.target]], [], _ttl)
	if observed.is_empty():
		return _reply("blocked", "busy")
	var receipt := _ledger.propose(view.actor, observed.token, tick, choice.verb, [choice.target])
	if receipt.get("state") != "preview":
		_ledger.cancel(view.actor, observed.token, tick)
		return _reply("clarify", "unavailable")
	_epoch = observed.epoch
	# Read-only records may be reused by a spatial index. Share only after
	# checking all mutable descendants. A frozen dictionary with a mutable
	# names array still needs a deep copy.
	for id in view.items:
		var item: Dictionary = view.items[id]
		if not _frozen(item):
			view.items[id] = item.duplicate(true)
	_snapshot = view
	return _reply("preview", choice.reason, receipt)


## Start only the displayed preview. The synchronous guard receives the ledger
## command and returns "" to allow, a public reason ID to block, or null if unknown.
func confirm(token: String, frame: Dictionary, tick: int, guard: Callable) -> bool:
	return _transition(token, frame, tick, guard, Callable(), false)


## Recheck the running command and call the effect once. The effect must apply
## and verify the host change synchronously. Neither callback may re-enter this stream.
func settle(token: String, frame: Dictionary, tick: int, guard: Callable, effect: Callable) -> bool:
	return _transition(token, frame, tick, guard, effect, true)


# The stored copy already passed full validation. Compare its contents
# directly instead of allocating and verifying every string on four more
# traversals. A permutation of the same set is valid. Numeric IDs and
# generations must preserve their type as well as their value.
func _matches(frame: Dictionary) -> bool:
	if frame.size() != 3 or not frame.get("actor") is String or frame.actor != _snapshot.actor:
		return false
	if not frame.get("revision") is int or frame.revision != _snapshot.revision:
		return false
	if not frame.get("items") is Array or frame.items.size() != _snapshot.items.size():
		return false
	# Ordered scans often return the very same immutable rows. Compare every
	# reference, including after the guard. New rows and permutations take
	# the full by-ID path below. Mutable rows were copied at proposal time.
	var ordered := true
	var previous: Array = _snapshot.items.values()
	var visible: Array = frame.items
	for i in visible.size():
		if not is_same(visible[i], previous[i]):
			ordered = false
			break
	if ordered:
		return true
	var seen := {}
	for item in frame.items:
		if not item is Dictionary or not item.get("id") is String or not item.get("generation") is int:
			return false
		var old: Variant = _snapshot.items.get(item.id)
		if old == null or seen.has(item.id) or (not is_same(old, item) and (item.generation != old.generation or old != item)):
			return false
		seen[item.id] = true
	return true


func _check(command: Dictionary, frame: Dictionary, guard: Callable) -> Variant:
	if not guard.is_valid():
		return null
	var result: Variant = guard.call(command)
	if _revoked or not _matches(frame):
		return "context_changed"
	return result


func _transition(token: String, frame: Dictionary, tick: int, guard: Callable, effect: Callable, settling: bool) -> bool:
	var required := "running" if settling else "preview"
	if _in_callback or token.is_empty() or _current.get("token") != token or _current.get("route") != required:
		return false
	_current.can_confirm = false
	if tick < _ledger._now or _ledger._epoch != _epoch or not _matches(frame):
		_release()
		_current.route = "stale"
		_current.reason = "invalid_tick" if tick < _ledger._now else "context_changed"
		return false
	_in_callback = true
	_revoked = false
	var checked := _check.bind(frame, guard)
	var result: Dictionary
	if settling:
		result = _ledger.settle(_snapshot.actor, token, tick, checked, effect)
	else:
		result = _ledger.confirm(_snapshot.actor, token, tick, checked)
	_in_callback = false
	if _revoked or result.is_empty():
		invalidate()
		return false
	_current.route = "stale" if result.state == "cancelled" else result.state
	_current.reason = result.reason if result.reason != "" else result.state
	if result.state != "running":
		_snapshot = {}
	return result.state == ("succeeded" if settling else "running")


func _forget_foreign_scene(frame: Dictionary) -> void:
	if not _scene.is_empty() and (not is_same(frame.get("actor"), _scene.actor) or _ledger._epoch != _scene.epoch):
		_scene = EMPTY
