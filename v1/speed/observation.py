"""Allow repeated lexical checks to share validation within one standard Godot Ask."""


def install(files, gd, replace):
    reader = gd + "speech_reader.gd"
    live = gd.removesuffix("gamecue_reader/") + "gamecue_ai/live_commands.gd"
    # Keep the existing immutable path for large catalogs. For small
    # direct reads, copy rows only after a candidate reaches the ledger.
    # A subclass, custom ledger or nested callback must use ordinary reads.
    replace(files, reader, "frame.items.size() > 24 and frame.items.size() <= Live.MAX_ITEMS",
            "frame.items.size() > 0 and frame.items.size() <= Live.MAX_ITEMS")
    anchor = "\t\t_live._dialogue_read = frame"
    replace(files, reader, anchor, """		if frame.items.size() <= 24 and not _live._ledger._inside:
			# This stack frame alone owns the read. No retained input on return,
			# even if the script aborts. Every public call starts from scratch.
			var turn := Live.OneRead.new()
			turn.frame = frame
			_live._one_read = weakref(turn)
			var result := _answer(text,frame,tick,offered_verb,"")
			_live._one_read = null
			return result
""" + anchor)

    replace(files, live, "var _auto_reads := 0", """class OneRead:
	extends RefCounted
	var frame: Dictionary
	var view: Dictionary
	var copied := false


var _one_read: WeakRef
var _auto_reads := 0""")
    anchor = "\tvar view: Dictionary\n\tif not _dialogue_read.is_empty()"
    replace(files, live, anchor, """	var once: OneRead = _one_read.get_ref() if _one_read != null else null
	var view: Dictionary
	if not _dialogue_read.is_empty()""")
    anchor = "\t\tforms = _dialogue_read.forms\n\telse:\n\t\tview = _view(frame"
    replace(files, live, anchor, """		forms = _dialogue_read.forms
	elif once != null and is_same(frame,once.frame) and not once.view.is_empty():
		view = once.view
	else:
		view = _view(frame""")
    replace(files, live, "\t\tscan.scene = _scene\n\tvar choice", """		scan.scene = _scene
		if once != null and is_same(frame,once.frame):
			once.view = view
	var choice""")
    # Always mint a fresh ticket and check the verb and target. Even within
    # the same call, only the copied backing data of a view can be shared.
    anchor = "\t# Read-only records may be reused by a spatial index."
    replace(files, live, anchor, """	var once: OneRead = _one_read.get_ref() if _one_read != null else null
	if once != null and once.copied and is_same(view,once.view):
		_snapshot = view
		return _reply("preview", choice.reason, receipt)
""" + anchor)
    anchor = '\t_snapshot = view\n\treturn _reply("preview", choice.reason, receipt)'
    replace(files, live, anchor, """	if once != null and is_same(view,once.view):
		once.copied = true
""" + anchor)
