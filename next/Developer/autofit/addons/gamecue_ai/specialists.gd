extends RefCounted
## A frozen encoder is shared by independent task heads. All math runs on a bundle worker.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
var tasks := {}
var environment := ""
var encoder: Callable


func load_profile(data: Variant, digests: Array) -> bool:
	if not data is Dictionary or data.get("version") != 1 or data.get("models") != digests:
		return false
	if not Rules.valid_id(data.get("environment"), 64) or not data.get("tasks") is Dictionary:
		return false
	if data.tasks.size() < 1 or data.tasks.size() > 32 or digests.size() < 1 or digests.size() > 5:
		return false
	for hash_value in digests:
		if not hash_value is String or hash_value.length() != 64 or not hash_value.is_valid_hex_number(false) or digests.count(hash_value) != 1:
			return false
	for id in data.tasks:
		var task: Variant = data.tasks[id]
		if not Rules.valid_id(id, 64) or not task is Dictionary or task.get("kind") not in ["control", "answer"]:
			return false
		if not task.get("labels") is Array or task.labels.size() < 2 or task.labels.size() > 9:
			return false
		# A two-option control has one calibrated direct head, no competing target.
		var binary: bool = task.labels.size() == 2
		if binary and (task.kind != "control" or digests.size() != 1):
			return false
		for label in task.labels:
			if not Rules.valid_id(label, 64) or task.labels.count(label) != 1:
				return false
		if not task.get("heads") is Array or task.heads.size() != digests.size() or not task.get("plans") is Dictionary:
			return false
		for model in task.heads:
			if not model is Dictionary or not _valid(model.get("direct"), task.labels.size()):
				return false
			if binary:
				if model.size() != 1:
					return false
				continue
			var n: int = model.direct.weights[0].size()
			if not _valid(model.get("gate"), 2, n) or not _valid(model.get("target"), task.labels.size() - 1, n):
				return false
		for plan in task.plans.values():
			if not plan is Dictionary or not plan.get("order") is String or plan.order.length() != digests.size():
				return false
			if not plan.get("margins") is Array or plan.margins.size() != digests.size() or not plan.get("costUs") is Array or plan.costUs.size() != digests.size():
				return false
			for i in digests.size():
				if not plan.order.contains(str(i)) or not _positive(plan.margins[i]) or not _positive(plan.costUs[i]):
					return false
			if not plan.get("binding") is Dictionary or plan.get("policy") not in ["direct", "confirm", "recover", "both"]:
				return false
			if binary and (plan.policy != "direct" or not _binary_options(plan.binding, task.labels)):
				return false
			if not plan.get("block") is Array or plan.block.size() > 64 or not _positive(plan.get("eligible")) or plan.eligible > digests.size():
				return false
			for phrase in plan.block:
				if not Rules.plain(phrase, 48):
					return false
	tasks = data.tasks
	environment = data.environment
	return true


static func _binary_options(binding: Dictionary, labels: Array) -> bool:
	var options: Variant = binding.get("options")
	if not options is Array or options.size() != 2:
		return false
	var missing := labels.duplicate()
	for item in options:
		if not item is Dictionary or not missing.has(item.get("id")):
			return false
		if item.id == labels[0] and item.get("action") not in ["idle", "stop"]:
			return false
		missing.erase(item.id)
	return missing.is_empty()


static func _positive(x: Variant) -> bool:
	return (x is int or x is float) and is_finite(x) and x > 0


static func _valid(head: Variant, count: int, width := 0) -> bool:
	if not head is Dictionary:
		return false
	for name in ["weights", "scale", "bias"]:
		if not head.get(name) is Array or head[name].size() != count:
			return false
	for i in count:
		if not head.weights[i] is Array or not _positive(head.scale[i]) or not (head.bias[i] is float or head.bias[i] is int) or not is_finite(head.bias[i]):
			return false
		if width == 0:
			width = head.weights[i].size()
		if width < 1 or width > 2048 or width != head.weights[i].size():
			return false
		for w in head.weights[i]:
			if not (w is float or w is int) or w < -127 or w > 127 or int(w) != w:
				return false
	return true


func accepts(request: Dictionary, kind: String) -> bool:
	var task: Dictionary = tasks.get(request.id, {})
	if task.get("kind") != kind or not task.plans.has(request.get("language", "")):
		return false
	var binding: Dictionary = task.plans[request.language].binding
	if kind == "control":
		if request.fallback != task.labels[0] or request.actorId != binding.get("actorId") or request.get("haltOn", []) != binding.get("haltOn"):
			return false
		return request.options == binding.get("options")
	return request.get("routes") == binding.get("routes") and request.fallback == binding.get("fallback")


func blocked(request: Dictionary) -> bool:
	for phrase in tasks[request.id].plans[request.language].block:
		if request.input.findn(phrase) >= 0:
			return true
	return false


func minimum_us(request: Dictionary, mode: String) -> int:
	var plan: Dictionary = tasks[request.id].plans[request.language]
	if mode in ["fast", "auto"]:
		return int(plan.costUs[int(plan.order[0])])
	return int(plan.costUs.max())


static func _top(head: Dictionary, x: Array) -> Array:
	var best := -INF
	var second := -INF
	var winner := 0
	for i in head.weights.size():
		var w: Array = head.weights[i]
		var value := 0.0
		for j in x.size():
			value += w[j] * x[j]
		value = value * head.scale[i] + head.bias[i]
		if value > best:
			second = best
			best = value
			winner = i
		elif value > second:
			second = value
	return [winner, best - second]


static func _majority(votes: Array, default_id: String) -> String:
	for vote in votes:
		if votes.count(vote) * 2 > votes.size():
			return vote
	return default_id


func _batch(text: String, order: String, expiry: int, stopped: Callable) -> Array:
	var result: Variant
	if encoder.is_valid():
		var slots := PackedInt32Array()
		for digit in order:
			slots.append(int(digit))
		result = encoder.call(text, slots, expiry)
	elif encoder.is_null() and ClassDB.class_exists("GameCueNative"):
		var raw: String
		if ClassDB.class_call_static("GameCueNative", "dispatch", "panel_deadline") == "1":
			var left := expiry - Time.get_ticks_usec()
			if left <= 0:
				return []
			raw = ClassDB.class_call_static("GameCueNative", "dispatch", "panel", text, order, str(left))
		else:
			raw = ClassDB.class_call_static("GameCueNative", "dispatch", "panel", text, order)
		if raw.is_empty() or stopped.call() or Time.get_ticks_usec() >= expiry:
			return []
		result = JSON.parse_string(raw)
	if stopped.call() or Time.get_ticks_usec() >= expiry or not result is Array or result.size() != order.length():
		return []
	result = result.duplicate(true)
	for row in result:
		if not row is Array or row.size() > 2048:
			return []
		var norm := 0.0
		for v in row:
			if not (v is int or v is float):
				return []
			norm += v * v
		if not is_finite(norm) or norm <= 0:
			return []
		norm = sqrt(norm)
		for j in row.size():
			row[j] /= norm
	return result


func infer(job: Dictionary, deliver: Callable, stopped: Callable) -> void:
	var start := Time.get_ticks_usec()
	var answer := _predict(job, stopped)
	if stopped.call():
		return
	answer.workerUs = Time.get_ticks_usec() - start
	deliver.call(answer)


func _predict(job: Dictionary, stopped: Callable) -> Dictionary:
	var task: Dictionary = tasks[job.id]
	# A second vote from the same head would not be an independent review.
	if task.labels.size() == 2 and job.mode == "review":
		return {"reason": "reviewUnavailable"}
	var plan: Dictionary = task.plans[job.language]
	var order: String = plan.order
	if job.mode == "auto":
		order = order.substr(0, int(plan.eligible))
	var fallback: String = task.labels[0]
	var first := order.substr(0, 1)
	var expiry := int(job.expiresUs)
	var batch := order if job.mode in ["parallel", "review"] else first
	var vectors := []
	var votes := []
	var checks := []
	var lead := fallback
	var review: bool = job.mode == "review"
	while not batch.is_empty():
		# A host encoder may return well after cancellation. Never start another
		# batch for that request, even when the original budget has time left.
		if stopped.call():
			return {}
		var cost := 0
		for digit in batch:
			cost = maxi(cost, int(plan.costUs[int(digit)]))
		if Time.get_ticks_usec() + cost >= expiry:
			return {"reason": "budget", "votes": votes, "checks": checks}
		var rows := _batch(job.input, batch, expiry, stopped)
		if rows.is_empty():
			return {"reason": "timeout" if Time.get_ticks_usec() >= expiry else "backendError"}
		var active := batch
		batch = ""
		for j in rows.size():
			if stopped.call() or Time.get_ticks_usec() >= expiry:
				return {"reason": "timeout"}
			var index := int(active[j])
			var head: Dictionary = task.heads[index]
			if rows[j].size() != head.direct.weights[0].size():
				return {"reason": "backendError"}
			var pair := _top(head.direct, rows[j])
			var cutoff := float(plan.margins[index])
			vectors.append(rows[j])
			votes.append(task.labels[pair[0]] if pair[1] >= cutoff else fallback)
			if job.mode == "auto" and votes.size() == 1 and pair[1] < maxf(1.25, cutoff * 2):
				lead = task.labels[pair[0]] if pair[1] >= 0.1 else fallback
				var needed := "recover" if votes[0] == fallback else "confirm"
				if lead != fallback and plan.policy in ["both", needed]:
					review = true
					batch = order.substr(1)
	if review:
		for j in vectors.size():
			if stopped.call() or Time.get_ticks_usec() >= expiry:
				return {"reason": "timeout"}
			var index := int(order[j])
			var model: Dictionary = task.heads[index]
			var gate := _top(model.gate, vectors[j])
			var target := _top(model.target, vectors[j])
			var certain: bool = gate[0] == 1 and minf(gate[1], target[1]) >= 0.1
			checks.append(task.labels[target[0] + 1] if certain else fallback)
	var chosen := _majority(votes, fallback)
	if review:
		var checked := _majority(checks, fallback)
		# No new target may appear only in the second pass.
		if job.mode == "auto":
			chosen = lead if checks[0] == lead and checked == lead else fallback
		elif votes[0] == checks[0] and votes[0] != fallback and checks.count(votes[0]) * 2 >= checks.size():
			chosen = votes[0]
		else:
			chosen = checked if checked in votes else fallback
	return {"reason": "ok" if chosen != fallback else "lowConfidence", "choice": chosen,
		"votes": votes, "checks": checks, "reviewed": review, "environment": environment}
