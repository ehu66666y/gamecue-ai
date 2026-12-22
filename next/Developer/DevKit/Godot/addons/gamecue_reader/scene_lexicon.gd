extends RefCounted
## An actor-local vocabulary, built only after Live._view has accepted every row.
## Never retain permissions, transforms, a mutable row, or a previous decision.
const Glossary := preload("speech_glossary.gd")
const Language := preload("res://addons/gamecue_ai/command_language.gd")


static func _add(terms: Dictionary, visible: Dictionary, raw: String, key: String, words: Dictionary = {}) -> void:
	var folded: String = words[raw] if words.has(raw) else Language._normalize(raw)
	var width := folded.length()
	if not terms.has(width):
		terms[width] = {}
	var bucket: Dictionary = terms[width]
	if not bucket.has(folded):
		bucket[folded] = []
	# Keep every spelling in frame order. Different raw words can share a fold.
	var entry := [raw, key]
	entry.make_read_only()
	bucket[folded].append(entry)
	visible[folded] = true


static func compile_frame(source: Dictionary, epoch: int, words: Dictionary = {}, prefixes: bool = false) -> Dictionary:
	var rows := []
	var terms := {}
	var visible := {}
	var count := 0
	for item: Dictionary in source.items:
		var names: Array = item.names
		if not names.is_read_only():
			names = names.duplicate()
			names.make_read_only()
		var row := {"id": item.id, "generation": item.generation, "label": item.label,
			"search": item.get("search", item.label), "names": names}
		row.make_read_only()
		rows.append(row)
		_add(terms, visible, row.label, row.id, words)
		for word: String in names:
			_add(terms, visible, word, row.id, words)
		count += names.size() + 1
	for bucket: Dictionary in terms.values():
		for entries: Array in bucket.values():
			entries.make_read_only()
		bucket.make_read_only()
	terms.make_read_only()
	visible.make_read_only()
	# The pre-existing small automatic registration keeps its original
	# representation. Only prepare_scene requests the extra prefix map.
	if not prefixes:
		rows.make_read_only()
		var plain := {"actor": source.actor, "epoch": epoch, "rows": rows, "terms": terms,
			"visible": visible, "count": count}
		plain.make_read_only()
		return plain
	# Index by a necessary leading pair, preserving same-spelling order.
	var starts := {}
	for term: String in visible:
		if term.is_empty():
			starts.clear()
			break
		var key := term.unicode_at(0)
		if term.length() > 1:
			key = ((key+1)<<21) | term.unicode_at(1)
		if not starts.has(key):
			starts[key] = []
		starts[key].append(term)
	for words_in_group: Array in starts.values():
		words_in_group.make_read_only()
	starts.make_read_only()
	rows.make_read_only()
	var result := {"actor": source.actor, "epoch": epoch, "rows": rows, "terms": terms,
		"visible": visible, "count": count, "starts":starts}
	result.make_read_only()
	return result


static func agrees(item: Dictionary, old: Dictionary) -> bool:
	if not is_same(old.id, item.id) or not is_same(old.generation, item.get("generation")) or \
			not is_same(old.label, item.get("label")) or not is_same(old.search, item.get("search", old.label)):
		return false
	var current: Variant = item.get("names")
	var original: Array = old.names
	if is_same(original, current):
		return true
	if not current is Array:
		return false
	var names: Array = current
	if names.size() != original.size():
		return false
	# Native Array equality can conflate a StringName and a String. Keep the
	# same type check as the live validator even on an otherwise identical row.
	for i in original.size():
		if not is_same(original[i], names[i]):
			return false
	return true
