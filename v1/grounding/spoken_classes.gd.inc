const ClassRules := preload("res://addons/gamecue_ai/rules.gd")
const NO_CLASSES := {}


func _group_alias(head: String) -> bool:
	return _registered != null and _registered.has(head) and not _require_full_name.has(head)

static var _class_alias := RegEx.create_from_string(@alias@)
var _class_forms: Array = []:
	set(value):
		if _nodes.is_empty() and value.is_read_only():
			_class_forms = value
var _spoken_classes: Dictionary = NO_CLASSES:
	set(value):
		if _nodes.is_empty() and value.is_read_only():
			_spoken_classes = value


# A failed parse cannot turn a scoped request into a room-wide preview.
func _mentions_class(marked: String) -> bool:
	for term: String in _class_forms:
		var english := _word(term.unicode_at(0))
		var i := marked.find(term)
		while i >= 0:
			var end := i + term.length()
			if not english or (i == 0 or not _word(marked.unicode_at(i-1))) \
					and (end == marked.length() or not _word(marked.unicode_at(end))):
				return true
			i = marked.find(term, i+1)
	return false


static func _plural_class(term: String) -> String:
	if term.ends_with("y") and not "aeiou".contains(term[-2]):
		return term.left(-1) + "ies"
	var extra := term.ends_with("x") or term.ends_with("s") or term.ends_with("ch") or term.ends_with("sh")
	return term + ("es" if extra else "s")


# Validate against the local trie before publishing any part of this book.
static func _copy_classes(source: Dictionary, nodes: Array[Dictionary]) -> Dictionary:
	var copy := {}
	for raw in source:
		if not raw is String or raw.length() > 64 or _width(raw) > 64 or _forbidden(raw):
			return {}
		var term := _fold(raw)
		if _class_alias.search(term) == null or copy.has(term) or not ClassRules.valid_id(source[raw], 64):
			return {}
		var n := 0
		for i in term.length():
			n = nodes[n].get(term.unicode_at(i), -1)
			if n < 0:
				break
		if n >= 0 and nodes[n].has(END):
			return {}
		copy[term] = source[raw]
	return copy


## A shared nickname needs a longer public name. A spoken class can restrict a
## spatial comparison to one live tag. Neither can select an object on its own.
func load_nouns(nouns: Array, shared_nicknames: Array = [], spoken_classes: Dictionary = {}) -> bool:
	if spoken_classes.size() > 256:
		return false
