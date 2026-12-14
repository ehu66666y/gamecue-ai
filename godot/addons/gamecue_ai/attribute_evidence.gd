extends RefCounted
## Optional evidence inside an already admitted review. Unknown words carry
## no evidence. This vote belongs to the strict SceneReference family.
const Scene := preload("res://addons/gamecue_ai/scene_reference.gd")
const Plan := preload("res://addons/gamecue_ai/review_plan.gd")
const Wire := preload("res://addons/gamecue_ai/review_wire.gd")

# A hard veto (!) survives a host alias. An unsupported relation (?) is
# inconclusive. The mirrored tables are checked in tests/scene_reference.
const TERMS := [
	"!|cancel|abort|halt|freeze|undo|stop|wait|hold on|hang on|pause|never|nevermind|forget|ignore|disregard|skip|withdraw|leave|drop that|scratch it|scratch that request|changed my mind|kidding|joking|only joking|don't|don't want|dont|do not|doesn't|shouldn't|wouldn't|wasn't|can't|cannot|won't|didn't|isn't|aren't|couldn't|mustn't|nothing|nothing else|won't be|against|refuse|reject|without|avoid|other than|except|missing|neither|none|no longer|no thanks|if|pass on|hold off|give up|put it back|keep it|not anymore|no need|nah|nope|quit|unselect|cancelled|canceled",
	"!|why|when|where|who|whether|whose|is there|are there|how many|i wonder|heard|said|says|told|asked|quoted|last time|someone|what if|suppose|imagine|pretend|maybe|not sure|i forget|possibly|can't remember|either|or|both|all of|each|every|anything|whatever|some other|another|whichever|any of|one of|pick any|multiple",
	"?|above all|apart from|away from|closest|nearest|furthest|farthest|near|nearer|next row|further|farther|besides|first|second|third|fourth|fifth|sixth|seventh|eighth|last one|other side|behind|in front|outside|opposite of",
	"!|取消|作废|撤回|撤销|收回|别|停|算了|算啦|算吧|等等|等一下|等会|先别|先不|取消了|撤掉|勿|休想|禁止|并非|没想好|没决定|不必|不用|不想|不需要|不要|不许|不能|不行|不对劲|不再|没让|没有|没说|没想|放弃|作罢|打住|开玩笑|反悔|当我没说|当没说过|免了|开个玩笑|不确定|不知道|忘了",
	"!|他问|她问|说过|他说|她说|都说|据说|听说|提到|原来|昨天|上次|以前|如果|假如|假设|为什么|谁|多少|什么|是不是|有没有|或|二选一|还是|全部|一起|两个|随便|随意|任意|任选|哪个都行|都可以|其中一|都要|远一点|近一点|更近|更远|最近|最远|后面|前面|对面|之外|除了|第|不可以",
	"nw|upper left|top left|north west|northwest|upper left hand|top left hand|top lefthand|左上|左上方|左上角|最左上角|西北|西北角",
	"ne|upper right|top right|north east|northeast|upper right hand|top right hand|top righthand|右上|右上方|右上角|最右上角|东北|东北角",
	"sw|lower left|bottom left|south west|southwest|lower left hand|bottom left hand|bottom lefthand|左下|左下方|左下角|最左下角|西南|西南角",
	"se|lower right|bottom right|south east|southeast|lower right hand|bottom right hand|bottom righthand|右下|右下方|右下角|最右下角|东南|东南角",
	"mid|dead center|middle one|right in the middle|dead centre|正中央|正中心|正中间|正中",
	"-|bring over|hand over|pass over|take over|bring it over|take it over|hand it over|over there|over here|over to",
	"not|not|不是",
	"but|but|而是|是",
	"actually|actually|scratch that|i mean|i meant|make that|correction|sorry i mean|不对|我是说|改成|换成|改为|说错了",
	"instead of|instead of|rather than",
	"no|no",
	"left of|left of|to the left of|on the left of|on the left side of",
	"right of|right of|to the right of|on the right of|on the right side of",
	"above|above|over|on top of",
	"below|below|under|beneath|underneath",
	"next to|next to|adjacent to|beside|alongside|right next to|by the side of",
	"diagonal to|diagonal to|diagonal from|diagonally opposite|diagonally across from|diagonally from",
	"between|between",
	"左|左|左边|左侧|左面|左方|以左",
	"右|右|右边|右侧|右面|右方|以右",
	"上面|上方|上面|上边|上头",
	"下面|下方|下面|下边|下头",
	"旁边|旁边|旁|紧挨着|相邻|紧邻|边上|隔壁|隔壁的",
	"对角|对角|斜对角|对角线|斜对面",
	"之间|之间|中间",
	"leftmost|leftmost|left most|far left|furthest left|farthest left|on the far left|最左边|最左侧|最左|最靠左|左端",
	"rightmost|rightmost|right most|far right|furthest right|farthest right|on the far right|最右边|最右侧|最右|最靠右|右端",
	"topmost|topmost|uppermost|very top|top row|at the top|最上面|最上方|最上边|最上|最顶上|最顶端|顶排",
	"bottommost|bottommost|lowermost|very bottom|bottom row|at the bottom|最下面|最下方|最下边|最下|最底下|最底端|底排",
	"directly|directly|immediately|one cell|one step|一格",
	"and|and|和|与|跟",
	"在|在|位于|夹在|处在",
	"?|不|没|甭|莫|勿用|left|right|farther away|back row|next door|closest to",
]
static var _roles: Dictionary = _lexicon()


static func _lexicon() -> Dictionary:
	var table := {}
	for line in TERMS:
		var parts: PackedStringArray = line.split("|")
		for i in range(1, parts.size()):
			table[_key(parts[i])] = parts[0]
	table.make_read_only()
	return table


static func _latin(code: int) -> bool:
	return (code >= 65 and code <= 90) or (code >= 97 and code <= 122)


static func _split(value: String, limit: int) -> Array:
	if value.is_empty() or value.length() > limit:
		return []
	var result := []
	var word := ""
	for i in value.length() + 1:
		var c: int = value.unicode_at(i) if i < value.length() else 32
		if _latin(c) or (c >= 48 and c <= 57):
			word += value[i].to_lower()
			continue
		if c in [39, 8217] and not word.is_empty() and i + 1 < value.length() and _latin(value.unicode_at(i + 1)):
			continue
		if not word.is_empty():
			result.append(word)
			word = ""
		if i == value.length() or value[i] in " -　‐‑":
			continue
		if (c >= 0x3400 and c <= 0x4dbf) or (c >= 0x4e00 and c <= 0x9fff):
			result.append(value[i])
		elif value[i] in ",，.。?!？！:：;；…—、":
			result.append(",")
		else:
			return []
	return result


static func _key(value: Variant) -> String:
	if not value is String:
		return ""
	var values := _split(value, 128)
	return "" if values.is_empty() or values.size() > 32 or "," in values else " ".join(values)


static func _ignore(values: Array, ignored: Dictionary) -> bool:
	if values.size() > 16:
		return false
	for text in values:
		var key := _key(text)
		if key.is_empty():
			return false
		ignored[key] = true
	return true


static func _error(reason: String) -> Dictionary:
	var result := Scene._result(reason)
	result.erase("_mask")
	result.make_read_only()
	return result
# Select the literal cell only. A void corner or half-cell centre has no match.
static func _grid(role: String, rows: Array) -> int:
	var left := 32768
	var right := -32768
	var top := 32768
	var bottom := -32768
	for i in rows.size():
		var row: Dictionary = rows[i]
		if row.get("x") == null:
			return -1
		for j in i:
			if row.x == rows[j].x and row.y == rows[j].y:
				return -2
		left = mini(left, row.x)
		right = maxi(right, row.x)
		top = mini(top, row.y)
		bottom = maxi(bottom, row.y)
	if role != "mid" and (left == right or top == bottom):
		return 0
	var x2 := left + right if role == "mid" else 2 * (left if role[1] == "w" else right)
	var y2 := top + bottom if role == "mid" else 2 * (top if role[0] == "n" else bottom)
	for i in rows.size():
		if rows[i].x * 2 == x2 and rows[i].y * 2 == y2:
			return 1 << i
	return 0


static func _relative(role: String) -> bool:
	return role in ["left of", "right of", "above", "below", "next to", "diagonal to", "between",
			"左", "右", "上面", "下面", "旁边", "对角", "之间"]


static func resolve(phrase: String, ranked: Array, nouns: Array, action_prefixes: Array = [],
		allow_relative_anchors := false) -> Dictionary:
	var words := _split(phrase, 256)
	if words.is_empty():
		return _error("invalid_text")
	if ranked.size() < 2 or ranked.size() > 8:
		return _error("invalid_rows")
	var ignored := {}
	if not _ignore(nouns, ignored) or not _ignore(action_prefixes, ignored):
		return _error("invalid_vocabulary")
	var masks := {}
	var width := 8
	for i in ranked.size():
		var row: Variant = ranked[i]
		if not Scene._valid_row(row, i + 1):
			return _error("invalid_rows")
		for group in row.features:
			if not group is Array or group.is_empty() or group.size() > 8:
				return _error("invalid_rows")
			for alias in group:
				var key := _key(alias)
				if key.is_empty():
					return _error("invalid_vocabulary")
				if ignored.has(key) or _roles.has(key):
					continue
				masks[key] = masks.get(key, 0) | (1 << i)
				width = maxi(width, key.count(" ") + 1)

	# One bit per permitted rank. Each alias can point to multiple rows.
	var terms := []
	var used := {}
	var end := 0
	for i in words.size():
		if words[i] == ",":
			continue
		var covered := i < end
		var best := 0
		var role := ""
		var key := ""
		for j in range(i, mini(i + (8 if covered else width), words.size())):
			if words[j] == ",":
				break
			key += ("" if i == j else " ") + words[j]
			var candidate: String = _roles.get(key, "")
			if candidate == "!":
				return _error("conflict")
			if candidate in ["not", "no", "instead of"]:
				if covered:
					return _error("conflict")
			if covered:
				continue
			if not candidate.is_empty():
				role = candidate
				best = 0
				end = j + 1
			elif role.is_empty() and masks.has(key):
				best = masks[key]
				end = j + 1
		if role == "-":
			continue
		if not allow_relative_anchors and _relative(role):
			return _error("missing_anchor")
		if role in ["nw", "ne", "sw", "se", "mid"]:
			best = _grid(role, ranked)
			if best == -1:
				return _error("missing_geometry")
			if best == -2:
				return _error("duplicate_cell")
			if best == 0:
				return _error("no_match")
		if best > 0:
			used[best] = true
			terms.append("v%d" % best)
		elif role == "?":
			return _error("incomplete")
		elif not role.is_empty():
			if role == "no":
				if i == 0 or words[i - 1] != "," or i + 1 >= words.size() or words[i + 1] != ",":
					return _error("incomplete")
				role = ", no ,"
			if role == "not" and not terms.is_empty():
				if words[i - 1] != ",":
					return _error("incomplete")
				role = ", not"
			if role == "but" and words[i] == "是" and (terms.is_empty() or terms[0] != "not"):
				continue
			if role == "在" and terms.is_empty():
				continue
			terms.append(role)
	if terms.size() > 64 or used.size() > 8:
		return _error("incomplete")
	if terms.is_empty():
		return _error("unknown_word")

	# The existing parser handles intersection, correction and grid relations.
	var compact := []
	for i in ranked.size():
		var groups := []
		for mask in used:
			if mask & (1 << i):
				groups.append(["v%d" % mask])
		compact.append({"rank": i + 1, "features": groups, "x": ranked[i].get("x"), "y": ranked[i].get("y")})
	return Scene.resolve(" ".join(terms), compact, [])


## Only accept the exact immutable observation and choices that supplied these rows.
static func vote(current: Dictionary, ranked: Array, nouns: Array, action_prefixes: Array = [],
		allow_relative_anchors := false) -> Dictionary:
	if not Scene._frozen(current) or not Wire.valid_request(current) or current.choices.size() != ranked.size():
		return {}
	for choice in current.choices:
		var row: Variant = ranked[choice.rank - 1]
		if not row is Dictionary or not row.is_read_only() or not is_same(row.get("request"), current) or \
				not is_same(row.get("choice"), choice) or not row.get("features") is Array or \
				not row.features.is_read_only() or row.features.size() > 8 or \
				not row.features.all(func(group): return group is Array and group.is_read_only()):
			return {}
	var result := resolve(current.text, ranked, nouns, action_prefixes, allow_relative_anchors)
	if result.index < 0:
		return {}
	var scores := []
	for choice in current.choices:
		scores.append(10000 if choice.rank == result.index + 1 else 0)
	return Plan.vote(current, "scene_reference", scores, 10000, 10000)
