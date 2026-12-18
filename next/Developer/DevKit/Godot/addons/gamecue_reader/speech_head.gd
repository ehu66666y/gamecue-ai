extends RefCounted
## Share a loaded head across actors. The digest checks integrity, not publisher identity.
const HEADER := 16
const WIDTH := 14
const CHECKSUM := 32
const MASK := 0x7fffffff
const VERB := 0xe000
const NOUN := 0xe001
const Signals := preload("speech_signals.gd")

var _bytes := PackedByteArray()
var _offsets := {}
var _packed := PackedInt64Array()
var _tests := {}
var _segments := preload("segment_head.gd").new()
var _stance := preload("stance_model.gd").new()
var _edit := preload("edit_model.gd").new()
var _roles := preload("role_model.gd").new()
var _plain: int
var _contrast: int


func ready() -> bool:
	return not _offsets.is_empty()


func load_bytes(source: PackedByteArray) -> bool:
	if ready() or source.size() < HEADER + WIDTH + CHECKSUM or source.size() > HEADER + WIDTH*65536 + CHECKSUM:
		return false
	var count := source.decode_s32(12)
	var plain := source.decode_s32(4)
	var contrast := source.decode_s32(8)
	if source.decode_s32(0) != 0x39304347 or plain <= 0 or contrast <= 0 or count < 1 or count > 65536 or \
			source.size() != HEADER + count*WIDTH + CHECKSUM:
		return false
	var digest := HashingContext.new()
	if digest.start(HashingContext.HASH_SHA256) != OK or digest.update(source.slice(0, -CHECKSUM)) != OK or \
			digest.finish() != source.slice(-CHECKSUM):
		return false
	var table := {}
	var packed := PackedInt64Array()
	var previous := -2147483648
	for i in count:
		var pos := HEADER + WIDTH*i
		var key := source.decode_s32(pos)
		if key <= previous:
			return false
		table[key] = packed.size()
		packed.append((source.decode_s8(pos+4) << 0) + (source.decode_s8(pos+5) << 20) + (source.decode_s8(pos+6) << 40))
		packed.append((source.decode_s8(pos+7) << 0) + (source.decode_s8(pos+8) << 20) + (source.decode_s8(pos+9) << 40))
		packed.append((source.decode_s8(pos+10) << 0) + (source.decode_s8(pos+11) << 20) + (source.decode_s8(pos+12) << 40))
		packed.append((source.decode_s8(pos+13) << 0))
		previous = key
	for name: String in Signals.PATTERNS:
		var test := RegEx.new()
		if test.compile(Signals.PATTERNS[name]) != OK:
			return false
		_tests[name] = test
	if not _roles.load_table() or not _edit.load_table() or not _stance.load_table():
		return false
	_plain = plain
	_contrast = contrast
	_bytes = source.duplicate()
	_offsets = table
	_packed = packed
	return true


func has(name: String, text: String) -> bool:
	var expression: RegEx = _tests[name]
	return expression.search(text) != null


# Compute features once. The ten signed weights for a feature share one lookup.
func scores(line: String, offered: bool, roles := false, edits := false, stance := false) -> PackedFloat64Array:
	if not ready() or line.length() > 256:
		return PackedFloat64Array()
	return _score_turn(line,offered,roles,edits,stance,{})


func _terms(line: String, offered: bool) -> Dictionary:
	var tokens: Array[int] = [0x10001]
	var word := 0
	var first := 0
	var last := 0
	var nouns := 0
	var verbs := 0
	for i in line.length() + 1:
		var n := 32 if i == line.length() else line.unicode_at(i)
		if (n >= 97 and n <= 122) or (n >= 48 and n <= 57) or n == 95 or n == 39:
			word = (word * 131 + n) & MASK
			continue
		if word != 0:
			tokens.append(200000 + word)
			word = 0
		if n <= 32:
			continue
		if n == VERB or n == NOUN:
			verbs += int(n == VERB)
			nouns += int(n == NOUN)
			last = n - VERB + 1
			if first == 0:
				first = last
		tokens.append(n)
	tokens.append(0x10002)
	var features := {}
	var length := tokens.size()
	for i in length:
		# Preserve overwrite order in the event of a token hash collision.
		var v := (1777*65537 + tokens[i]) & MASK
		features[v] = 2
		if i+1 < length:
			v = (v*65537 + tokens[i+1]) & MASK
			features[v] = 1
			if i+2 < length:
				features[(v*65537 + tokens[i+2]) & MASK] = 1
	var count := mini(2, nouns) + 3*mini(2, verbs)
	var key := int(offered)
	var q := int("?" in line)
	var size := 0 if tokens.size() < 6 else (1 if tokens.size() < 10 else (2 if tokens.size() < 17 else 3))
	features[-1] = 2
	features[-3-key] = 3
	features[-10-count] = 3
	features[-30-10*key-count] = 4
	features[-50-count-10*key-20*q] = 2
	features[-100-10*size-count] = 2
	features[-150-q] = 2
	features[-160-size] = 2
	if first:
		features[-200-first] = 2
		features[-210-last] = 2
	return features


func _score_turn(line: String, offered: bool, roles: bool, edits: bool,
		stance: bool, scratch: Dictionary) -> PackedFloat64Array:
	if not ready() or line.length() > 256:
		return PackedFloat64Array()
	var same: bool = scratch.has("_terms") and scratch._line == line and scratch._offer == offered
	var features: Dictionary
	if same:
		features = scratch._terms
	else:
		features = _terms(line,offered)
		if not stance:
			scratch._terms = features
			scratch._line = line
			scratch._offer = offered
			scratch.erase("_base")
	var output := PackedFloat64Array()
	output.resize(15 if roles else 10)
	if stance:
		_stance._reader_sum(features, output)
		return output
	if same and scratch.has("_base") and scratch._base.size() == output.size():
		output = scratch._base.duplicate()
	else:
		# Up to 784 features, abs(weight) <= 128, activation <= 4.
		# Each signed 20-bit digit stays within [-401408,401408].
		var lane_0 := 0
		var lane_3 := 0
		var lane_6 := 0
		var lane_9 := 0
		for feature: int in features:
			var offset: int = _offsets.get(feature, -1)
			if offset < 0:
				continue
			var value: int = features[feature]
			lane_0 += value * _packed[offset+0]
			lane_3 += value * _packed[offset+1]
			lane_6 += value * _packed[offset+2]
			lane_9 += value * _packed[offset+3]
		var weight_0 := ((lane_0 + 524288) & 1048575) - 524288
		lane_0 = (lane_0 - weight_0) >> 20
		output[0] += weight_0
		var weight_1 := ((lane_0 + 524288) & 1048575) - 524288
		lane_0 = (lane_0 - weight_1) >> 20
		output[1] += weight_1
		output[2] += lane_0
		var weight_3 := ((lane_3 + 524288) & 1048575) - 524288
		lane_3 = (lane_3 - weight_3) >> 20
		output[3] += weight_3
		var weight_4 := ((lane_3 + 524288) & 1048575) - 524288
		lane_3 = (lane_3 - weight_4) >> 20
		output[4] += weight_4
		output[5] += lane_3
		var weight_6 := ((lane_6 + 524288) & 1048575) - 524288
		lane_6 = (lane_6 - weight_6) >> 20
		output[6] += weight_6
		var weight_7 := ((lane_6 + 524288) & 1048575) - 524288
		lane_6 = (lane_6 - weight_7) >> 20
		output[7] += weight_7
		output[8] += lane_6
		output[9] += lane_9
		for j in 10:
			output[j] = output[j]*1000.0 / (_plain if j < 5 else _contrast)
		if roles:
			scratch._base = output.duplicate()
	if edits and _edit.ENABLED:
		_edit._reader_sum(features, output)
	elif roles:
		_roles._reader_sum(features, output)
	return output


func restart(line: String) -> RegExMatch:
	var pattern: RegEx = _tests["PhraseRestart"]
	var first := pattern.search(line)
	if first == null or pattern.search(line,first.get_end()) != null:
		return null
	return first
