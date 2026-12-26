extends SceneTree

const PAIRS := [
	TABLES
]


func _init() -> void:
	var trials := 0
	for pair: Array in PAIRS:
		var expected: RefCounted = pair[0].new()
		var actual: RefCounted = pair[1].new()
		var inputs := PackedStringArray(["", "🔎 turn left, now?", "这个先放着，我想改一下。"])
		for width in [1, 2, 3, 4, 10, 20, 28, 29, 30, 31, 32, 33, 63, 64, 65, 66, 67, 159, 160, 161]:
			for token: String in ["?", "不", "a ", "\ue000", "\ue001", "我说", "\ue002", "!", "x?"]:
				inputs.append(token.repeat(width))
		# Walk each head's own vocabulary, including non-ASCII keys.
		# Repetition exercises overwrite order and the sorted duplicate filter.
		var last := "go"
		for word: Variant in expected._lex:
			var token: String = String.chr(word) if word is int else word
			inputs.append(last+" "+token+" \ue000\ue001 "+token+"? "+last)
			last = token
		for text: String in inputs:
			for phase in [-1, 0, 1, 2, 3]:
				for shared in [false, true]:
					var before: PackedFloat64Array = expected.scores(text,phase,shared)
					var after: PackedFloat64Array = actual.scores(text,phase,shared)
					if before.to_byte_array() != after.to_byte_array():
						push_error("Score drift in %s at %s" % [pair[0].resource_path,trials])
						quit(1)
						return
					trials += 1
	print("SCORE_PARITY ",trials)
	quit()
