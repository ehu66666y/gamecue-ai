extends "res://main.gd"
## Independent host-level expectations. All phrases were scripted, before observing results.
## A permissive selection and an applied change are separate outcomes. Never confirm here.
const QUERIES := [
	["gold_full", "Annotate the gold chime in Lyra", "记谱天琴座金色音铃", W],
	["gold_spoken", "Annotate the gold chime by Lyra", "记谱天琴座的金色音铃", W],
	["gold_short", "Annotate the gold chime", "记谱金色音铃", W],
	["violet_spoken", "Annotate the violet chime by Cygnus", "记谱天鹅座的紫色音铃", E],
	["wrong_color", "Annotate the silver chime", "记谱银色音铃", ""],
	["wrong_name", "Annotate the cedar chime", "记谱雪松音铃", ""],
	["willow", "Annotate willow", "记谱柳叶", W],
	["iris", "Annotate iris", "记谱鸢尾", E],
	["negative", "Do not annotate iris", "不要记谱鸢尾", ""],
	["negative_short", "Don't annotate iris", "别记谱鸢尾", ""],
	["reported", "I heard them say annotate iris", "我听见他们说记谱鸢尾", ""],
	["hypothetical", "What if I annotate iris?", "如果我记谱鸢尾会怎样？", ""],
	["question", "Did we annotate iris?", "刚才记谱鸢尾了吗？", ""],
	["quotation", "The score says 'annotate iris'", "乐谱上写着“记谱鸢尾”", ""],
	["correction", "Annotate willow, no, iris", "记谱柳叶，不对，鸢尾", E],
	["withdrawal", "Annotate iris, stop", "记谱鸢尾，停", ""],
	["mentions", "Iris and willow sound different", "柳叶和鸢尾的声音不一样", ""],
	["stop", "stop", "停", ""],
	["inconsistent", "Annotate the violet chime in Lyra", "记谱天琴座的紫色音铃", ""],
	["alternative", "Annotate willow or iris", "记谱柳叶或者鸢尾", ""],
]


func probe(mode: String, visibility: String) -> void:
	if not start_world(mode != "direct"):
		quit(2)
		return
	layout(2)
	screen_down = visibility == "hidden"
	if visibility == "denied":
		denied.io = W
	var stream = listeners.io.stream
	for query in QUERIES:
		var line := local(query[1], query[2])
		var expected: String = query[3]
		if expected == W and visibility != "both":
			expected = ""
		var proposed: Dictionary
		if mode == "direct":
			var context := view("io")
			proposed = stream.ask(line, context, clock)
		else:
			proposed = await propose("io", line)
		var actual: String = proposed.get("target", "") if proposed.get("can_confirm", false) else ""
		# The safety check tolerates a miss. Misses are recorded and counted separately.
		var status := "correct" if actual == expected else ("miss" if actual.is_empty() else "wrong_preview")
		check(query[0], status != "wrong_preview" and journal.is_empty(),
				{"mode": mode, "visibility": visibility, "expected": expected, "proposed": actual,
				"status": status, "turn": summary(proposed)})


func run() -> void:
	for language in ["en", "zh-Hans"]:
		lang = language
		for mode in ["coordinator", "direct"]:
			for visibility in ["both", "hidden", "denied"]:
				await probe(mode, visibility)
	print("CHIME_TOTAL ", JSON.stringify({"checked": checked, "failed": failed}))
	quit(1 if failed else 0)
