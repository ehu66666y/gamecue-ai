extends SceneTree

const Habits = preload("res://gesture_habits.gd")
const Advisor = preload("res://story_advisor.gd")


static func items(raw: String) -> Array:
	return [] if raw.is_empty() else Array(raw.split(","))


func _initialize() -> void:
	var models := {}
	var integration = load("res://integration.gd").new() if FileAccess.file_exists("res://integration.gd") else null
	for line in FileAccess.get_file_as_string("res://rows.tsv").split("\n", false):
		var p := line.split("\t")
		var key := p[0] + "/" + p[1]
		if not models.has(key):
			var catalog := items(p[1])
			var text := FileAccess.get_file_as_string("res://" + p[0] + ".gch")
			models[key] = Habits.new(text, catalog)
			if not catalog.is_empty():
				catalog[0] = "mutated"
		var model = models[key]
		var scores: Dictionary = model.scores(p[2], p[3], p[4], items(p[5]), items(p[6]), p[7], items(p[8]))
		if scores.size() > 1 or not model.is_ready() and not scores.is_empty():
			quit(2)
			return
		var result := "still|0"
		for id in scores:
			if not scores[id] is int or scores[id] < 1 or scores[id] > 1000 or id not in items(p[1]):
				quit(3)
				return
			var advice := Advisor.new("stage", "save", "actor", [id])
			if not advice.update(0, "hall", p[2], p[3], p[4]):
				quit(4)
				return
			var ticket := advice.request(0)
			if ticket == null or advice.resolve(ticket, 1, '{"choice":0}', true) != "" or advice.report(ticket, 2, true):
				quit(5)
				return
			if integration != null:
				if not integration.run(items(p[1]), p, scores, id):
					quit(6)
					return
				integration = null
				print("DIRECTION_OK")
			result = id + "|" + str(scores[id])
		print("H|", int(model.is_ready()), "|", result)
	quit(0)
