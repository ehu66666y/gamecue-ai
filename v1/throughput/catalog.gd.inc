# Keep at most one actor's display spellings and positions. Never cache
# object IDs, permissions, geometry or decisions. Accept data only from the
# immutable copy validated in the setter below. Every subsequent use
# compares all labels and aliases in order before looking up any position.
var _spellings: Dictionary = EMPTY:
	set(source):
		_spellings = EMPTY
		if source.is_empty() or _dialogue_read.is_empty() or _ledger == null or not is_same(source,_dialogue_read.frame):
			return
		var rows: Array = source.items
		var labels := []
		var aliases := []
		var terms := {}
		for i in rows.size():
			var item: Dictionary = rows[i]
			labels.append(item.label)
			aliases.append(item.names)
			_add_spelling(terms, item.label, i)
			for name: String in item.names:
				_add_spelling(terms, name, i)
		if terms.has(""):
			return
		var starts := {}
		for term: String in terms:
			var key := term.unicode_at(0)
			if term.length() > 1:
				key = ((key+1)<<21) | term.unicode_at(1)
			if not starts.has(key):
				starts[key] = []
			var entries: Array = terms[term]
			entries.make_read_only()
			starts[key].append(entries)
		for group: Array in starts.values():
			group.make_read_only()
		starts.make_read_only()
		terms.make_read_only()
		aliases.make_read_only()
		labels.make_read_only()
		_spellings = {"actor":source.actor, "epoch":_ledger._epoch,
				"labels":labels, "aliases":aliases, "terms":terms, "starts":starts}
		_spellings.make_read_only()


func _add_spelling(terms: Dictionary, raw: String, position: int) -> void:
	var term: String = _known_words[raw] if _known_words.has(raw) else Language._normalize(raw)
	if not terms.has(term):
		terms[term] = [term, raw, position]
	else:
		var entries: Array = terms[term]
		entries.append(raw)
		entries.append(position)
