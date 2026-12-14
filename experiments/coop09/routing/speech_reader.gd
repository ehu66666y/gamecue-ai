extends RefCounted
## One local command stream per actor. Supply only currently permitted candidates.
const Head := preload("speech_head.gd")
const Live := preload("res://addons/gamecue_ai/live_commands.gd")
const Language := Live.Language
const AXES := ["Left","Right","ActorNear","ActorFar","PlayerNear","PlayerFar"]
const QUERIES := ["the leftmost one", "the rightmost one", "the one closest to you",
	"the one farthest from you", "the one closest to me", "the one farthest from me"]
const REASONS := ["left", "right", "actor_near", "actor_far", "player_near", "player_far"]

var _live := Live.new()
var _head: Head
var _current := {}
var _vocabulary := []


func _init(shared_head: Head) -> void:
	_head = shared_head


func configure(verbs: Dictionary, addresses: Array = [], ttl := 300, ledger: Live.Ledger = null) -> bool:
	invalidate()
	_vocabulary.clear()
	if not _live.configure(verbs, addresses, ttl, ledger) or _head == null or not _head.ready():
		return false
	for verb: String in verbs:
		for word: String in verbs[verb]:
			_vocabulary.append([Language.VERB, Language._normalize(word), verb])
	for word: String in addresses:
		_vocabulary.append([Language.ADDRESS, Language._normalize(word), ""])
	return true


func current() -> Dictionary:
	return _current.duplicate()


func invalidate() -> void:
	_current = {}
	_live.invalidate()


func confirm(token: String, frame: Dictionary, tick: int, guard: Callable) -> bool:
	if token.is_empty() or token != _current.get("token"):
		return false
	var ok := _live.confirm(token, frame, tick, guard)
	_current = _live.current()
	return ok


func settle(token: String, frame: Dictionary, tick: int, guard: Callable, apply: Callable) -> bool:
	if token.is_empty() or token != _current.get("token"):
		return false
	var ok := _live.settle(token, frame, tick, guard, apply)
	_current = _live.current()
	return ok


func _mark(text: String, items: Array) -> Dictionary:
	var hits := {}
	for entry: Array in _vocabulary:
		Language._match_alias(text, hits, entry[1], entry[0], entry[2])
	for item: Dictionary in items:
		Language._noun(text, hits, item.label, item.id)
		for alias: String in item.get("names", []):
			Language._noun(text, hits, alias, item.id)
	var line := ""
	var pos := 0
	var u := {"names": [], "actions": [], "targets": {}, "verbs": {}, "collision": false}
	while pos < text.length():
		if not hits.has(pos):
			line += text[pos]
			pos += 1
			continue
		var hit: Dictionary = hits[pos]
		hit.position = line.length()
		line += hit.kind
		if hit.kind == "" or hit.ids.size() != 1:
			u.collision = true
		if hit.kind == Language.VERB:
			u.actions.append(hit)
			u.verbs.merge(hit.ids)
		if hit.kind == Language.NOUN:
			u.names.append(hit)
			if hit.ids.size() == 1:
				u.targets.merge(hit.ids)
		pos += hit.width
	u.line = line
	return u


func ask(text: String, frame: Dictionary, tick: int, offered_verb: String = "") -> Dictionary:
	if _vocabulary.is_empty():
		return _hold("unconfigured","stale")
	var first := _live.ask(text, frame, tick, offered_verb)
	if first.route not in ["preview","none","clarify"] or first.reason in ["invalid","timeout","alias_collision"]:
		_current = first
	else:
		var folded := Language._normalize(text)
		if _head.has("MixedStop",folded):
			_current = _hold("withdrawn","cancel")
		elif _head.has("MixedMention",folded):
			_current = _hold("mention","none")
		else:
			_current = _evaluate(first, _mark(folded,frame.items), frame, tick, offered_verb)
	return current()


func _hold(reason: String, route := "clarify") -> Dictionary:
	_live.invalidate()
	return {"route": route, "reason": reason, "verb": "", "target": "", "token": "", "can_confirm": false}


func _qualified(line: String, noun: Dictionary) -> bool:
	var left := line.left(noun.position).strip_edges(false,true)
	return not _head.has("Boundary",left) or _head.has("Prefix",left) or \
			_head.has("MissingTail",line.substr(noun.position+1))


static func _other(x: PackedFloat64Array, i: int) -> float:
	return maxf(maxf(x[i+1],x[i+2]),maxf(x[i+3],x[i+4]))


func _recheck(query: String, reason: String, target: String, axis: String, frame: Dictionary,
		tick: int, op: String) -> Dictionary:
	var fresh := _live.ask(query,frame,tick,op)
	if fresh.route != "preview" or fresh.verb != op or \
			(fresh.target != target if target != "" else fresh.reason != axis):
		return _hold("unconfirmed")
	fresh.reason = reason
	return fresh


# A vote can request a second read. It cannot choose an ID or mint a ticket.
func _evaluate(first: Dictionary, u: Dictionary, frame: Dictionary, tick: int, prior: String) -> Dictionary:
	var line: String = u.line
	var score := _head.scores(line, prior != "")
	if score.size() != 10:
		return _hold("invalid")
	var p := score[0] - _other(score,0)
	var c := score[5] - _other(score,5)
	var n: int = u.names.size()
	var a: int = u.actions.size()
	var verb_at: int = -1 if a == 0 else u.actions[-1].position
	var item_at: int = -1 if n == 0 else u.names[-1].position
	var several: bool = u.targets.size() > 1
	var dangling := item_at >= 0 and verb_at > item_at and _head.has("Dangling",line.substr(verb_at+1)) \
			and (a > 1 or _head.has("IncompleteLink",line.substr(item_at+1)))
	var direct := _head.has("Direct",line)
	var command := _head.has("Explicit",line)
	var report := _head.has("Report",line)
	if _head.has("Stop",line):
		return _hold("withdrawn","cancel")
	if _head.has("Refusal",line) or _head.has("NonDirective",line):
		return _hold("mention","none") if first.route == "preview" else first
	if n > 0 and _head.has("LookElsewhere",line):
		return _hold("outside")
	if first.route == "preview":
		if not several and _head.has("Tripwire",line):
			return _hold("veto","none")
		if not command and not several and p < 1 and _head.has("FixedReport",line) and not _head.has("Standalone",line):
			return _hold("description","none")
		if not direct and ((score[3]-score[0] > 0.2 and score[8] > score[5]) or \
				(report and not (p >= 2.5 and (several or _head.has("Standalone",line))))):
			return _hold("report","none")
		if score[2] > score[0]+1 and score[7] > score[5]+1 and _head.has("Reject",line):
			return _hold("withdrawn","cancel")
		if first.reason == "name":
			var named := []
			for name: Dictionary in u.names:
				if name.ids.has(first.target):
					named.append(name)
			if named.is_empty() or _qualified(line,named[-1]):
				return _hold("modifier")
			if not several and _head.has("Changed",line) and \
					(score[9] > score[5]-1 or _head.has("Changed",line.substr(item_at+1))):
				return _hold("incomplete_repair")
			if dangling:
				return _hold("unbound")
		elif n == 0 and not _head.has("Spatial",line) and score[9] > score[5]-2:
			return _hold("weak_axis")
		return first
	if _head.has("Tripwire",line) or (not several and _head.has("Reject",line)) or dangling:
		return first
	var none: bool = first.route == "none"
	if none and n == 0 and prior != "" and _head.has("Deictic",line) and not _head.has("Spatial",line):
		return _hold("reference")
	if not none and score[3]-score[0] > 2 and score[8]-score[5] > 1 and score[3] > score[1]+1 \
			and not direct and _head.has("Context",line):
		return _hold("aside","none")
	if first.reason in ["verb_collision","unavailable","unresolved_order","missing_axis","ambiguous","undecided"]:
		return first
	if (report or (p < 1 and _head.has("FixedReport",line))) and not command and \
			not ((several and _head.has("Correction",line)) or (prior != "" and p > 3.5 and _head.has("Standalone",line))):
		return first
	if u.verbs.size() > 1 or u.collision:
		return first
	var op: String = u.verbs.keys()[0] if a > 0 else prior
	if op == "" or (prior != "" and op != prior):
		return first
	if n == 0:
		if p >= -0.6 and c >= -0.8 and _head.has("Spatial",line):
			var axis := -1
			for i in AXES.size():
				if _head.has(AXES[i],line):
					if axis >= 0:
						return _hold("axes")
					axis = i
			if axis >= 0:
				return _recheck(QUERIES[axis],"axis","",REASONS[axis],frame,tick,op)
		if none and (not _head.has("Context",line) or command) and \
				((_head.has("Unresolved",line) and score[1] > score[3]-0.5) or \
				(score[1] > score[3]+1 and _head.has("Referential",line)) or direct) and \
				maxf(score[2],score[3]) < maxf(score[0],score[1])+2:
			return _hold("unspecified")
		return first
	var last: Dictionary = u.names[-1]
	if several:
		if u.targets.size() == 2 and p > 0 and c > -0.3 and not _head.has("Alternate",line) and \
				(_head.has("Correction",line) or (item_at > verb_at and verb_at > u.names[0].position and \
				p > 2 and c > 1.5 and _head.has("Switch",line))):
			if u.names[0].ids == last.ids or _qualified(line,last):
				return first
			return _recheck(last.term,"amended",last.ids.keys()[0],"",frame,tick,op)
		if none and _head.has("Unresolved",line) and (_head.has("Alternate",line) or score[1] >= score[3]):
			return _hold("several")
		return first
	if n == 1 and a <= 1 and p > 0 and c > 0 and not _qualified(line,last) and not _head.has("Correction",line) \
			and not (p < 1.25 and not command and _head.has("Context",line)) \
			and (direct or (prior != "" and _head.has("Standalone",line)) or (p > 2 and c > 2)):
		return _recheck(last.term,"direct",last.ids.keys()[0],"",frame,tick,op)
	return first
