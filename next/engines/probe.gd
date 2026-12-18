extends SceneTree

const Desk := preload("res://samples/label_desk.gd")


func _initialize() -> void:
	if not _exercise():
		push_error("GameCue packed desk failed")
		quit(1)
		return
	print("GAMECUE_DESK_OK 2 languages")
	quit(0)


func _exercise() -> bool:
	var head := Desk.Reader.Head.new()
	if not head.load_bytes(FileAccess.get_file_as_bytes("res://addons/gamecue_reader/speech.bin")):
		return false
	for text in ["Label the spool rack.", "给线轴架贴签。"]:
		var desk := Desk.new()
		var port := desk.connect_actor(head)
		if port == null or port.ask(text, 1).route == "preview":
			return false
		desk.toggle_rack()
		var first := port.ask(text, 2)
		if first.target != "rack" or not port.confirm(first, 3):
			return false
		port.stop()
		if port.settle(first, 4) or desk.tagged("rack"):
			return false
		var replaced := port.ask(text, 5)
		desk.replace_items()
		if port.confirm(replaced, 6):
			return false
		var final := port.ask(text, 7)
		if not port.confirm(final, 8) or desk.tagged("rack"):
			return false
		if not port.settle(final, 9) or not desk.tagged("rack") or desk.tagged("spool"):
			return false
		if port.settle(final, 10):
			return false
	return true
