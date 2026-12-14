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
var _tests := {}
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
	var previous := -2147483648
	for i in count:
		var pos := HEADER + WIDTH*i
		var key := source.decode_s32(pos)
		if key <= previous:
			return false
		table[key] = pos + 4
		previous = key
	for name: String in Signals.PATTERNS:
		var test := RegEx.new()
		if test.compile(Signals.PATTERNS[name]) != OK:
			return false
		_tests[name] = test
	_plain = plain
	_contrast = contrast
	_bytes = source.duplicate()
	_offsets = table
	return true


func has(name: String, text: String) -> bool:
	return _tests[name].search(text) != null


# Compute features once. The ten signed weights for a feature share one lookup.
func scores(line: String, offered: bool) -> PackedFloat64Array:
	if not ready() or line.length() > 256:
		return PackedFloat64Array()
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
	for i in tokens.size():
		var v := 1777
		for j in range(i, mini(i+3, tokens.size())):
			v = (v*65537 + tokens[j]) & MASK
			features[v] = 2 if j == i else 1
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
	var output := PackedFloat64Array()
	output.resize(10)
	for feature: int in features:
		var offset: int = _offsets.get(feature, -1)
		if offset < 0:
			continue
		var value: int = features[feature]
		for j in 10:
			output[j] += value * _bytes.decode_s8(offset+j)
	for j in 10:
		output[j] = output[j]*1000.0 / (_plain if j < 5 else _contrast)
	return output
