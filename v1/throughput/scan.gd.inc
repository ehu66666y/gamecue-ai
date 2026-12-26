# The first one or two codepoints are necessary for an exact match.
# Expand each matching folded spelling in frame order, including all ties.
static func _scan_spellings(text: String, items: Array, hits: Dictionary, forms: Dictionary) -> void:
	var tested := {}
	var starts: Dictionary = forms.starts
	var previous := -1
	for i in text.length():
		var unit := text.unicode_at(i)
		if starts.has(unit) and not tested.has(unit):
			tested[unit] = true
			_read_group(text, items, hits, starts[unit])
		var pair := ((previous+1)<<21) | unit
		if previous >= 0 and starts.has(pair) and not tested.has(pair):
			tested[pair] = true
			_read_group(text, items, hits, starts[pair])
		previous = unit


static func _read_group(text: String, items: Array, hits: Dictionary, group: Array) -> void:
	for entries: Array in group:
		var folded: String = entries[0]
		if not text.contains(folded):
			continue
		for i in range(1, entries.size(), 2):
			var id: String = items[entries[i+1]].id
			if entries[i] == folded:
				_match_alias(text, hits, folded, NOUN, id)
			else:
				_noun(text, hits, entries[i], id)
