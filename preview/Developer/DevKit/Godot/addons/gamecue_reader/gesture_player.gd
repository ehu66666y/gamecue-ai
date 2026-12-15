extends RefCounted
## One optional additive pose channel on one actor. Use a single game-thread clock.

const Weights := preload("gesture_weights.gd")
const MODEL_BYTES := 141
const HIDDEN_SCALE := 255 * 64
const OUTPUT_SCALE := HIDDEN_SCALE * 64
const MAX_ID := 2147483647

var _weights := PackedInt32Array()
var _x := PackedInt32Array()
var _hidden := PackedInt32Array()
var _single := PackedFloat32Array([0.0])
var _seed := 0
var _revision := 0
var _sequence := 0
var _now := 0
var _start := 0
var _pulse := 0
var _count := 0
var _attack := 0
var _hold := 0
var _fall := 0
var _from := 0.0
var _peak := 0.0
var _bend := 0.0
var _active := false
var _releasing := false


## Null selects the embedded profile. Explicit malformed bytes disable this channel.
func _init(revision: Variant, model: Variant = null, seed: Variant = 0) -> void:
	if not _id(revision) or not seed is int or seed < -2147483648 or seed > MAX_ID:
		return
	_revision = revision
	_seed = seed & 65535
	if model == null:
		model = Marshalls.base64_to_raw(Weights.DATA)
	if not model is PackedByteArray:
		return
	_decode(model)
	_x.resize(6)
	_hidden.resize(8)


func _decode(data: PackedByteArray) -> void:
	if data.size() != MODEL_BYTES or data.slice(0, 8) != PackedByteArray([71, 67, 71, 49, 6, 8, 5, 64]):
		return
	var digest := HashingContext.new()
	if digest.start(HashingContext.HASH_SHA256) != OK or digest.update(data.slice(0, -32)) != OK or \
			digest.finish() != data.slice(-32):
		return
	var table := PackedInt32Array()
	for i in 101:
		var value := data.decode_s8(8 + i)
		if value == -128:
			return
		table.append(value)
	_weights = table


func is_ready() -> bool:
	return not _weights.is_empty()


func is_active() -> bool:
	return _active


static func _id(value: Variant) -> bool:
	return value is int and value >= 0 and value <= MAX_ID


static func _unit(value: Variant) -> bool:
	return (value is float or value is int) and value >= 0 and value <= 1


func _encode(value: float) -> int:
	_single[0] = value
	return 2 * int(_single[0] * 255.0 + 0.5) - 255


func _readout(row: int, low: int, width: int) -> int:
	var offset := 56 + row * 9
	var total := _weights[offset + 8] * HIDDEN_SCALE
	for k in 8:
		total += _hidden[k] * _weights[offset + k]
	total = clampi(total, 0, OUTPUT_SCALE)
	return low + int((total * width + OUTPUT_SCALE * 0.5) / float(OUTPUT_SCALE))


## Inference runs once per pulse. Its accent is independent of the frame rate.
func _predict() -> void:
	var phase := (32768 + _seed * 27719 + (_sequence - 1) * 40503 + _pulse * 16001) & 65535
	_x[5] = 2 * int((phase * 255 + 32767) / 65535.0) - 255
	for j in 8:
		var offset := j * 7
		var total := _weights[offset + 6] * 255
		for k in 6:
			total += _x[k] * _weights[offset + k]
		_hidden[j] = maxi(0, total)
	_peak = _readout(0, 50, 950) / 1000.0
	_attack = _readout(1, 40, 320)
	_hold = _readout(2, 0, 480)
	_fall = _readout(3, 60, 500)
	_bend = _readout(4, 0, 1000) * 0.0016 - 0.8


## Host-approved start. A newer sequence blends from the current pose.
func try_start(revision: Variant, sequence: Variant, now_ms: Variant, emphasis: Variant,
		pace: Variant, fatigue: Variant, familiarity: Variant, energy: Variant,
		repeats: Variant = 1) -> bool:
	if not is_ready() or not is_same(revision, _revision) or not _id(sequence) or \
			sequence <= _sequence or not now_ms is int or now_ms < _now or \
			not repeats is int or repeats < 1 or repeats > 3 or not _unit(emphasis) or \
			not _unit(pace) or not _unit(fatigue) or not _unit(familiarity) or not _unit(energy):
		return false
	_from = _value_at(now_ms)
	_now = now_ms
	_start = now_ms
	_sequence = sequence
	_pulse = 0
	_count = repeats
	_x[0] = _encode(emphasis)
	_x[1] = _encode(pace)
	_x[2] = _encode(fatigue)
	_x[3] = _encode(familiarity)
	_x[4] = _encode(energy)
	_predict()
	_releasing = false
	_active = true
	return true


func _ease(t: float) -> float:
	var u := t + _bend * t * (1.0 - t)
	return u * u * (3.0 - 2.0 * u)


func _value_at(now_ms: int) -> float:
	while _active:
		var age := now_ms - _start
		if _releasing:
			if age < _fall:
				return _from * _ease((_fall - age) / float(_fall))
			stop()
			break
		if age < _attack:
			return _from + (_peak - _from) * _ease(age / float(_attack))
		if age < _attack + _hold:
			return _peak
		var length := _attack + _hold + _fall
		if age < length:
			return _peak * _ease((length - age) / float(_fall))
		_pulse += 1
		if _pulse >= _count:
			stop()
			break
		_start += length
		_from = 0.0
		_predict()
	return 0.0


## Replace the channel's previous weight every frame, including zero.
func sample(revision: Variant, now_ms: Variant) -> float:
	if not is_same(revision, _revision):
		stop()
		return 0.0
	if not now_ms is int or now_ms < _now:
		return 0.0
	_now = now_ms
	_single[0] = _value_at(now_ms)
	return _single[0]


## Drop any queued pulses. Calling release during a fade never extends the deadline.
func release(revision: Variant, now_ms: Variant, duration_ms: Variant = 90) -> bool:
	if not _active or not is_same(revision, _revision) or not now_ms is int or now_ms < _now or \
			not duration_ms is int or duration_ms < 1 or duration_ms > 560:
		return false
	_now = now_ms
	var value := _value_at(now_ms)
	if not _active:
		return false
	if _releasing:
		return true
	if value == 0.0:
		stop()
		return true
	_from = value
	_start = now_ms
	_fall = duration_ms
	_bend = 0.0
	_releasing = true
	return true


## Cancel immediately. Retain the clock and replay guard.
func stop() -> void:
	_active = false
	_releasing = false


## Invalidate outstanding work and keep using the same monotonic clock.
func reset(new_revision: Variant) -> bool:
	if not is_ready() or not _id(new_revision) or new_revision <= _revision:
		return false
	stop()
	_revision = new_revision
	_sequence = 0
	return true
