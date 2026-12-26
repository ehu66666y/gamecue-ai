const ACCENT_INSTRUCTIONS := "@INSTRUCTIONS@"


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
	for e in p.recent:
		if e.kind == "observed":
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
	if not observations.is_empty():
		parts.append(", ".join(observations) + ".")
	parts.append("Speaking: %s. Tone: %s." % [p.beat, p.tone])
	var direction: int = delivery.get(p.tone, 0)
	if direction != 0:
		parts.append("The speaker sounds emphatic and lively." if direction > 0 else "The speaker sounds subdued and gentle.")
	# Markers cannot contain literal whitespace. Normalize after joining.
	return " ".join(" ".join(parts).replace("_", " ").split(" ", false))
