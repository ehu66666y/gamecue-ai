"""Keep dialogue windows, command views and shared world reservations in sync."""
from pathlib import Path


def source(name):
    return Path(__file__).with_name(name).read_text(encoding="utf-8").rstrip()


def install(files, cs, gd, replace):
    world = cs + "InteractionSession.cs"
    live = cs + "LiveCommands.cs"
    port = cs + "CommandPort.cs"
    dialogue = cs + "DialoguePort.cs"
    replace(files, world, "public long Expires { get; }", """public long Expires { get; private set; }

        // A dialogue may have less time left than a newly issued ticket.
        // Shrink the actual reservation, including time spent executing it.
        internal bool LimitPreview(long until)
        {
            if (State != "preview" || until <= Tick) return false;
            Expires = Math.Min(Expires, until);
            return true;
        }""")
    replace(files, world, "        private bool inside;",
            "        private bool inside;\n\n" + source("lifetime.cs.inc"))
    replace(files, world, "finally { inside = false; }", "finally { LeaveCallback(); }")
    replace(files, world, 'observed ? "verified" : "unverified");\n                inside = false;',
            'observed ? "verified" : "unverified");\n                LeaveCallback();')
    for state, failure in (("preview", "blocked"), ("running", "failed")):
        guard = f'!Allowed(item, check, "{failure}")'
        replace(files, world, guard, guard + f' || item.State != "{state}"')
    replace(files, live, "        bool inCallback, revoked;",
            "        bool inCallback, revoked;\n\n" + source("active.cs.inc"))
    replace(files, live, "if (receipt != null) ledger.Cancel(receipt);",
            "if (receipt != null) ledger.ReleaseOwned(receipt);")
    replace(files, live, "                ledger.Cancel(receipt);", "                ledger.ReleaseOwned(receipt);")
    replace(files, port, """        public View Pending { get; private set; }
        public bool Running { get; private set; }""",
            """        public View Pending { get => reader.Owns(receipt) ? pending : null; private set => pending = value; }
        public bool Running { get => running && reader.Owns(receipt); private set => running = value; }
        View pending;
        bool running;""")
    replace(files, dialogue, "tick < 0 || tick < last", "!reader.CanEnterDialogue(tick) || tick < last")
    replace(files, dialogue, "                    topic = reading;", """                    if (!reader.LimitPreview(expires))
                    {
                        keep = false;
                        return new CommandPort.View(null);
                    }
                    topic = reading;""")

    core = gd.rsplit("/", 2)[0] + "/gamecue_ai/"
    world = core + "interaction.gd"
    live = core + "live_commands.gd"
    port = gd + "command_port.gd"
    dialogue = gd + "dialogue_port.gd"
    replace(files, world, "\t_inside = false\n\tif reason is String", "\t_leave_callback()\n\tif reason is String")
    replace(files, world, """	_inside = false
	if verified is bool and verified:
		return _end(row, "succeeded", "verified")
	return _end(row, "failed", "unverified")""",
            """	var ok: bool = verified is bool and verified
	var result := _end(row, "succeeded" if ok else "failed", "verified" if ok else "unverified")
	_leave_callback()
	return result""")
    for state, failure in (("preview", "blocked"), ("running", "failed")):
        anchor = f'if not reason.is_empty():\n\t\treturn _end(row, "{failure}", reason)'
        replace(files, world, anchor,
                f'if row.state != "{state}":\n\t\treturn receipt(actor, token)\n\t' + anchor)
    replace(files, world, "var _inside := false", "var _inside := false\n\n" + source("lifetime.gd.inc"))
    replace(files, live, "_ledger.cancel(_snapshot.actor, _current.token, _ledger._now)",
            "_ledger._release_owned(_snapshot.actor, _current.token)")
    replace(files, live, "func _release() -> void:", source("active.gd.inc") + "\n\n\nfunc _release() -> void:")
    replace(files, port, "\treturn _pending\n", "\treturn _pending if _token.is_empty() or _reader._live._owns(_token) else Reader.Live.EMPTY\n")
    replace(files, port, "\treturn _running\n", "\treturn _running and _reader._live._owns(_token)\n")
    replace(files, port, "not is_same(displayed, _pending)", "not is_same(displayed, pending())")
    replace(files, dialogue, "if tick >= _expires:\n\t\t_forget()", """var ledger := _reader._live._ledger
	if ledger == null or ledger._inside or tick < ledger._now:
		stop()
		return false
	if tick >= _expires:
		_forget()""")
    replace(files, dialogue, "\t\t_topic = frame\n\t\t_topic_observation = _draft_observation",
            """		if not live._limit_preview(_commands._token, _expires):
			if owned:
				live._dialogue_read = Reader.Live.EMPTY
			return Command.UNAVAILABLE
		_topic = frame
		_topic_observation = _draft_observation""")
