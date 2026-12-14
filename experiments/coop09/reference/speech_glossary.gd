extends RefCounted
## A public, localized noun list. It can only veto, never supply a candidate.
## Build once per permitted vocabulary. No entity IDs or live frames are retained.
const Language := preload("res://addons/gamecue_ai/command_language.gd")
const END := -1
var _nodes: Array[Dictionary] = []
var _count := 0


func count() -> int:
	return _count


static func _width(value: String) -> int:
	var units := value.length()
	for i in value.length():
		if value.unicode_at(i) > 65535:
			units += 1
	return units


func load_nouns(nouns: Array) -> bool:
	# A failed load leaves the object unusable. Use a new instance to change domains.
	if not _nodes.is_empty() or nouns.is_empty() or nouns.size() > 4096:
		return false
	var nodes: Array[Dictionary] = [{}]
	var total := 0
	for word in nouns:
		if not word is String or word.length() > 96 or _width(word) > 96:
			return false
		var term: String = Language._normalize(word)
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
		nodes[n][END] = term
	_nodes = nodes
	_count = total
	return true


static func _word(c: int) -> bool:
	return (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or c == 95


func missing(text: String, frame: Dictionary) -> bool:
	if _nodes.is_empty() or text.strip_edges().is_empty() or text.length() > 256 or \
			_width(text) > 256 or not frame.get("items") is Array:
		return true
	var line: String = Language._normalize(text)
	var visible := {}
	var indexed := false
	var start := 0
	while start < line.length():
		if start > 0 and _word(line.unicode_at(start-1)) and _word(line.unicode_at(start)):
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
		# Most localized manifests are already folded. Try exact membership
		# before allocating and folding a full vocabulary for this frame.
		if not indexed:
			var exact := false
			for item in frame.items:
				if not item is Dictionary or not item.get("label") is String or not item.get("names",[]) is Array:
					return true
				if item.label == best or best in item.get("names",[]):
					exact = true
			if exact:
				start += best.length()
				continue
			for item in frame.items:
				visible[Language._normalize(item.label)] = true
				for alias in item.get("names",[]):
					if not alias is String:
						return true
					visible[Language._normalize(alias)] = true
			indexed = true
		if not visible.has(best):
			return true
		start += best.length()
	return false
