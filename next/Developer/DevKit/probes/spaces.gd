extends SceneTree
const Glossary := preload("res://addons/gamecue_reader/speech_glossary.gd")


func _init() -> void:
	var checks := 0
	for term in ["\tbin","bin\n","a\tb","bin\u0085","\u0085bin","\u2029line","a\u2028b","\u00a0","\u3000","\u2003\u2002"]:
		var bad := Glossary.new()
		if bad.load_nouns([term]) or bad.count() != 0 or not bad.load_nouns(["test"]):
			push_error("invalid name accepted or poisoned retry")
			quit(1)
			return
		checks += 1
	var frame := {"items":[]}
	for space in ["\u00a0","\u1680","\u2005","\u200a","\u202f","\u205f","\u3000"]:
		var book := Glossary.new()
		if not book.load_nouns([space+"bin"+space+"key"+space,"bin key"]) or book.count()!=1 or \
				not book.missing("pick bin key", frame) or not book.missing("pick bin"+space+"key",frame) or \
				book.missing("pick bin keyboard",frame):
			push_error("spacing")
			quit(1)
			return
		checks += 1
	print("SPACING ",checks)
	quit()
