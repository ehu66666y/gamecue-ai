extends SceneTree
# Run in a disposable Godot project containing the installed reader and
# the original command_language.gd copied to res://lexical_before.gd.
const Original := preload("res://lexical_before.gd")
const Candidate := preload("res://addons/gamecue_ai/command_language.gd")
const V := Original.VERB
const N := Original.NOUN
const A := Original.ADDRESS
const FRAGMENTS := [
	V, N, V + " " + N, "please " + V + " the " + N,
	V + " the " + N + " or the " + N, N + " and " + N,
	"don't " + V, "did you " + V + " it", "she said", "not now",
	"cancel that", "wait", "no", "instead", "i mean",
	"他让我", "别" + V, "不要了", "等一下", "取消", "算了",
	"改成" + N, "还是" + V + N, N + "说", A + "请" + V + N,
	N + "和" + N, V + "完再" + V, "刚才说的", "  ", "🪶"
]
const SEPARATORS := [",", ". ", "!", "?", ";", "…", "—", ",, "]
var tested := 0
var failed := false

func compare(line: String, offered: bool) -> void:
	var v := line.count(V)
	var n := line.count(N)
	var old := Original.candidates(line)
	var fresh := Candidate.candidates(line)
	var prior := Original._policy(line,old,v>0,n>0,v>1,n>1,offered)
	var current := Candidate._policy(line,fresh,v>0,n>0,v>1,n>1,offered)
	tested += 1
	if prior != current or old != fresh:
		if not failed:
			push_error("Clause differential mismatch %d: %s / %s" % [tested,prior,current])
		failed = true

func _init() -> void:
	for a: String in FRAGMENTS:
		for b: String in FRAGMENTS:
			var pair := a + ", " + b
			compare(pair,false)
			compare(pair,true)
			for end: String in ["wait","cancel that","等一下","取消"]:
				compare(pair+"; "+end,false)
	var random := RandomNumberGenerator.new()
	random.seed = 143691
	for size in range(2,9):
		for i in 800:
			var text := ""
			for j in size:
				if j != 0:
					text += SEPARATORS[random.randi() % SEPARATORS.size()]
				text += FRAGMENTS[random.randi() % FRAGMENTS.size()]
			compare(text, i % 2 != 0)
	print("CLAUSE_DIFFERENTIAL ",tested, " failed=", failed)
	quit(1 if failed else 0)
