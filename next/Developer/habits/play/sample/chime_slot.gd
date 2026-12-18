extends RefCounted
## One host checkpoint owns the selected line and Ling's complete gesture history.

const Retention := preload("res://addons/gamecue_reader/gesture_retention.gd")
const SLOT := "user://ling.gchs"
const PROFILE := "res://samples/studio.gch"

var _profile := ""
var _moments := []


func _init(lines: Array) -> void:
	if FileAccess.file_exists(PROFILE):
		_profile = FileAccess.get_file_as_string(PROFILE)
	for line: Dictionary in lines:
		_moments.append(line.beat + "/" + line.tone)


func new_actor() -> Retention:
	# Let the learned repeat penalty operate after the director's 1.8 s decision gap.
	return Retention.new("lantern_lane", "third_chime", "ling", ["index_raise", "small_nod"],
		_moments, _profile, true, ["expressive"])


func read_slot(now_ms: int, path := SLOT) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null or file.get_length() > 16512:
		return {}
	var data := file.get_buffer(file.get_length())
	file.close()
	for byte in data:
		if byte != 10 and (byte < 32 or byte > 126):
			return {}
	var text := data.get_string_from_ascii()
	var parts := text.split("\n", true, 2)
	if parts.size() != 3 or parts[0] != text.substr(65).sha256_text():
		return {}
	var header := parts[1].split("|")
	if header.size() != 3 or header[0] != "CHIME1":
		return {}
	var number := header[1].to_int()
	var line := header[2].to_int()
	if str(number) != header[1] or number <= 0 or str(line) != header[2] or line < -1 or line >= _moments.size():
		return {}
	# Validate a fresh instance first. A rejected restore blocks its receiver.
	var candidate := new_actor()
	if not candidate.is_ready() or not candidate.restore(parts[2], now_ms, number):
		return {}
	return {"owner":candidate, "line":line, "checkpoint":number}


func write_slot(owner: Retention, now_ms: int, line: int, checkpoint: int) -> int:
	if FileAccess.file_exists(SLOT):
		var previous := read_slot(now_ms)
		if previous.is_empty():
			return 0
		checkpoint = maxi(checkpoint, previous.checkpoint)
	var number := checkpoint + 1
	var memory := owner.capture(now_ms, number)
	if memory.is_empty():
		return 0
	var body := "CHIME1|%d|%d\n%s" % [number, line, memory]
	var temp := SLOT + ".part"
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if file == null:
		return 0
	var ok := file.store_string(body.sha256_text() + "\n" + body)
	file.flush()
	ok = ok and file.get_error() == OK
	file.close()
	if not ok or read_slot(now_ms, temp).is_empty():
		return 0
	if DirAccess.rename_absolute(ProjectSettings.globalize_path(temp), ProjectSettings.globalize_path(SLOT)) != OK:
		return 0
	return number
