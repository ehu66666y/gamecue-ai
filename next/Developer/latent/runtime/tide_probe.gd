extends RefCounted
## One local observer. Keep this file beside observation_forecast.gd.

const Forecast := preload("observation_forecast.gd")

var _gate: Forecast
var _user := 0
var _actor := 0
var _space := 0
var _weights := PackedInt32Array()


func _init(user: Variant, actor: Variant, fit: Variant) -> void:
	if not user is int or not actor is int or not fit is PackedByteArray \
			or fit.size() != 42 or fit.slice(0, 4) != "TID1".to_ascii_buffer():
		return
	var checksum := 2166136261
	for i in 38:
		checksum = ((checksum ^ fit[i]) * 16777619) & 0xffffffff
	if checksum != fit.decode_u32(38):
		return
	for i in 16:
		var value: int = fit.decode_s16(6 + 2 * i)
		if absi(value) > 8192:
			return
		_weights.append(value)
	if not _full_rank(0) or not _full_rank(8):
		return
	_user = user
	_actor = actor
	_space = (checksum & 0x7fffffff) | 1
	_gate = Forecast.new(user, actor, _space, 2, 1, 2, fit.decode_u16(4), 25)


func _full_rank(offset: int) -> bool:
	var aa := 0
	var bb := 0
	var ab := 0
	for i in range(offset, offset + 4):
		var a := _weights[i]
		var b := _weights[i + 4]
		aa += a * a
		bb += b * b
		ab += a * b
	return aa * bb - ab * ab >= (1 << 44)


func is_ready() -> bool:
	return _gate != null and _gate.is_ready()


func _encode(mask: Variant, samples: Variant, offset: int) -> Variant:
	if not mask is int or mask < 0 or mask > 15 or not samples is PackedInt32Array:
		return null
	var count := 0
	for i in 4:
		count += (mask >> i) & 1
	if samples.size() != count * 4:
		return null
	var vectors := PackedFloat32Array()
	for i in count:
		var a := 0
		var b := 0
		for j in 4:
			var v: int = samples[4 * i + j]
			if v < -4096 or v > 4096:
				return null
			a += v * _weights[offset + j]
			b += v * _weights[offset + 4 + j]
		vectors.append(a >> 9)
		vectors.append(b >> 9)
	return vectors


func begin(now: Variant, mask: Variant, source: Variant) -> Dictionary:
	if not is_ready():
		return {}
	var ticket := _gate.begin(_user, _actor, now, mask)
	if ticket.is_empty() or not _gate.predict(ticket, _user, _actor, _space, now,
			_encode(mask, source, 0)):
		return {}
	return ticket


func observe(ticket: Variant, sampled: Variant, now: Variant, mask: Variant,
		actual: Variant) -> Dictionary:
	if not is_ready():
		return {}
	return _gate.observe(ticket, _user, _actor, _space, sampled, now, mask,
			_encode(mask, actual, 8))


func current(hint: Variant, now: Variant, mask: Variant) -> bool:
	return is_ready() and _gate.current(hint, _user, _actor, now, mask)


func revoke(ticket: Variant) -> bool:
	return is_ready() and _gate.revoke(ticket, _user, _actor)


func close() -> void:
	if _gate != null:
		_gate.close()
