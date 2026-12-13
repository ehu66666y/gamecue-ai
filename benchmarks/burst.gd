extends SceneTree
## Scheduling probe for two known demo inputs. No evaluation corpus is loaded.
signal batch_finished

const Policy := preload("res://addons/gamecue_ai/frame_policy.gd")
const TESTS := ["serial", "shared", "unbound", "authored"]
const BUDGET_MS := 100
const WIDTH := 8
const TRIALS := 20
var client: Node
var pending := 0


func _initialize() -> void:
	_run.call_deferred()


func _submit(policy: RefCounted, request: Dictionary, row: Dictionary, start: int, frame: int) -> void:
	row.startFrame = Engine.get_process_frames() - frame
	row.startUs = Time.get_ticks_usec() - start
	var reply: Dictionary
	if policy == null:
		reply = await client.specialize(request, "fast", BUDGET_MS)
	else:
		reply = await policy.suggest(client, request, "fast", BUDGET_MS)
	row.endUs = Time.get_ticks_usec() - start
	row.endFrame = Engine.get_process_frames() - frame
	row.reply = reply
	pending -= 1
	if pending == 0:
		batch_finished.emit()


func _batch(test: String, trial: int, control: Dictionary, cue: Dictionary) -> void:
	var action := test in ["serial", "shared"]
	var policy: RefCounted = null if test == "serial" else Policy.new()
	if test == "authored":
		var phrases := {}
		for route in cue.routes:
			phrases[route.label] = route.id
		if not policy.bind_answers(cue, phrases):
			push_error("Cannot bind the demo questions.")
			quit(3)
			return
	var requests: Array[Dictionary] = []
	var rows: Array[Dictionary] = []
	pending = WIDTH if action else 1
	for slot in pending:
		var request := control.duplicate(true) if action else cue.duplicate(true)
		if action:
			request.revision = (trial - 1) * WIDTH * 2 + (WIDTH if test == "shared" else 0) + slot + 1
		requests.append(request)
		rows.append({"revision": request.get("revision")})

	# Align launches, then capture delivery inside each callback. Polling for the
	# last reply on process_frame would add another frame to the measured burst.
	await process_frame
	var frame := Engine.get_process_frames()
	var start := Time.get_ticks_usec()
	for slot in requests.size():
		if test == "shared":
			_submit(policy, requests[slot], rows[slot], start, frame)
		else:
			await _submit(policy, requests[slot], rows[slot], start, frame)
	if pending > 0:
		await batch_finished
	print("BURST " + JSON.stringify({"fpsCap": Engine.max_fps, "test": test, "trial": trial,
		"input": requests[0].input, "budgetMs": BUDGET_MS, "calls": rows}))


func _run() -> void:
	client = root.get_node("GameCueAI")
	var deadline := Time.get_ticks_msec() + 60000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < deadline:
		await process_frame
	if not client.has_specialists() or client.load_pack("res://ferry.en.json") != OK:
		quit(2)
		return
	var control: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://control.en.json"))
	control.input = "Walk toward the ferry"
	var cue: Dictionary = client.get_cue("ferry.ask")
	cue.input = "How much is the fare?"
	print("ENGINE " + Engine.get_version_info().string)
	for trial in TRIALS:
		# Rotate the first case to balance first-use and order effects.
		for offset in TESTS.size():
			await _batch(TESTS[(trial + offset) % TESTS.size()], trial + 1, control, cue)
	quit(0)
