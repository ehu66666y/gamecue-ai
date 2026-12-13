extends RefCounted
## Authored market geometry and reproducible non-verbal weather inputs.
const Crowd := preload("res://addons/gamecue_ai/crowd.gd")
const MODES := ["shared", "independent", "staggered"]


static func spawn(count: int, seed_index := 0) -> Crowd:
	var sim := Crowd.new()
	var starts := PackedVector2Array()
	var columns := mini(count, ceili(sqrt(count * 4.0)))
	var rows := ceili(count / float(columns))
	for i in count:
		var col := i % columns
		var row := floori(i / float(columns))
		var jitter := Vector2((i * 13 + seed_index * 11) % 15 - 7, (i * 7 + seed_index * 5) % 13 - 6)
		starts.append(Vector2(42 + (col + 0.5) * 916 / columns, 251 + (row + 0.5) * 255 / rows) + jitter)
	if not sim.setup(starts):
		return null
	return sim


static func phases(mode: String, count: int) -> int:
	return mini(4, count) if mode == "staggered" else 1


static func rain(sim: Crowd, mode: String, phase: int, sequence := 1) -> Array:
	var when := sim.tick + 1
	if mode == "shared":
		return [Crowd.Cue.new(sequence, Crowd.Stimulus.RAIN, Vector2(500, 380), 1.0, 760, when)]
	var batch := []
	var stride := phases(mode, sim.actors.size())
	for i in range(phase, sim.actors.size(), stride):
		var pos := sim.actors[i].pos + Vector2(i % 7 - 3, 4)
		batch.append(Crowd.Cue.new(sequence + i, Crowd.Stimulus.RAIN, pos, 0.75 + i % 21 * 0.01, 36, when, 8, i))
	return batch


static func bell(sim: Crowd, sequence: int, pos: Vector2) -> Crowd.Cue:
	return Crowd.Cue.new(sequence, Crowd.Stimulus.CHIME, pos, 0.83, 690, sim.tick + 1)
