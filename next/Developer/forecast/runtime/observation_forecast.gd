extends RefCounted
## One host-owned observer and one outstanding sample. No inference or game actions.

const NORTH_MASK := 1
const EAST_MASK := 2
const SOUTH_MASK := 4
const WEST_MASK := 8
const _MAX_TICK := 0x7fffffff

var _user := 0
var _actor := 0
var _space := 0
var _width := 0
var _step := 0
var _ttl := 0
var _threshold := 0
var _margin := 0
var _clock := -1
var _last_start := -1
var _observed_mask := 0
var _active := {}
var _result := {}
var _predicted := false
var _norms := PackedFloat64Array()
var _expected := PackedFloat32Array()


static func _bounded(value: Variant, low: int, high: int) -> bool:
	return value is int and value >= low and value <= high


## Space is a version of the shared prediction/observation space. Zero disables.
func _init(user: Variant, actor: Variant, space: Variant, width: Variant, step: Variant = 1,
		ttl: Variant = 2, threshold: Variant = 250, margin: Variant = 50) -> void:
	if not _bounded(user, 1, _MAX_TICK) or not _bounded(actor, 1, 256) \
			or not _bounded(space, 1, _MAX_TICK) or not _bounded(width, 2, 4096) \
			or not _bounded(step, 1, 3600) or not _bounded(ttl, 1, 3600) \
			or not _bounded(threshold, 1, 2000) or not _bounded(margin, 1, 2000):
		return
	_user = user
	_actor = actor
	_space = space
	_width = width
	_step = step
	_ttl = ttl
	_threshold = threshold
	_margin = margin
	_expected.resize(4 * width)
	_norms.resize(4)


func is_ready() -> bool:
	return _space > 0


func _owner(user: Variant, actor: Variant) -> bool:
	return is_ready() and user is int and user == _user and actor is int and actor == _actor


func _owns(ticket: Variant, user: Variant, actor: Variant) -> bool:
	return _owner(user, actor) and not _active.is_empty() and is_same(ticket, _active)


func _advance(now: Variant) -> bool:
	if not _bounded(now, 0, _MAX_TICK) or now < _clock:
		return false
	_clock = now
	return true


func _forget_prediction() -> void:
	if _predicted:
		_expected.fill(0.0)
		_norms.fill(0.0)
	_predicted = false


func _reset() -> void:
	_forget_prediction()
	_active = {}
	_result = {}
	_observed_mask = 0


# Only callbacks for the active job may advance its clock, including duplicates.
func _live(ticket: Variant, user: Variant, actor: Variant, space: Variant, now: Variant) -> bool:
	if not _owns(ticket, user, actor) or not space is int or space != _space:
		return false
	if _advance(now) and now < ticket.expires:
		return true
	_reset()
	return false


## Call before dispatch. Keep the exact returned object rather than a copy.
func begin(user: Variant, actor: Variant, now: Variant, visible: Variant) -> Dictionary:
	if not _owner(user, actor):
		return {}
	if not _advance(now) or not _bounded(visible, 1, 15) or now > _MAX_TICK - _step - _ttl:
		_reset()
		return {}
	if now == _last_start:
		if not _active.is_empty() and visible != _active.visible:
			_reset()
		return {}
	_reset()
	_last_start = now
	_active = {"source": now, "due": now + _step, "expires": now + _step + _ttl, "visible": visible}
	_active.make_read_only()
	return _active


static func _count(mask: int) -> int:
	return (mask & 1) + ((mask >> 1) & 1) + ((mask >> 2) & 1) + ((mask >> 3) & 1)


## Predicted target vectors in source mask order, strictly before the target tick.
func predict(ticket: Variant, user: Variant, actor: Variant, space: Variant, now: Variant,
		vectors: Variant) -> bool:
	if not _live(ticket, user, actor, space, now) or _predicted or not _result.is_empty():
		return false
	if now >= ticket.due or not vectors is PackedFloat32Array \
			or vectors.size() != _count(ticket.visible) * _width:
		_reset()
		return false

	_predicted = true
	var i := 0
	for sector in 4:
		if (ticket.visible & (1 << sector)) == 0:
			continue
		var norm := 0.0
		for j in _width:
			var x: float = vectors[i]
			i += 1
			if not (absf(x) <= 1.0e6):
				_reset()
				return false
			norm += x * x
			_expected[sector * _width + j] = x
		if norm < 1.0e-12:
			_reset()
			return false
		_norms[sector] = norm
	return true


func _hint(response: String, reason: String, direction: int, deviation: int) -> Dictionary:
	_result = {"response": response, "reason": reason, "direction": direction,
			"deviation": deviation, "observed_at": _active.due, "expires": _active.expires}
	_result.make_read_only()
	return _result


## Only visible sectors at Due. Zero and an empty PackedFloat32Array mean loss.
func observe(ticket: Variant, user: Variant, actor: Variant, space: Variant, sampled: Variant,
		now: Variant, visible: Variant, vectors: Variant) -> Dictionary:
	if not _live(ticket, user, actor, space, now) or not _result.is_empty():
		return {}
	if not _predicted or not sampled is int or sampled != ticket.due \
			or now < sampled or not _bounded(visible, 0, 15) \
			or not vectors is PackedFloat32Array or vectors.size() != _count(visible) * _width:
		_reset()
		return {}

	var best := -1
	var second := -1
	var direction := 0
	var i := 0
	for sector in 4:
		var bit := 1 << sector
		if (visible & bit) == 0:
			continue
		var comparable: bool = (ticket.visible & bit) != 0
		var norm := 0.0
		var dot_product := 0.0
		for j in _width:
			var x: float = vectors[i]
			i += 1
			if not (absf(x) <= 1.0e6):
				_reset()
				return {}
			norm += x * x
			if comparable:
				dot_product += _expected[sector * _width + j] * x
		if norm < 1.0e-12:
			_reset()
			return {}
		if not comparable:
			continue
		var cosine := clampf(dot_product / sqrt(_norms[sector] * norm), -1.0, 1.0)
		var score := floori(1000.0 * (1.0 - cosine) + 0.5)
		if score > best:
			second = best
			best = score
			direction = sector + 1
		elif score > second:
			second = score

	_forget_prediction()
	_observed_mask = visible
	if best < 0:
		return _hint("ask", "lost" if visible == 0 else "unseen", 0, -1)
	if best >= _threshold:
		if second >= 0 and best - second < _margin:
			return _hint("ask", "ambiguous", 0, best)
		return _hint("look", "changed", direction, best)
	if (visible & ticket.visible) != ticket.visible:
		return _hint("ask", "partial", 0, best)
	return _hint("wait", "matched", 0, best)


## A visibility change permanently invalidates this hint.
func current(hint: Variant, user: Variant, actor: Variant, now: Variant, visible: Variant) -> bool:
	if not _owner(user, actor) or _result.is_empty() or not is_same(hint, _result):
		return false
	if _advance(now) and now < hint.expires and visible is int and visible == _observed_mask:
		return true
	_reset()
	return false


func revoke(ticket: Variant, user: Variant, actor: Variant) -> bool:
	if not _owns(ticket, user, actor):
		return false
	_reset()
	return true


## Terminal. On reload, user change or encoder change, construct a fresh instance.
func close() -> void:
	_reset()
	_space = 0
