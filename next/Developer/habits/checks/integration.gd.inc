extends RefCounted

const Direction = preload("res://gesture_direction.gd")
const Worker = preload("res://story_worker.gd")


func _reply(_instructions, prompt, count, _ms, _stop, id, accept) -> String:
	if count != 1 or not prompt.contains('"choices":["' + id + '"]'):
		return "invalid"
	return '{"choice":1}' if accept else '{"choice":0}'


func _test(worker, choices, p, scores, id, accept) -> bool:
	var limit := Time.get_ticks_msec() + 3000
	while not worker.ready and Time.get_ticks_msec() < limit:
		OS.delay_msec(1)
	if not worker.ready:
		return false
	var actor := Direction.new("stage", "save", "actor", choices, [])
	var frame := Direction.Frame.new("actor", "hall", p[2], p[3], p[4], 1, true, true)
	if actor.begin(worker, 0, frame, {}) != null or actor.status != "guarded" or not worker.ready:
		return false
	var ticket := actor.begin(worker, 5000, frame, scores)
	if ticket == null:
		return false
	for i in 500:
		if actor.status != "waiting":
			break
		actor.tick(ticket, 5000, frame, 0.8, 0.4, 0.1, 0.6, 0.7)
		OS.delay_msec(1)
	var ok: bool = actor.status == ("playing" if accept else "still") and actor.gesture == (id if accept else "")
	actor.interrupt()
	return ok


func run(choices, p, scores, id) -> bool:
	for accept in [false, true]:
		var worker := Worker.new()
		var ok := worker.start_provider(_reply.bind(id, accept)) and _test(worker, choices, p, scores, id, accept)
		worker.close()
		if not ok:
			return false
	return true
