@tool
extends RefCounted
## Stateless inference. The seven roles contain no object or permission IDs.
const Data := preload("res://addons/gamecue_ai/role_data.gd")
static var _patterns := {}
static var _latin := {}
static var _non_latin := {}
static var _letter := RegEx.create_from_string("[a-z]")
var _current: Dictionary
var _phrase := ""
var _hits := {}
static var _token := RegEx.create_from_string(Data.TOKEN)


static func prepare() -> void:
	if _patterns.is_empty():
		var table := {}
		var latin := {}
		var non_latin := {}
		for key in Data.EXPRESSIONS:
			var source: String = Data.EXPRESSIONS[key]
			var split: int = Data.SPLITS[key]
			var both := RegEx.create_from_string(source)
			table[key] = both
			latin[key] = RegEx.create_from_string(source.substr(split)) if split > 0 else both
			non_latin[key] = RegEx.create_from_string(source.left(absi(split)-1)) if split else both
		_latin = latin
		_non_latin = non_latin
		_patterns = table


# A child clause cannot introduce a new script. Keep mixed input on the
# full table. The small per-turn cache is never shared across speakers.
func begin(s: String) -> void:
	_hits.clear()
	_phrase = s
	if _letter.search(s) == null:
		_current = _non_latin
	elif s.to_utf8_buffer().size() == s.length():
		_current = _latin
	else:
		_current = _patterns


func hit(signal_name: String, s: String) -> bool:
	if s != _phrase:
		return _current[signal_name].search(s) != null
	if not _hits.has(signal_name):
		_hits[signal_name] = _current[signal_name].search(s) != null
	return _hits[signal_name]


func end() -> void:
	_phrase = ""
	_hits.clear()


func last(signal_name: String, s: String) -> int:
	var start := -1
	for m in _current[signal_name].search_all(s):
		start = m.get_start()
	return start


static func predict(s: String) -> Dictionary:
	if s.length() > 256:
		return {}
	var keys := {}
	var previous := "^"
	for token in _token.search_all(s):
		var word := token.get_string()
		keys[word] = true
		keys[previous + " " + word] = true
		previous = word
	keys[previous + " $"] = true
	var dots := [0, 0, 0, 0, 0, 0, 0]
	var n := 0
	for key in keys:
		if not Data.COEFFICIENTS.has(key):
			continue
		n += 1
		var row: Array = Data.COEFFICIENTS[key]
		for i in dots.size():
			dots[i] += row[i]
	if n < 2:
		return {}
	var norm := Data.SCALE * sqrt(float(n))
	var total := 0.0
	var best := 0
	var second := 0.0
	for i in dots.size():
		dots[i] = exp(dots[i]/norm)
		total += dots[i]
		if i == 0:
			continue
		if dots[i] > dots[best]:
			second = dots[best]
			best = i
		else:
			second = maxf(second, dots[i])
	return {"label": Data.CLASSES[best], "score": dots[best]/total,
		"margin": floorf(1000.0*(dots[best]-second)/total)/1000.0}
