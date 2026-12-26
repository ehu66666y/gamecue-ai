const ACCENT_INSTRUCTIONS := "@INSTRUCTIONS@"


const CONTEXT_INSTRUCTIONS := "@CONTEXT@"


# Match the newest same-scene and same-plot observations in the C# projection.
static func _delivery_direction(p: Dictionary, cues: Dictionary, observed: PackedStringArray) -> int:
	var voice: int = cues.get("t:" + p.tone, 0)
	var plot: int = cues.get("p:" + p.plot, 0)
	var nearest := 5
	var witness := 0
	var conflict := false
	for e in p.recent:
		if e.kind != "observed" or e.scene != p.scene or e.plot != p.plot or e.age_s > nearest:
			continue
		if e.age_s < nearest:
			observed.clear()
			nearest = e.age_s
			witness = 0
			conflict = false
		if observed.has(e.id):
			continue
		observed.append(e.id)
		var signal_value: int = cues.get("o:" + e.id, 0)
		if signal_value != 0:
			if witness != 0 and signal_value != witness:
				conflict = true
			witness = signal_value
	if conflict or witness * plot < 0:
		return -1
	if witness != 0:
		return witness
	if voice > 0 or voice == -2:
		return voice
	return voice if plot == 0 else plot


# Called on a fresh parser for one request. Only the original wire can admit input.
func accent(instructions: String, prompt: String, delivery: Dictionary = {}) -> String:
	if not permitted(instructions, prompt, 1):
		return ""
	var p := _read(prompt)
	if p.is_empty():
		return ""
	var gesture: String = p.choices[0]
	var parts := PackedStringArray()
	if not p.traits.is_empty():
		parts.append("Actor: " + ", ".join(p.traits) + ".")
	var history := PackedStringArray()
	var observations := PackedStringArray()
	var context := delivery.has(":")
	for e in p.recent:
		if e.kind == "observed":
			if not context:
				observations.append(e.id)
		else:
			history.append("%s %s %ds ago" % [e.kind, e.id, e.age_s])
	if not history.is_empty():
		parts.append("Recent: " + ", ".join(history) + ".")
	for h in p.habits:
		if h.id == gesture and h.count > 0:
			parts.append("Repeated %s %d times." % [gesture, h.count])
	if p.has(WEEKS) and p[WEEKS][gesture] > 0:
		parts.append("Habit: %d." % p[WEEKS][gesture])
	parts.append("Gesture: %s. Scene: %s. %s." % [gesture, p.scene, p.plot])
	var projected := _delivery_direction(p, delivery, observations) if context else 0
	if not observations.is_empty():
		parts.append(", ".join(observations) + ".")
	parts.append("Speaking: %s. Tone: %s." % [p.beat, p.tone])
	var direction: int = delivery.get(p.tone, 0)
	if projected != 0:
		parts.append("This moment calls for a clear, emphatic delivery." if projected > 0 else "The speaker needs quiet restraint here, without emphasis.")
	elif not context and direction != 0:
		parts.append("The speaker sounds emphatic and lively." if direction > 0 else "The speaker sounds subdued and gentle.")
	# Markers cannot contain literal whitespace. Normalize after joining.
	return " ".join(" ".join(parts).replace("_", " ").split(" ", false))
