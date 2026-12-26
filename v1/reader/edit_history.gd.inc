# IDs only, scoped to the current actor, frame, vocabulary and original deadline.
var _trail: Array[Array] = []
var _followups := 2
const _EDIT_WORDS := {
	# EDIT_WORDS
}


## Revokes outstanding work, including an input in flight.
func configure_edits(limit: int) -> bool:
	stop()
	if _busy or limit < 2 or limit > 16:
		return false
	_followups = limit
	return true


func revisit_previous(tick: int) -> Dictionary:
	return ask("restore my previous choice", tick)


func revisit_first(tick: int) -> Dictionary:
	return ask("restore my original choice", tick)


func _read_edit(text: String, tick: int, prior: String) -> Dictionary:
	var edit := ""
	if text.length() <= 96:
		var clean := text.strip_edges()
		while clean.ends_with(".") or clean.ends_with("!") or clean.ends_with("。") or clean.ends_with("！"):
			clean = clean.left(-1)
		edit = _EDIT_WORDS.get(clean.strip_edges().to_lower(), "")
	if edit == "":
		return _commands._reply(text, tick, prior, _subject if prior != "" else "")
	var cancel := edit == "cancel"
	if cancel or prior == "" or _subject == "" or _trail.size() < 2:
		var view := {"route": "cancel" if cancel else "clarify",
				"reason": "withdraw_edit" if cancel else "no_previous_choice", "verb": "", "target": ""}
		view.make_read_only()
		return view
	var index := 0 if edit == "first" else _trail.size() - 2
	var back := _trail[index]
	_trail.resize(index + 1)
	return _commands._reply(text, tick, back[0], "", back[1])


func _remember(choice: Dictionary) -> void:
	var entry := [choice.verb, choice.target]
	if _trail.is_empty() or _trail.back() != entry:
		_trail.append(entry)
