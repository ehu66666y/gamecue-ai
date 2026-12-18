extends RefCounted
## Optional proposal scores for GestureDirection. All receipts belong to the host.

var _ready := false
var _catalog: Array = []
var _table: Dictionary = {}
var _repeat := 0
var _margin := 0


func _init(profile: Variant, choices: Variant) -> void:
	if not _valid_list(choices, true):
		return
	_catalog = choices.duplicate()
	_catalog.sort()
	_ready = _read(profile)


func is_ready() -> bool:
	return _ready


static func _marker(text: Variant, word := false) -> bool:
	if not text is String or text.is_empty() or text.length() > 32:
		return false
	for i in text.length():
		var c: int = text.unicode_at(i)
		if not (c >= 97 and c <= 122 or c >= 48 and c <= 57 or
				not word and (c >= 65 and c <= 90 or c == 95 or c == 45 or c == 46)):
			return false
	return true


static func _valid_list(ids: Variant, choices := false) -> bool:
	if not ids is Array or ids.size() > 8 or choices and ids.is_empty():
		return false
	for i in ids.size():
		if not _marker(ids[i]) or ids.find(ids[i]) != i or choices and ids[i] in ["none", "still"]:
			return false
	return true


func _known(id: Variant) -> bool:
	return id is String and (id == "none" or id in _catalog)


func _feature(key: String) -> bool:
	if key.length() < 3 or key[1] != ":":
		return false
	var suffix := key.substr(2)
	match key[0]:
		"w": return _marker(suffix, true)
		"p": return suffix.length() == 4 and _marker(suffix, true)
		"l": return _known(suffix)
		"r": return suffix in ["1", "2", "3", "4"]
	return false


static func _number(text: String, low: int, high: int) -> bool:
	if text.length() > 5 or not text.is_valid_int():
		return false
	var value := int(text)
	return value >= low and value <= high and str(value) == text


func _read(raw: Variant) -> bool:
	if not raw is String or raw.length() > 131072:
		return false
	for i in raw.length():
		if raw.unicode_at(i) > 127:
			return false
	var text: String = raw.replace("\r\n", "\n")
	var lines := text.split("\n")
	var last := lines.size() - 2
	if last < 2 or last > 2049 or lines[last + 1] != "" or lines[last].length() != 64:
		return false
	var header := lines[0].split("|")
	if (header.size() != 4 or header[0] != "GCH1" or header[3] != ",".join(_catalog)
			or not _number(header[1], 0, 4) or not _number(header[2], 1, 1000)):
		return false
	if text.left(text.length() - 65).sha256_text() != lines[last]:
		return false
	_repeat = int(header[1])
	_margin = int(header[2])
	var previous := ""
	for i in range(1, last):
		var row := lines[i].split("|")
		if row.size() != _catalog.size() + 2 or not _feature(row[0]) or row[0] <= previous:
			return false
		var values := PackedInt32Array()
		for j in range(1, row.size()):
			if not _number(row[j], -1000, 1000):
				return false
			values.append(int(row[j]))
		previous = row[0]
		_table[previous] = values
	return true


static func _words(terms: Dictionary, text: String, strength: int) -> void:
	for word in text.to_lower().replace(".", "_").replace("-", "_").split("_", false):
		var key := "w:" + word
		terms[key] = maxi(terms.get(key, 0), 2 * strength)
		if word.length() >= 5:
			key = "p:" + word.left(4)
			terms[key] = maxi(terms.get(key, 0), strength)


## Return at most one proposal. An empty dictionary suppresses this line.
func scores(plot: Variant, beat: Variant, tone: Variant, traits: Variant,
		played: Variant, role: Variant = "", words: Variant = []) -> Dictionary:
	if (not _ready or not _marker(plot) or not _marker(beat) or not _marker(tone)
			or not role is String or role != "" and not _marker(role)
			or not _valid_list(traits) or not _valid_list(words)
			or not played is Array or played.size() > 64):
		return {}
	for id in played:
		if not _known(id):
			return {}
	var terms := {}
	_words(terms, beat, 2)
	_words(terms, tone, 2)
	for word in words:
		_words(terms, word, 2)
	var known := false
	for key in terms:
		if _table.has(key):
			known = true
			break
	if not known:
		return {}
	_words(terms, plot, 1)
	_words(terms, role, 1)
	for tag in traits:
		_words(terms, tag, 1)

	var last: int = played.size() - 1
	var run := 0
	if last >= 0:
		while run < 4 and last >= run and played[last - run] == played[last]:
			run += 1
		terms["l:" + played[last]] = 2
		terms["r:" + str(run)] = 2
	var totals := PackedInt32Array()
	totals.resize(_catalog.size() + 1)
	var weight := 0
	for key in terms:
		if _table.has(key):
			weight += terms[key]
			for i in totals.size():
				totals[i] += terms[key] * _table[key][i]
	var winner := 0
	var best := 0
	var second := 0
	for i in totals.size():
		@warning_ignore("integer_division")
		var value := maxi(0, totals[i]) / weight
		if i > 0 and _repeat > 0:
			var id: String = _catalog[i - 1]
			for age in mini(4, last + 1):
				if played[last - age] == id:
					value = maxi(0, value - (100 >> age))
			if run >= _repeat and id == played[last]:
				value = 0
		if value > best:
			second = best
			best = value
			winner = i
		else:
			second = maxi(second, value)
	var result := {}
	if winner > 0 and best - second >= _margin:
		result[_catalog[winner - 1]] = best
	return result
