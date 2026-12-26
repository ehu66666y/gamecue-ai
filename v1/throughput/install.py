"""Share a checked observation within a draft or its live topic, never a decision."""
from pathlib import Path


def snippet(name):
    return Path(__file__).with_name(name + ".gd.inc").read_text("utf8").rstrip()


def install(files: dict[str, bytes], cs: str, gd: str, replace):
    ai = gd.removesuffix("gamecue_reader/") + "gamecue_ai/"
    live = ai + "live_commands.gd"
    port = gd + "dialogue_port.gd"

    def before(path, marker, addition):
        replace(files, path, marker, addition + "\n\n\n" + marker)

    before(live, "# One synchronous submit, after a second observation.",
           snippet("observation") + "\n\n\n" + snippet("catalog"))
    replace(files, live, """		_dialogue_read = EMPTY
		if source.is_empty() or _in_callback:
			return
		var scene := _scene""", """		_dialogue_read = EMPTY
		var previous := _previous_observation
		_previous_observation = null
		if source.is_empty() or _in_callback:
			return
		if previous != null:
			var verified := _equivalent(source, previous)
			if not verified.is_empty():
				_dialogue_read = verified
				return
		var scene := _scene""")
    before(port, "func begin(tick: int) -> Draft:", snippet("draft"))
    replace(files, port, """	_commands.stop()
	_draft = null
	_initial = {}
	_initial = _snapshot()""", """	_commands.stop()
	var previous := _draft_observation if _draft_observation != null else _topic_observation
	_draft_observation = null
	_draft = null
	_initial = {}
	_initial = _start_read(previous)""")
    replace(files, port, """	_stopped = true
	_draft = null""", """	_stopped = true
	_draft_observation = null
	_draft = null""")
    replace(files, port, """	var next := _finish_input(handle,text,tick)
	_reading = {}""", """	var next := _finish_input(handle,text,tick)
	_draft_observation = null
	_reading = {}""")
    replace(files, port, """	if owned:
		live._dialogue_read = _reading""", """	if owned:
		live._previous_observation = _draft_observation
		live._dialogue_read = _reading""")

    replace(files, live, """		known = known and not indexed
		for item: Dictionary in rows:""", """		known = known and not indexed
		var reused: bool = indexed and not _spellings.is_empty() and _spellings.actor == view.actor and \\
				_ledger != null and _spellings.epoch == _ledger._epoch and _spellings.labels.size() == rows.size()
		var position := 0
		for item: Dictionary in rows:""")
    replace(files, live, """			if indexed and (not words.has(item.label) or not words.has_all(item.names)):
				indexed = false""", """			if reused:
				if _spellings.labels[position] != item.label or _spellings.aliases[position] != item.names:
					reused = false
				position += 1""")
    replace(files, live, """				"forms":_public_forms if indexed else EMPTY}
		_dialogue_read.make_read_only()""", """				"words":words, "forms":EMPTY}
		if indexed:
			if not reused:
				_spellings = copy
			_dialogue_read.forms = _spellings
		elif not _spellings.is_empty():
			_spellings = EMPTY
		_dialogue_read.make_read_only()""")
    for assignment in ("_known_words", "_scene"):
        marker = f"var {assignment}: Dictionary = EMPTY:\n\tset(source):"
        replace(files, live, marker, marker + "\n\t\t_spellings = EMPTY")
    lang = ai + "command_language.gd"
    marker = "static func _scan_public(text: String, items: Array, hits: Dictionary, forms: Dictionary) -> bool:"
    before(lang, marker, snippet("scan"))
    replace(files, lang, marker, marker + """
	if forms.has("terms"):
		_scan_spellings(text, items, hits, forms)
		return true""")
    replace(files, live,
            "_language._parse_catalog(normalized,frame.items,offered_verb,scope,scan,_scene,_known_words,forms)",
            "_language._parse_validated(normalized,frame.items,offered_verb,scope,scan,_scene,_known_words,forms,view.items)")
    entry = """func _parse_catalog(text: String, items: Array, offered_verb: String,
		scope: Variant, scan: Variant, scene: Dictionary, words: Dictionary, forms: Dictionary) -> Dictionary:"""
    replace(files, lang, entry, entry + """
	return _parse_validated(text,items,offered_verb,scope,scan,scene,words,forms,{})


# The by-ID map belongs to the immutable frame validated for this exact
# call. Every hit has already been collected, including homonyms. Only
# direct lookups for one unique ID can replace a scan over unrelated rows.
func _parse_validated(text: String, items: Array, offered_verb: String, scope: Variant,
		scan: Variant, scene: Dictionary, words: Dictionary, forms: Dictionary, by_id: Dictionary) -> Dictionary:""")
    marker = """	if ordinal == 0 and (names.size() == 1 or (names.size() == 2 and pick == "last")) and pick != "exclude" \\"""
    replace(files, lang, marker, """	# A unique named target with no exclusions would skip every
	# other row in both _bind and the ranking loop below.
	if not by_id.is_empty() and pick != "exclude" and names.size() == 1 and names[0].ids.size() == 1:
		for id: String in names[0].ids:
			if by_id.has(id):
				items = [by_id[id]]\n""" + marker)
    reader = gd + "speech_reader.gd"
    replace(files, reader, "return _glossary._missing(text, frame, null, _live._known_words, sample.forms)",
            "return _glossary._missing(text, frame, sample.forms.terms)")
    replace(files, reader, """	var index := _active_terms(frame)
	if index.is_empty():
		return _intent_partial_name(hit,frame,words)""", """	var index := _active_terms(frame)
	var active := _live._dialogue_read
	var indexed: bool = index.is_empty() and not active.is_empty() and is_same(active.frame,frame) and not active.forms.is_empty()
	if index.is_empty() and not indexed:
		return _intent_partial_name(hit,frame,words)""")
    replace(files, reader, """		if not index.visible.has(label):
			return _intent_partial_name(hit,frame,words)""", """		if indexed:
			var terms: Dictionary = active.forms.terms
			if not terms.has(label):
				return _intent_partial_name(hit,frame,words)
			var entries: Array = terms[label]
			for i in range(2,entries.size(),2):
				var peer: Dictionary = frame.items[entries[i]]
				if peer.id != id and _intent_categories(peer,token,words).has(label):
					return true
			continue
		if not index.visible.has(label):
			return _intent_partial_name(hit,frame,words)""")

    replace(files, port, "func _forget() -> void:", "func _forget() -> void:\n\t_topic_observation = null")
    replace(files, port, """	var frame := _snapshot()
	_busy = false""", """	var frame := _start_read(null)
	var capture := _draft_observation
	_draft_observation = null
	_busy = false""")
    replace(files, port, """			_topic = frame
			_expires""", """			_topic = frame
			_topic_observation = capture
			_expires""")
    replace(files, port, """		_topic = frame
		_verb = next.verb""", """		_topic = frame
		_topic_observation = _draft_observation
		_verb = next.verb""")
    replace(files, port, """	if owned:
		live._dialogue_read = Reader.Live.EMPTY
	_subject = ""
	if _stopped or _epoch != _world():
		return Command.UNAVAILABLE""", """	_subject = ""
	if _stopped or _epoch != _world():
		if owned:
			live._dialogue_read = Reader.Live.EMPTY
		return Command.UNAVAILABLE""")
    replace(files, port, """	if _remaining <= 0:
		_forget()""", """	if owned:
		live._dialogue_read = Reader.Live.EMPTY
	if _remaining <= 0:
		_forget()""")
