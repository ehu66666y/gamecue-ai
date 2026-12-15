extends RefCounted
## One game-thread undo slot for one actor and ledger. Keep this port private
## to the game. Only its explicit confirm() can call the restore callback.

const REVIEWS := [
	"撤销", "撤回", "撤销上一步", "撤回上一步",
	"撤销刚才的调整", "撤销上次调整", "撤销刚才那次调整", "撤销刚才这一步",
	"把刚才那步撤了", "撤掉上一步", "退回上一步", "还原上一步",
	"undo", "undo that", "undo it", "undo the last change",
	"undo last change", "undo my last change", "revert the last change", "revert that change",
	"undo that last step", "undo that please", "please undo that", "please undo",
	"请撤销", "帮我撤销上一步", "请撤销上一步"
]

## Interpret a complete request only while an unspent review offer exists.
## This predicate never issues, approves or executes a change.
static func requests_review(words: String) -> bool:
	if words.is_empty() or words.to_utf16_buffer().size() > 160:
		return false
	for i in words.length():
		if words.unicode_at(i) < 32:
			return false
	var key := words.lstrip(" ").rstrip(" ").rstrip(".。!！").rstrip(" ").to_lower()
	return key in REVIEWS

const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const EMPTY := {}
const MAX_TICK := 0x7fffffffffffffff
var _world: Ledger
var _actor: String
var _settle: Callable
var _allowed: Callable
var _restore: Callable
var _window: int
var _source := EMPTY
var _proof := ""
var _change := EMPTY
var _last := 0
var _busy := false
var _reviewed := false
var _writing := false
var _issued := false
var _claim := ""


## Bind CommandPort.settle or DialoguePort.settle. allowed(change) checks
## permission, generation, revision and after-value. restore(change, can_write)
## repeats those checks and calls can_write once immediately before writing.
func _init(world: Ledger, actor: String, settle_command: Callable, allowed: Callable,
		restore: Callable, window := 180) -> void:
	_world = world
	_actor = actor
	_settle = settle_command
	_allowed = allowed
	_restore = restore
	_window = window


## At input onset, takeover, disable or unload. Never writes game state.
func invalidate() -> void:
	_source = EMPTY
	_proof = ""
	_change = EMPTY
	_reviewed = false
	_writing = false
	_issued = false
	_claim = ""


## Use in place of the original settlement. Returns the forward effect result.
func settle(displayed: Dictionary, tick: int) -> bool:
	invalidate()
	if _busy or not _settle.is_valid():
		return false
	_busy = true
	_source = displayed
	_last = tick
	var ok := is_same(_settle.call(displayed, tick), true)
	_source = EMPTY
	var proof := _world.receipt(_actor, _proof) if ok and not _proof.is_empty() else EMPTY
	_proof = ""
	if proof.get("state") != "succeeded" or proof.reason != "verified" or \
			proof.tick != tick or proof.epoch != _world._epoch or tick != _world._now:
		invalidate()
	_busy = false
	return ok


## Stage one reversible integer change inside the actual verified effect.
func record(owner: Ledger, action: Dictionary, before: Variant, after: Variant, revision: Variant) -> bool:
	if _source.is_empty() or not _proof.is_empty() or _world == null or not is_same(owner, _world) or \
			_window < 1 or _window > 36000 or _last > MAX_TICK - _window or _last != _world._now or \
			not before is int or not after is int or before == after or not revision is int or \
			revision < 1 or revision == MAX_TICK or not action.get("token") is String:
		invalidate()
		return false
	var row := _world._get_row(_actor, action.token)
	if not _world._inside or row.get("state") != "running" or _world._result(row) != action or \
			action.verb != _source.get("verb") or action.target != _source.get("target"):
		invalidate()
		return false
	_proof = action.token
	# Freeze scalar fields from the ledger and the verified host write. Never
	# retain the caller's mutable action dictionary or expose the receipt token.
	_change = {"actor": _actor, "epoch": _world._epoch, "target": row.target, "verb": row.verb,
			"generation": row.frame.objects[row.target].generation, "revision": revision,
			"before": before, "after": after, "expires": _last + _window}
	_change.make_read_only()
	return true


func _live(item: Dictionary, tick: int) -> bool:
	return not item.is_empty() and is_same(item, _change) and item.epoch == _world._epoch and \
			tick >= _last and tick >= _world._now and tick < item.expires


func _permitted(item: Dictionary, tick: int) -> bool:
	return _live(item, tick) and _allowed.is_valid() and is_same(_allowed.call(item), true) and _live(item, tick)


## Keep this exact, read-only dictionary. Reopening cannot extend the deadline.
func review(tick: int) -> Dictionary:
	if _busy or not _live(_change, tick):
		invalidate()
		return EMPTY
	_busy = true
	_last = tick
	_reviewed = _permitted(_change, tick)
	if not _reviewed:
		invalidate()
	_busy = false
	return _change


func _check(_request: Dictionary, item: Dictionary, tick: int) -> String:
	return "" if _permitted(item, tick) else "unavailable"


func _can_write(item: Dictionary, tick: int) -> bool:
	if not _writing or _issued or not _live(item, tick):
		return false
	_issued = true
	return true


func _apply(claim: Dictionary, item: Dictionary, tick: int) -> bool:
	if _claim.is_empty() or claim.get("token") != _claim or _writing or _issued or \
			not _restore.is_valid() or not _live(item, tick):
		return false
	_claim = ""
	_writing = true
	var ok := is_same(_restore.call(item, _can_write.bind(item, tick)), true)
	_writing = false
	return ok and _issued and _live(item, tick)


## One deliberate press. Share target exclusion with normal commands only
## during this transaction. Never hold a claim while the review is displayed.
func confirm(displayed: Dictionary, tick: int) -> bool:
	if _busy:
		invalidate()
		return false
	if not _reviewed or not is_same(displayed, _change):
		return false
	if not _live(displayed, tick):
		invalidate()
		return false
	_busy = true
	_reviewed = false
	var item := {"id": displayed.target, "generation": displayed.generation, "label": "undo",
			"verbs": ["undo"], "tags": [], "names": [], "distance": 0, "alignment": 0}
	var frame := _world.observe(_actor, tick, [item], [], displayed.expires - tick)
	var ok := false
	if not frame.is_empty():
		var check := _check.bind(displayed, tick)
		if _world.propose(_actor, frame.token, tick, "undo", [displayed.target]).get("state") == "preview" and \
				_world.confirm(_actor, frame.token, tick, check).get("state") == "running":
			_claim = frame.token
			var result := _world.settle(_actor, frame.token, tick, check, _apply.bind(displayed, tick))
			ok = result.get("state") == "succeeded" and _live(displayed, tick)
		_world.cancel(_actor, frame.token, tick)
	invalidate()
	_busy = false
	return ok
