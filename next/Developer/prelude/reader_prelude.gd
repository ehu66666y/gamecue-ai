extends RefCounted
## Optional loading-screen work. Shares only the initialized model.

const Reader := preload("res://addons/gamecue_reader/speech_reader.gd")
const Dialogue := preload("res://addons/gamecue_reader/dialogue_port.gd")
const SINGLES := [
	"Fold the linen.", "小弦，把缎子别好。", "Fold the cloth.", "叠一下帆布。",
	"Pin the leftmost one.", "叠一下离我最近的那块。", "Is the linen folded?",
	"取消。", "Pin the satin. No, pin the linen.", "叠一下缎子，改成叠麻布。"
]
const REPLIES := [
	"The satin, please.", "Actually, fold the linen.", "把它别好。", "Wait, pin it instead.", "Stop."
]

var _reader: Reader
var _dialogue: Dialogue
var _frame: Dictionary
var _next := 0


func _init(model: Reader.Head) -> void:
	var verbs := {"fold": ["fold", "叠", "叠一下"], "pin": ["pin", "别好"]}
	var terms := Reader.Glossary.new()
	_reader = Reader.new(model)
	if not _reader.configure(verbs, ["Pip", "小弦"]) or not terms.load_nouns(
			["linen", "satin", "cloth", "canvas", "麻布", "缎子", "布料", "帆布"]):
		push_error("Reader prelude needs a loaded speech model and a valid vocabulary.")
		return
	_reader.set_glossary(terms)
	_frame = {"actor": "rehearsal", "revision": 1, "items": [
		{"id": "a", "generation": 1, "label": "linen", "names": ["麻布", "cloth", "布料"],
			"verbs": ["fold", "pin"], "tags": [], "distance": 1.0, "alignment": 0.7,
			"player_distance": 3.0, "horizontal": -1.0},
		{"id": "b", "generation": 1, "label": "satin", "names": ["缎子", "cloth", "布料"],
			"verbs": ["fold", "pin"], "tags": [], "distance": 3.0, "alignment": 0.2,
			"player_distance": 1.0, "horizontal": 1.0}
	]}
	var frame := _frame
	_dialogue = Dialogue.new(_reader, frame.actor, func(): return frame,
			func(_op): return "denied", func(_op): return false)


## Reads one synthetic line. Returns false after the last line. Safe to discard between calls.
func step() -> bool:
	if _dialogue == null or _next >= SINGLES.size() + REPLIES.size():
		return false
	if _next < SINGLES.size():
		_reader.ask(SINGLES[_next], _frame, _next + 1)
		_reader.invalidate()
	else:
		var j := _next - SINGLES.size()
		if j == 0:
			_dialogue.offer("fold", _next + 1)
		_dialogue.ask(REPLIES[j], _next + 2)
		if j == REPLIES.size() - 1:
			_dialogue.stop()
	_next += 1
	return true


func run() -> bool:
	while step():
		pass
	return _dialogue != null
