extends SceneTree

const Advisor := preload("story_advisor.gd")
const Worker := preload("story_worker.gd")
const Wire := preload("local_story_wire.gd")
const EXPECTED := ("Read the situation. Is this a strong moment for emphasis? " +
		"The current tone of voice is the main clue. Answer only Yes or No.")


const DELIVERY := "GCVM1\nQuiet-2.0\t-\nRest\t?\nquick\t+\n"
const SOFT := " The speaker sounds subdued and gentle."
const LOUD := " The speaker sounds emphatic and lively."


const CONTEXT := "GCVM2\no:alert\t+\no:grief\t-\no:wind\t?\np:deal\t+\np:funeral\t-\nt:bold\t++\nt:bright\t+\nt:calm\t-\nt:plain\t?\nt:subdued\t--\n"


const CHANGE := "GCVM3\t30\t60\no:alert\t+\t80\no:ash\t?\t-30\no:dust\t?\t0\no:fade\t?\t-29\no:faint\t?\t-61\no:fire\t?\t30\no:flame\t?\t65\no:grief\t-\t-100\no:peak\t+\t2000\np:after\t?\t-45\np:before\t?\t0\np:call\t+\t60\np:loss\t-\t-80\nt:bold\t++\t110\nt:cool\t-\t-16\nt:dull\t--\t-50\nt:plain\t?\t0\n"


func _check_change(rows: PackedStringArray) -> bool:
	var table := Wire.read_delivery(CHANGE, CHANGE.sha256_text())
	if not table.is_read_only() or table.get(":shift") != 30 or table.get(":seconds") != 60 or \
			table.get(":t:dull") != -50 or table.get("t:dull") != -2:
		return false
	for line in rows:
		var row := line.split("\t")
		if Wire.new().accent(_instructions(row), row[2], table) != row[3]:
			print("Change projection mismatch ", row[2])
			return false
	for bad: String in [
		"GCVM3\t0\t60\nt:x\t+\t1\n",
		"GCVM3\t30\t0\nt:x\t?\t0\n",
		"GCVM3\t30\t301\nt:x\t?\t0\n",
		"GCVM3\t4001\t1\nt:x\t?\t0\n",
		"GCVM3\t30\t1\t2\nt:x\t?\t0\n",
		"GCVM3\t1\t1\nt:x\t?\n",
		"GCVM2\nt:x\t?\t0\n",
		"GCVM3\t1\t1\nt:x\t?\t-0\n",
		"GCVM3\t1\t1\nt:x\t?\t0.0\n",
		"GCVM3\t1\t1\nt:x\t?\t+1\n",
		"GCVM3\t1\t1\nt:x\t?\t010\n",
		"GCVM3\t1\t1\nt:x\t?\t-2001\n",
		"GCVM3\t1\t1\nt:x\t?\t2001\n",
		"GCVM3\t1\t1\nt:x\t?\t1\t-\n",
		"GCVM3\t1\t1\nt:x\t?\t1 \n",
		"GCVM3\t1\t1\nt:x\t?\t-\n",
		"GCVM3\t1\t1\nt:x\t?\thello\n"]:
		if not Wire.read_delivery(bad, bad.sha256_text()).is_empty():
			return false
	return Wire.read_delivery(CHANGE.replace("-61", "-62"), CHANGE.sha256_text()).is_empty()


func _check_context(rows: PackedStringArray) -> bool:
	var table := Wire.read_delivery(CONTEXT, CONTEXT.sha256_text())
	if not table.is_read_only() or table.size() != 11 or table.get("t:subdued") != -2:
		return false
	if Wire.CONTEXT_INSTRUCTIONS != ("Consider what just happened, the stakes, and the speaker's tone. " +
			"Is this a moment for emphasis? Answer only Yes or No."):
		return false
	for line in rows:
		var row := line.split("\t")
		if Wire.new().accent(_instructions(row), row[2], table) != ("" if row[3] == "-" else row[3]):
			print("Context projection mismatch: ", row[2])
			return false
	for bad in ["A\t+", "o:\t?", "x:door\t?", "p:a:b\t?", "o:first\t--", "p:other\t++",
			"t:x\t+++", "t:z\t-\np:a\t+", "p:x\t?\np:x\t+", "o:人\t?"]:
		var value := "GCVM2\n" + String(bad) + "\n"
		if not Wire.read_delivery(value, value.sha256_text()).is_empty():
			return false
	return Wire.read_delivery(CONTEXT.replace("alert", "alarm"), CONTEXT.sha256_text()).is_empty()


func _check_delivery(row: PackedStringArray) -> bool:
	var cues := Wire.read_delivery(DELIVERY, DELIVERY.sha256_text())
	if not cues.is_read_only() or cues.size() != 3 or cues.get("Quiet-2.0") != -1 or cues.get("Rest") != 0 or cues.get("quick") != 1:
		return false
	for cue in ["Rest", "quick", "Quick", "Quiet-2.0"]:
		var prompt := row[2].replace("Quiet-2.0", cue)
		var projected := row[3].replace("Quiet-2.0", cue)
		var suffix := LOUD if cue == "quick" else (SOFT if cue == "Quiet-2.0" else "")
		if Wire.new().accent(_instructions(row), prompt, cues) != projected + suffix:
			return false
		if Wire.new().accent("custom", prompt, cues) != "":
			return false
	for value in [
			"GCVM0\nA\t-\n", "GCVM1\n", "GCVM1\nA\t+", "GCVM1\nA\t+\nA\t-\n", "GCVM1\nB\t?\nA\t+\n",
			"GCVM1\n中文\t+\n", "GCVM1\n\t?\n", "GCVM1\nA\t1\n", "GCVM1\nA\t+\tcmd\n",
			"GCVM1\nA\t+\n\n", "GCVM1\nA\t+\r\n", "GCVM1\n../X\t-\n", "GCVM1\n" + "a".repeat(33) + "\t+\n"
	]:
		if not Wire.read_delivery(value, value.sha256_text()).is_empty():
			return false
	var rows := PackedStringArray(["GCVM1"])
	for i in 4096:
		rows.append("K%04d\t+" % i)
	var maximum := "\n".join(rows) + "\n"
	var oversized := maximum + "K4096\t?\n"
	return (Wire.read_delivery(maximum, maximum.sha256_text()).size() == 4096
			and Wire.read_delivery(oversized, oversized.sha256_text()).is_empty()
			and Wire.read_delivery(DELIVERY, DELIVERY.sha256_text().to_upper()).is_empty()
			and Wire.read_delivery(DELIVERY.replace("\t-", "\t+"), DELIVERY.sha256_text()).is_empty())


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


func _exercise(worker: Worker, rows: PackedStringArray, mode: String) -> bool:
	var accent := mode != "standard"
	var directed := mode in ["directed", "context", "change"]
	var table := CHANGE if mode == "change" else (CONTEXT if mode == "context" else DELIVERY)
	var path := ProjectSettings.globalize_path("res://" + mode)
	var pin := FileAccess.get_sha256(path.path_join("StoryWorker.exe"))
	if accent:
		var bad := Worker.new()
		var rejected := bad.start_accent(path, "0".repeat(64)) and not _ready_worker(bad) and bad.error == "checksum"
		bad.close()
		if not rejected:
			return false
	if worker.start_directed(path, pin, DELIVERY, "0".repeat(64)):
		return false
	if directed:
		if not worker.start_directed(path, pin, table, table.sha256_text()):
			return false
	elif not (worker.start_accent(path, pin) if accent else worker.start(path, pin)):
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
	var context := FileAccess.get_file_as_string("res://context.tsv").split("\n", false)
	var change := FileAccess.get_file_as_string("res://change.tsv").split("\n", false)
	if not _check_change(change) or not _check_context(context) or not _check_delivery(rows[0].split("\t")):
		return false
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
		for mode in ["accent", "standard", "directed", "context", "change"]:
			var worker := Worker.new()
			ok = _exercise(worker, change if mode == "change" else (context if mode == "context" else rows), mode)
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
