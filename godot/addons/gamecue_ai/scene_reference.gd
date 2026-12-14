extends RefCounted
## Optional local evidence for a host-gated turn. No action inference, history or I/O.
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Wire := preload("res://addons/gamecue_ai/review_wire.gd")

static var _syntax: Dictionary = _grammar()


## Use the immutable request and choice from the coordinator. Republish every turn.
static func publish(current: Dictionary, choice: Dictionary, features: Array,
		x: Variant = null, y: Variant = null) -> Dictionary:
	if not _coordinates(x, y) or not _frozen(current) or not choice.get("rank") is int or features.size() > 8 or \
			not current.choices.any(func(c): return is_same(c, choice)):
		return {}
	var copy := []
	for group in features:
		if not group is Array or group.is_empty() or group.size() > 8 or not group.all(func(s): return s is String):
			return {}
		var aliases: Array = group.duplicate()
		aliases.make_read_only()
		copy.append(aliases)
	copy.make_read_only()
	var row := {"rank": choice.rank, "features": copy, "x": x, "y": y, "request": current, "choice": choice}
	row.make_read_only()
	return row


static func _frozen(current: Dictionary) -> bool:
	var offers: Variant = current.get("choices")
	return current.is_read_only() and offers is Array and offers.is_read_only() and offers.size() <= 8 and \
			offers.all(func(c): return c is Dictionary and c.is_read_only())


## Recompute on the whole public text. An empty dictionary means ask or abstain.
static func vote(current: Dictionary, ranked: Array, nouns: Array, action_prefixes: Array = []) -> Dictionary:
	# Check the complete wire shape once per ballot, after all rows have been published.
	if not _frozen(current) or not Wire.valid_request(current) or current.choices.size() != ranked.size():
		return {}
	for choice in current.choices:
		var row: Variant = ranked[choice.rank - 1]
		if not row is Dictionary or not row.is_read_only() or not is_same(row.get("request"), current) or \
				not is_same(row.get("choice"), choice) or not row.get("features") is Array or \
				not row.features.is_read_only() or row.features.size() > 8 or \
				not row.features.all(func(group): return group is Array and group.is_read_only()):
			return {}
	var result := resolve(current.text, ranked, nouns, action_prefixes)
	if result.index < 0:
		return {}
	var scores := []
	for choice in current.choices:
		scores.append(10000 if choice.rank == result.index + 1 else 0)
	return Plan.vote(current, "scene_reference", scores, 10000, 10000)


# E precedes an anchor, Z follows it, M compares the filtered target set.
static func _grammar() -> Dictionary:
	var table := {}
	var rules := [
		"PAD|the|this|that|a|an|one|的|那|这|个|一|枚|件|只|颗",
		"AND|and|且|并且|又", "WITH|和|与|跟", "AT|在|位于|夹在",
		"PROPERTY|with|带有|带|有",
		"STEP|immediately|directly|just|one cell|one step|正|一格",
		"NO|no", "CHANGE|actually|i mean|scratch that|不对|我是说|改成|改为|换成",
		"NOT|not|不是|不要|别选", "BUT|but|而是|是|要", "EXCEPT|instead of",
		"E_left|left of|to the left of|on the left of",
		"E_right|right of|to the right of|on the right of",
		"E_above|above|over", "E_below|below|under|beneath",
		"E_diagonal|diagonal to|diagonal from|diagonally opposite|diagonally across from|diagonally from",
		"E_adjacent|next to|adjacent to|beside", "E_between|between",
		"Z_left|左|左边|左侧|左面|左方", "Z_right|右|右边|右侧|右面|右方",
		"Z_above|上|上方|上面|上边", "Z_below|下|下方|下面|下边",
		"Z_diagonal|对角|斜对角|对角线|呈对角", "Z_adjacent|旁边|相邻|紧邻", "Z_between|之间|中间",
		"M_leftmost|leftmost|left-most|far left|on the far left|最左边|最左侧|最左|最靠左",
		"M_rightmost|rightmost|right-most|far right|on the far right|最右边|最右侧|最右|最靠右",
		"M_topmost|topmost|top-most|uppermost|最上面|最上方|最上边|最上",
		"M_bottommost|bottommost|bottom-most|lowermost|最下面|最下方|最下边|最下"
	]
	for rule in rules:
		var terms: PackedStringArray = rule.split("|")
		for i in range(1, terms.size()):
			table[_key(terms[i])] = terms[0]
	table.make_read_only()
	return table


# Keep ASCII words whole. Han characters allow longest matching without spaces.
static func _words(text: String, limit: int) -> Array:
	if text.is_empty() or text.length() > limit:
		return []
	var words := []
	var start := -1
	for i in text.length() + 1:
		var c := text.unicode_at(i) if i < text.length() else 32
		if c >= 65 and c <= 90 or c >= 97 and c <= 122 or c >= 48 and c <= 57 or c == 45:
			if start < 0:
				start = i
			continue
		if start >= 0:
			var word := text.substr(start, i - start)
			words.append(word if word == "A" else word.to_lower())
			start = -1
		if c == 32 or c == 0x3000:
			continue
		if c >= 0x3400 and c <= 0x4dbf or c >= 0x4e00 and c <= 0x9fff:
			words.append(text[i])
		elif text[i] in ",，—、":
			words.append(",")
		elif text[i] in ".。!！":
			words.append(".")
		else:
			return []
	return words


static func _key(term: String) -> String:
	var words := _words(term, 48)
	if words.is_empty() or words.size() > 16 or "," in words or "." in words:
		return ""
	return " ".join(words)


static func _register(tokens: Dictionary, masks: Dictionary, names: Array, role: String, bit := 0) -> bool:
	if names.size() > 16:
		return false
	for name in names:
		if not name is String:
			return false
		var key := _key(name)
		var value := role if bit == 0 else key
		if key.is_empty() or tokens.has(key) and tokens[key] != value:
			return false
		tokens[key] = value
		if bit != 0:
			masks[key] = masks.get(key, 0) | bit
	return true


static func _scan(tokens: Dictionary, words: Array) -> Array:
	var result := []
	var i := 0
	while i < words.size():
		if words[i] == ",":
			result.append(",")
			i += 1
			continue
		var key := ""
		var found := ""
		var stop := i
		for j in range(i, mini(i + 16, words.size())):
			key += ("" if j == i else " ") + words[j]
			if tokens.has(key):
				found = tokens[key]
				stop = j + 1
		# Preserve an explicitly published letter A. Otherwise it is an article.
		if found.is_empty() and words[i] == "A":
			found = "PAD"
			stop = i + 1
		if found.is_empty():
			return []
		result.append(found)
		i = stop
	return result


static func _valid_row(row: Variant, rank: int) -> bool:
	if not row is Dictionary or not row.get("rank") is int or row.rank != rank or \
			not row.get("features") is Array or row.features.size() > 8 or row.size() > 6:
		return false
	for field in row:
		if field not in ["rank", "features", "x", "y", "request", "choice"]:
			return false
	return _coordinates(row.get("x"), row.get("y"))


static func _coordinates(x: Variant, y: Variant) -> bool:
	if x == null and y == null:
		return true
	return x is int and y is int and x >= -32767 and x <= 32767 and y >= -32767 and y <= 32767


## Rows in ephemeral rank order. X increases right, Y increases down.
## Index is zero-based in ranked, or -1 on abstention. No public text is echoed.
static func resolve(phrase: String, ranked: Array, nouns: Array, action_prefixes: Array = []) -> Dictionary:
	var result := _resolve(phrase, ranked, nouns, action_prefixes)
	result.erase("_mask")
	result.make_read_only()
	return result


static func _resolve(phrase: String, ranked: Array, nouns: Array, action_prefixes: Array) -> Dictionary:
	var words := _words(phrase, 256)
	if words.is_empty():
		return _result("invalid_text")
	if words.back() == ".":
		words.pop_back()
	if ranked.is_empty() or ranked.size() > 8:
		return _result("invalid_rows")
	var tokens := _syntax.duplicate()
	var masks := {}
	if not _register(tokens, masks, nouns, "PAD") or not _register(tokens, masks, action_prefixes, "ACTION"):
		return _result("invalid_vocabulary")
	for i in ranked.size():
		var row: Variant = ranked[i]
		if not _valid_row(row, i + 1):
			return _result("invalid_rows")
		for group in row.features:
			if not group is Array or group.is_empty() or group.size() > 8:
				return _result("invalid_rows")
			if not _register(tokens, masks, group, "", 1 << i):
				return _result("invalid_vocabulary")
	var parsed := _scan(tokens, words)
	if parsed.is_empty() and not words.is_empty():
		return _result("unknown_word")
	return _read(parsed, ranked, masks)


static func _result(reason: String, reading: Dictionary = {}, mask := 0) -> Dictionary:
	var index := -1
	var count := 0
	for i in 8:
		if mask & (1 << i):
			index = i
			count += 1
	if count != 1 or not reason.is_empty():
		index = -1
	if reason.is_empty():
		reason = "match" if count == 1 else "ambiguous" if count > 1 else "no_match"
	return {"index": index, "reason": reason, "relation": reading.get("relation", ""),
			"clues": reading.get("clues", 0), "matches": count, "immediate": reading.get("step", false),
			"corrected": reading.get("corrected", false), "_mask": mask}


static func _read(words: Array, rows: Array, masks: Dictionary) -> Dictionary:
	if not words.is_empty() and words[0] == "ACTION":
		words.pop_front()
	var negative: bool = not words.is_empty() and words[0] == "NOT"
	if negative:
		words.pop_front()
	var markers := ["BUT", ","] if negative else ["CHANGE", "NO", "EXCEPT", "NOT"]
	var split := words.find_custom(func(t): return t in markers)
	if split < 0:
		return _result("incomplete") if negative else _clause(words, rows, masks, false)
	var reverse: bool = words[split] == "EXCEPT" or words[split] == "NOT"
	# "Red, no blue" may exclude blue. Only a delimited "no" replaces the target.
	if words[split] == "NO" and (split == 0 or words[split - 1] != "," or \
			split + 1 >= words.size() or words[split + 1] != ","):
		return _result("incomplete")
	if not negative and words[split] == "NOT" and (split < 1 or words[split - 1] != ","):
		return _result("incomplete")
	var left := split
	var right := split + 1
	if left > 0 and words[left - 1] == ",":
		left -= 1
	if negative and right < words.size() and words[right] == "BUT":
		right += 1
	if right < words.size() and words[right] == ",":
		right += 1
	var first := words.slice(0, left)
	var second := words.slice(right)
	if not second.is_empty() and second[0] == "ACTION":
		second.pop_front()
	var discarded := _clause(second if reverse else first, rows, masks, false)
	if discarded.reason not in ["match", "ambiguous"]:
		return _result("invalid_correction")
	var answer := _clause(first if reverse else second, rows, masks, true)
	if (negative or reverse) and answer.index >= 0 and discarded._mask & (1 << answer.index):
		return _result("conflict")
	return answer


# Intersect every named feature. Never default to rank one.
static func _describe(words: Array, rows: Array, masks: Dictionary, reading: Dictionary) -> int:
	var mask := (1 << rows.size()) - 1
	var pending := false
	var seen := false
	for word in words:
		if word == "PAD":
			continue
		if word in ["AND", "WITH", ",", "PROPERTY"]:
			if pending or not seen and word != "PROPERTY":
				return -1
			pending = true
			continue
		if not masks.has(word):
			return -1
		mask &= masks[word]
		reading.clues += 1
		pending = false
		seen = true
	return -1 if pending else mask


static func _spatial(token: String) -> bool:
	return token.length() > 2 and token[1] == "_" and token[0] in "EZM"


static func _clause(words: Array, rows: Array, masks: Dictionary, corrected: bool) -> Dictionary:
	var pos := words.find_custom(_spatial)
	if pos >= 0 and words.rfind_custom(_spatial) != pos:
		return _result("conflict")
	var op: String = "" if pos < 0 else words[pos]
	var relation := "attribute" if pos < 0 else op.substr(2)
	var reading := {"relation": relation, "clues": 0, "step": false, "corrected": corrected}
	var target := words
	var anchors := []
	if pos >= 0:
		var start := pos
		var stop := pos + 1
		if start > 0 and words[start - 1] == "STEP":
			start -= 1
			reading.step = true
		if op[0] == "Z" and stop < words.size() and words[stop] == "STEP":
			stop += 1
			reading.step = true
		if reading.step and (op[0] == "M" or relation == "between"):
			return _result("conflict", reading)
		var before := words.slice(0, start)
		var after := words.slice(stop)
		if op[0] == "M":
			target = before + after
		elif op[0] == "E":
			target = before
			anchors = after
		else:
			var at := before.find_custom(func(t): return t == "AT" or \
					(t == "WITH" and relation in ["diagonal", "adjacent"]))
			anchors = before.slice(at + 1)
			target = after if at < 0 else before.slice(0, at) + after
	var candidates := _describe(target, rows, masks, reading)
	if candidates < 0 or pos < 0 and reading.clues == 0:
		return _result("incomplete", reading)
	if pos < 0:
		return _result("", reading, candidates)
	for row in rows:
		if row.get("x") == null:
			return _result("missing_geometry", reading)
	for i in rows.size():
		for j in i:
			if rows[i].x == rows[j].x and rows[i].y == rows[j].y:
				return _result("duplicate_cell", reading)
	if op[0] == "M":
		return _result("", reading, _extreme(rows, candidates, relation))
	var other := []
	if relation == "between":
		var connector := func(t): return t in ["AND", "WITH"]
		var join := anchors.find_custom(connector)
		if join < 0 or join != anchors.rfind_custom(connector):
			return _result("conflict", reading)
		other = anchors.slice(join + 1)
		anchors = anchors.slice(0, join)
	var a := _anchor(anchors, rows, masks, reading)
	var b := _anchor(other, rows, masks, reading) if relation == "between" else a
	if a == -1 or b == -1:
		return _result("missing_anchor", reading)
	if a < 0 or b < 0:
		return _result("ambiguous_anchor", reading)
	if relation == "between" and a == b:
		return _result("conflict", reading)
	var survivors := 0
	for i in rows.size():
		if candidates & (1 << i) and i != a and i != b and _relative(rows[i], rows[a], rows[b], relation, reading.step):
			survivors |= 1 << i
	return _result("", reading, survivors)


static func _anchor(words: Array, rows: Array, masks: Dictionary, reading: Dictionary) -> int:
	var previous: int = reading.clues
	var mask := _describe(words, rows, masks, reading)
	if mask <= 0 or reading.clues == previous:
		return -1
	if mask & (mask - 1):
		return -2
	var index := 0
	while mask > 1:
		mask >>= 1
		index += 1
	return index


static func _extreme(rows: Array, candidates: int, relation: String) -> int:
	var best := -32768
	var winners := 0
	for i in rows.size():
		if not candidates & (1 << i):
			continue
		var score: int
		match relation:
			"leftmost": score = -rows[i].x
			"rightmost": score = rows[i].x
			"topmost": score = -rows[i].y
			_: score = rows[i].y
		if score > best:
			winners = 0
			best = score
		if score == best:
			winners |= 1 << i
	return winners


static func _relative(row: Dictionary, a: Dictionary, b: Dictionary, relation: String, step: bool) -> bool:
	var x: int = row.x - a.x
	var y: int = row.y - a.y
	if step and maxi(absi(x), absi(y)) != 1:
		return false
	match relation:
		"above": return x == 0 and y < 0
		"below": return x == 0 and y > 0
		"left": return x < 0 and y == 0
		"right": return x > 0 and y == 0
		"diagonal": return absi(x) == absi(y)
		"adjacent": return absi(x) + absi(y) == 1
		"between":
			var dx: int = row.x - b.x
			var dy: int = row.y - b.y
			return x * dy == y * dx and x * dx + y * dy < 0
	return false
