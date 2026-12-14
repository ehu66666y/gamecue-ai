extends SceneTree

const Legacy := preload("res://legacy.gd")
const Narrow := preload("res://narrow.gd")
var active := {}
var observed := PackedStringArray()
var hits := 0
var strings := 0
var routes := 0


func _guard(text: String) -> bool:
	strings += 1
	var matched := PackedStringArray()
	var old := Legacy.candidates(text)
	var gate := Narrow.candidates(text)
	for i in Legacy._patterns.size():
		var expected: bool = Legacy._patterns[i].search(text) != null
		var any := false
		for j in Narrow._patterns[i].size():
			if Narrow._patterns[i][j].search(text) == null:
				continue
			if not (gate[i] & (1 << j)):
				push_error("Missing lane %d/%d on %s" % [i, j, text])
				return false
			any = true
			active[8 * i + j] = true
		if expected != any or Legacy._hit(i, old, text) != expected or Narrow._hit(i, gate, text) != expected \
				or Narrow._hit(i, gate, text) != expected or gate[i] != (128 if expected else 0):
			push_error("Truth mismatch %d on %s" % [i, text])
			return false
		hits += int(expected)
		if expected:
			matched.append(str(i))
	observed.append("G " + ",".join(matched))
	if Legacy._ordinal(text, old) != Narrow._ordinal(text, gate) or Legacy._axis(text, old) != Narrow._axis(text, gate):
		push_error("Extraction mismatch on " + text)
		return false
	var v := text.count("\ue000")
	var n := text.count("\ue001")
	for offer in [false, true]:
		if Legacy._policy(text, old, v > 0, n > 0, v > 1, n > 1, offer) != \
				Narrow._policy(text, gate, v > 0, n > 0, v > 1, n > 1, offer):
			push_error("Policy mismatch on " + text)
			return false
	return true


func _item(id: String, label: String, names: Array) -> Dictionary:
	return {"id": id, "generation": 1, "label": label, "verbs": ["lift", "place"], "tags": [],
			"names": names, "distance": 0, "alignment": 0}


func _run() -> bool:
	var cases: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://inputs.json"))
	var old := Legacy.new()
	var narrow := Narrow.new()
	var verbs := {"lift": ["lift", "拿", "举起"], "place": ["place", "放好"]}
	var addresses := ["ivy", "阿羽"]
	if not old.configure(verbs, addresses) or not narrow.configure(verbs, addresses):
		return false
	var contexts := [{"actor": "observer", "revision": 1, "items": []},
		{"actor": "observer", "revision": 2, "items": [_item("b", "red box", ["box", "红盒"]),
			_item("l", "blue lamp", ["lamp", "蓝灯"])]}]
	for text: String in cases.guard:
		if not _guard(text):
			return false
	for text: String in cases.public:
		if not _guard(text):
			return false
		for context in contexts:
			for offer in ["", "lift"]:
				var a := old.resolve(text, context, offer)
				var b := narrow.resolve(text, context, offer)
				var marker := "\ue000" in text or "\ue001" in text or "\ue002" in text
				if a != b or (marker and (b.route != "none" or b.reason != "invalid")):
					push_error("Public route mismatch on " + text)
					return false
				observed.append("P %s/%s/%s/%s" % [a.route, a.verb, a.target, a.reason])
				routes += 1
	for i in Narrow._patterns.size():
		for j in Narrow._patterns[i].size():
			if not active.has(i * 8 + j):
				push_error("Unexercised lane %d/%d" % [i, j])
				return false
	var trace := FileAccess.open("res://observed.txt", FileAccess.WRITE)
	trace.store_line("\n".join(observed))
	trace.close()
	print("LANES_GD_OK strings=%d hit_guards=%d lanes=%d public_routes=%d" % [strings, hits, active.size(), routes])
	return true


func _init() -> void:
	quit(0 if _run() else 1)
