extends SceneTree

const Advisor := preload("story_advisor.gd")
const Worker := preload("story_worker.gd")
const Wire := preload("local_story_wire.gd")
const EXPECTED := ("Read the situation. Is this a strong moment for emphasis? " +
		"The current tone of voice is the main clue. Answer only Yes or No.")


func _instructions(row: PackedStringArray) -> String:
	return Advisor.INSTRUCTIONS if row[1] == "story" else "custom"


func _ready_worker(worker: Worker) -> bool:
	var end := Time.get_ticks_msec() + 8000
	while not worker.ready and worker.error.is_empty() and Time.get_ticks_msec() < end:
		OS.delay_msec(1)
	return worker.ready


func _reply(worker: Worker, job: int) -> Worker.Reply:
	var end := Time.get_ticks_msec() + 8000
	while Time.get_ticks_msec() < end:
		var result := worker.poll_job(job)
		if result != null:
			return result
		OS.delay_msec(1)
	return null


func _exercise(worker: Worker, rows: PackedStringArray, accent: bool) -> bool:
	var path := ProjectSettings.globalize_path("res://accent" if accent else "res://standard")
	var pin := FileAccess.get_sha256(path.path_join("StoryWorker.exe"))
	if accent:
		var bad := Worker.new()
		var rejected := bad.start_accent(path, "0".repeat(64)) and not _ready_worker(bad) and bad.error == "checksum"
		bad.close()
		if not rejected:
			return false
	if not (worker.start_accent(path, pin) if accent else worker.start(path, pin)):
		return false
	for index in rows.size():
		if not _ready_worker(worker):
			return false
		var row := rows[index].split("\t")
		var job := worker.submit(_instructions(row), row[2], int(row[0]), 100 if row[4] == "timeout" else 5000)
		if job != index + 1:
			return false
		var error := "invalid" if accent and row[0] == "1" and row[3] == "-" else ""
		if row[4] == "cancel":
			OS.delay_msec(20)
			if not worker.cancel_job(job):
				return false
			error = "cancelled"
		if row[4] == "timeout":
			error = "timeout"
		var reply := _reply(worker, job)
		var wanted := '{"choice":%s}' % row[0] if error.is_empty() else ""
		if reply == null or reply.job != job or reply.error != error or reply.wire != wanted:
			print("Unexpected reply on job ", job, " accent=", accent, " expected=", error,
					" result=", reply.error if reply != null else "missing", " worker=", worker.error)
			return false
	return true


func _provider(instructions: String, text: String, count: int, _budget: int, stop: Callable) -> String:
	if instructions == "custom" and text == "raw" and count == 1 and not stop.call():
		return '{"choice":0}'
	return ""


func _passthrough(worker: Worker) -> bool:
	if worker.start_accent("relative") or not worker.start_provider(_provider) or not _ready_worker(worker):
		return false
	if worker.submit("custom", "raw", 0) != 0:
		return false
	if worker.submit(Advisor.INSTRUCTIONS, "x".repeat(4097), 1) != 0:
		return false
	var reply := _reply(worker, worker.submit("custom", "raw", 1))
	return reply != null and reply.error.is_empty() and reply.wire == '{"choice":0}'


func _check(rows: PackedStringArray) -> bool:
	if Wire.ACCENT_INSTRUCTIONS != EXPECTED or Wire.new().accent(Advisor.INSTRUCTIONS, "") != "":
		return false
	if Wire.new().accent(Advisor.INSTRUCTIONS, rows[0].split("\t")[2].rpad(4097)) != "":
		return false
	for index in rows.size():
		var row := rows[index].split("\t")
		var projected := Wire.new().accent(_instructions(row), row[2])
		if projected != ("" if row[3] == "-" else row[3]):
			print("Projection mismatch on row ", index + 1)
			return false
	var custom := Worker.new()
	var ok := _passthrough(custom)
	custom.close()
	if not ok:
		return false
	if OS.get_name() == "Windows":
		for accent in [true, false]:
			var worker := Worker.new()
			ok = _exercise(worker, rows, accent)
			worker.close()
			if not ok:
				return false
	return true


func _initialize() -> void:
	var rows := FileAccess.get_file_as_string("res://vectors.tsv").split("\n", false)
	if _check(rows):
		print("ACCENT PASS %d pipe=%d" % [rows.size(), int(OS.get_name() == "Windows")])
		quit(0)
	else:
		quit(1)
