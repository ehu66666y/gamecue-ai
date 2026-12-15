extends SceneTree
## One CPU session. The job contains just the model path, thread count and plain texts.
func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var job: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://job.json"))
	var opened: String = ClassDB.class_call_static("GameCueNative", "dispatch", "open_intent", job.model, str(int(job.threads)))
	if opened != "ready":
		quit(4)
		return
	var mode: String = ClassDB.class_call_static("GameCueNative", "dispatch", "pooling")
	if mode not in ["1", "2", "3"]:
		ClassDB.class_call_static("GameCueNative", "dispatch", "close")
		quit(7)
		return
	var out := FileAccess.open("res://vectors.jsonl", FileAccess.WRITE)
	for text: String in job.inputs:
		var values: String = ClassDB.class_call_static("GameCueNative", "dispatch", "embed", text)
		if values.is_empty():
			out.close()
			ClassDB.class_call_static("GameCueNative", "dispatch", "close")
			quit(5)
			return
		# Return an input digest to detect accidental reordering without echoing user text.
		out.store_line('["%s",%s,%s]' % [text.sha256_text(), mode, values])
	out.close()
	ClassDB.class_call_static("GameCueNative", "dispatch", "close")
	quit(0)
