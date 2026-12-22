extends RefCounted
## A public, localized noun list. It can only veto, never supply a candidate.
## Build once per permitted vocabulary. No entity IDs or live frames are retained.
const Language := preload("res://addons/gamecue_ai/command_language.gd")
const END := -1
var _nodes: Array[Dictionary] = []
var _count := 0
var _source_words := {}
const INDEX_LIMIT := 256
var _registered: Variant:
	set(value):
		if _registered == null and not _nodes.is_empty() and _count <= INDEX_LIMIT and \
				value is Array and value.is_read_only() and value.size() == _count:
			_registered = value


func count() -> int:
	return _count


static func _width(value: String) -> int:
	return value.to_utf16_buffer().size() >> 1


static var _excluded := RegEx.create_from_string("[\\x{0}-\\x{1f}\\x{7f}-\\x{9f}\\x{2028}\\x{2029}\\x{e000}-\\x{e002}]")


static func _forbidden(value: String) -> bool:
	return _excluded.search(value) != null


# U+00A0, U+1680, U+2000..U+200A, U+202F, U+205F, U+3000.
static func _fold(value: String) -> String:
	return Language._normalize(value)


var _require_full_name := {}


## Optional public names that cannot identify a target without a longer term.
func load_nouns(nouns: Array, shared_nicknames: Array = []) -> bool:
	# Retry is allowed until a complete valid vocabulary has been loaded.
	if not _nodes.is_empty() or nouns.is_empty() or nouns.size() > 4096:
		return false
	var nodes: Array[Dictionary] = [{}]
	var total := 0
	var terms: Array[String] = []
	for word in nouns:
		if not word is String or word.length() > 96 or _width(word) > 96 or _forbidden(word):
			return false
		var term: String = _fold(word)
		if term.is_empty():
			return false
		var n := 0
		for i in term.length():
			var c := term.unicode_at(i)
			if c < 32 or (c >= 127 and c < 160) or (c >= 0xe000 and c <= 0xe002):
				return false
			if not nodes[n].has(c):
				nodes[n][c] = nodes.size()
				nodes.append({})
			n = nodes[n][c]
		if not nodes[n].has(END):
			total += 1
			if total <= INDEX_LIMIT:
				terms.append(term)
		nodes[n][END] = term
	if shared_nicknames.size() > 4096:
		return false
	var blocked := {}
	for word in shared_nicknames:
		if not word is String or word.length() > 96 or _width(word) > 96 or _forbidden(word):
			return false
		var term := _fold(word)
		var n := 0
		for i in term.length():
			n = nodes[n].get(term.unicode_at(i), -1)
			if n < 0:
				return false
		if not nodes[n].has(END):
			return false
		blocked[term] = true
	_require_full_name = blocked
	_nodes = nodes
	_count = total
	# Preserve the original spelling of every approved public term. A
	# folded label is insufficient to prove eligibility of the source.
	var spellings := {}
	for raw in nouns:
		spellings[raw] = true
	spellings.make_read_only()
	_source_words = spellings
	if total <= INDEX_LIMIT:
		terms.make_read_only()
		_registered = terms
	return true


static func _word(c: int) -> bool:
	return (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or c == 95


# A differently capitalized public noun often appears verbatim in the
# scene. Confirm the complete fold and preserve the fallback's type checks.
static func _case_hit(best: String, items: Array) -> bool:
	var known := false
	for item in items:
		if not known and item.label.to_lower() == best and _fold(item.label) == best:
			known = true
		for alias in item.get("names", []):
			if not alias is String:
				return false
			if not known and alias.to_lower() == best and _fold(alias) == best:
				known = true
	return known


func missing(text: String, frame: Dictionary) -> bool:
	return _missing(text, frame, null)


func _missing(text: String, frame: Dictionary, confirmed: Variant, words: Dictionary = {}, forms: Dictionary = {}) -> bool:
	if _nodes.is_empty() or text.strip_edges().is_empty() or text.length() > 256 or \
			(text.length() > 128 and _width(text) > 256) or _forbidden(text) or not frame.get("items") is Array:
		return true
	var line: String = _fold(text)
	if line.is_empty():
		return true
	var visible: Dictionary = {} if confirmed == null else confirmed
	var indexed := confirmed != null
	# Only a complete current frame can account for every possible match.
	# Shared nicknames and incomplete frames still need the longest trie hit.
	if indexed and _registered != null and _require_full_name.is_empty() and \
			_count <= line.length()*8 and visible.size() >= _count and visible.has_all(_registered):
		return false
	var start := 0
	var root: Dictionary = _nodes[0]
	while start < line.length():
		var unit := line.unicode_at(start)
		if not root.has(unit) or start > 0 and _word(unit) and _word(line.unicode_at(start-1)):
			start += 1
			continue
		var n := 0
		var best := ""
		for i in range(start,line.length()):
			n = _nodes[n].get(line.unicode_at(i),-1)
			if n < 0:
				break
			if _nodes[n].has(END) and (i+1 == line.length() or not _word(line.unicode_at(i)) or not _word(line.unicode_at(i+1))):
				best = _nodes[n][END]
		if best.is_empty():
			start += 1
			continue
		if _require_full_name.has(best):
			return true
		# Most localized manifests are already folded. Try exact membership
		# before allocating and folding a full vocabulary for this frame.
		# A reverse bucket covers all folds only for the immutable observation
		# whose labels and aliases passed complete membership checks.
		if not forms.is_empty() and not visible.has(best):
			if not forms.has(best.length()) or not forms[best.length()].has(best):
				return true
			var spellings: Array = forms[best.length()][best]
			if spellings.size() <= 4:
				for item: Dictionary in frame.items:
					for raw: String in spellings:
						if item.label == raw or item.names.has(raw):
							visible[best] = true
							break
					if visible.has(best):
						break
				if not visible.has(best):
					return true
		if not indexed and not visible.has(best):
			var exact := false
			for item in frame.items:
				if not item is Dictionary or not item.get("label") is String or not item.get("names",[]) is Array:
					return true
				if item.label == best or best in item.get("names",[]):
					exact = true
			if exact:
				start += best.length()
				continue
			# At most one case-only scan. Index on a second distinct miss.
			if words.is_empty() and visible.is_empty() and _case_hit(best, frame.items):
				visible[best] = true
				start += best.length()
				continue
			for item in frame.items:
				visible[words[item.label] if words.has(item.label) else _fold(item.label)] = true
				for alias in item.get("names",[]):
					if not alias is String:
						return true
					visible[words[alias] if words.has(alias) else _fold(alias)] = true
			indexed = true
		if not visible.has(best):
			return true
		start += best.length()
	return false

# Complete a redacted parse. Missing terms have no ID and cannot be selected.
func mark_absent(text: String, hits: Dictionary) -> void:
	if _nodes.is_empty():
		return
	for start in text.length():
		if start > 0 and _word(text.unicode_at(start-1)) and _word(text.unicode_at(start)):
			continue
		var node := 0
		var best := ""
		for pos in range(start,text.length()):
			node = _nodes[node].get(text.unicode_at(pos),-1)
			if node < 0:
				break
			if _nodes[node].has(END) and (pos+1 == text.length() or not _word(text.unicode_at(pos)) or not _word(text.unicode_at(pos+1))):
				best = _nodes[node][END]
		if not best.is_empty() and (not hits.has(start) or hits[start].width < best.length()):
			hits[start] = {"kind": Language.NOUN, "width": best.length(), "term": best, "ids": {}}


# Only a veto. Check that a hidden different public spelling cannot
# silently break a tie. At most 256 nodes are visited per candidate.
func _directed_head(head: String, names: Dictionary) -> bool:
	if _registered == null or head == "" or _require_full_name.has(head):
		return false
	var suffix := " "+head if _word(head.unicode_at(0)) else head
	for term: String in _registered:
		if term != head and term.ends_with(suffix) and not names.has(term):
			return false
	return true


func confirms_prefix(prefix: String, names: Dictionary) -> bool:
	if _nodes.is_empty():
		return false
	var node := 0
	for i in prefix.length():
		node = _nodes[node].get(prefix.unicode_at(i),-1)
		if node < 0:
			return false
	var pending: Array[int] = [node]
	var seen := 0
	var complete := 0
	while not pending.is_empty():
		var current: Dictionary = _nodes[pending.pop_back()]
		seen += 1
		if seen>256:
			return false
		if current.has(END):
			if not names.has(current[END]) or _require_full_name.has(current[END]):
				return false
			complete += 1
		if current.size()-int(current.has(END))+pending.size()+seen>256:
			return false
		for code: int in current:
			if code!=END:
				pending.append(current[code])
	return complete>0


func _class_prefix(noun: String) -> bool:
	if _nodes.is_empty() or noun.length() < 2:
		return false
	var n := 0
	for i in noun.length():
		n = _nodes[n].get(noun.unicode_at(i),-1)
		if n < 0:
			return false
	if _word(noun.unicode_at(noun.length()-1)):
		return _nodes[n].has(32)
	return _nodes[n].size() > int(_nodes[n].has(END))
