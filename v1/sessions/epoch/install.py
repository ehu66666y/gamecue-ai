"""Bind dialogue drafts and edit history to one uninterrupted reader configuration."""


def install(files, cs, gd, replace):
    reader, port = cs + "SpeechReader.cs", cs + "DialoguePort.cs"
    replace(files, reader, "            glossary = book;",
            "            DialogueScope = new object();\n            glossary = book;")
    replace(files, port, "internal object DialogueVocabulary => glossary;",
            "// Reinstalling the very same vocabulary still ends the session.\n"
            "        internal object DialogueScope { get; private set; } = new object();")
    replace(files, port, "object vocabulary;", "object scope;")
    replace(files, port, """public CommandPort.View Pending => commands.Pending;
        public bool Running => commands.Running;""",
            """bool SameScope => epoch == reader.DialogueEpoch && scope == reader.DialogueScope;
        public CommandPort.View Pending => SameScope ? commands.Pending : null;
        public bool Running => SameScope && commands.Running;""")
    replace(files, port, "vocabulary = reader.DialogueVocabulary;\n            commands =",
            "scope = reader.DialogueScope;\n            commands =")
    replace(files, port, "epoch != reader.DialogueEpoch ||\n                vocabulary != reader.DialogueVocabulary ?",
            "!SameScope ?")
    replace(files, port, "bool Enter(long tick)", "bool Enter(long tick, bool continuation = false)")
    replace(files, port, "if (epoch != reader.DialogueEpoch || vocabulary != reader.DialogueVocabulary)",
            "if (!SameScope)")
    replace(files, port, "vocabulary = reader.DialogueVocabulary;",
            "scope = reader.DialogueScope;\n"
            "                // A late event must not advance the replacement world's clock.\n"
            "                if (continuation) return false;")
    replace(files, port, "handle != draft || !Enter(tick)", "handle != draft || !Enter(tick, true)")
    replace(files, port, 'next.Route == "stale" || epoch != reader.DialogueEpoch',
            'next.Route == "stale" || !SameScope')
    replace(files, port, "if (!Enter(tick)) return false;", "if (!Enter(tick, true)) return false;")

    reader, port = gd + "speech_reader.gd", gd + "dialogue_port.gd"
    replace(files, reader, "var _glossary: Glossary",
            "var _glossary: Glossary\n# Null until configuration succeeds. Never recycle an old scope.\n"
            "var _dialogue_scope: RefCounted")
    replace(files, reader, "\tinvalidate()\n\t_vocabulary.clear()",
            "\t_dialogue_scope = null\n\tinvalidate()\n\t_vocabulary.clear()")
    replace(files, reader, '\t\t_vocabulary.append([Language.ADDRESS, Language._normalize(word), ""])\n\treturn true',
            '\t\t_vocabulary.append([Language.ADDRESS, Language._normalize(word), ""])\n'
            '\t_dialogue_scope = RefCounted.new()\n\treturn true')
    replace(files, reader, "\t_glossary = book",
            "\tif _dialogue_scope != null:\n\t\t_dialogue_scope = RefCounted.new()\n\t_glossary = book")

    replace(files, port, "var _book: RefCounted", "var _scope: RefCounted\nvar _ledger_ref: WeakRef")
    replace(files, port, "\t_epoch = _world()\n\t_book = _reader._glossary if _reader != null else null",
            "\t_bind_scope()")
    replace(files, port, "func _world() -> int:",
            """func _same_scope() -> bool:
\treturn _scope != null and _scope == _reader._dialogue_scope and _epoch == _world()


func _bind_scope() -> void:
\tvar ledger := _reader._live._ledger if _reader != null else null
\t# Changing only the vocabulary must not rewind the current world's clock.
\tif _epoch != _world() or _ledger_ref == null or _ledger_ref.get_ref() != ledger:
\t\t_last = -1
\t\t_ledger_ref = weakref(ledger) if ledger != null else null
\t_epoch = _world()
\t_scope = _reader._dialogue_scope if _reader != null else null


func _world() -> int:""")
    replace(files, port, "_epoch != _world() or _book != _reader._glossary:", "not _same_scope():")
    replace(files, port, "_epoch == _world() and _book == _reader._glossary else {}", "_same_scope() else {}")
    replace(files, port, "return _commands.pending()", "return _commands.pending() if _same_scope() else Reader.Live.EMPTY")
    replace(files, port, "return _commands.is_running()", "return _same_scope() and _commands.is_running()")
    replace(files, port, "func _enter(tick: int) -> bool:", "func _enter(tick: int, continuation := false) -> bool:")
    replace(files, port, """\tif _epoch != _world() or (_reader != null and _book != _reader._glossary):
\t\tstop()
\t\tif _epoch != _world():
\t\t\t_last = -1
\t\t_epoch = _world()
\t\t_book = _reader._glossary if _reader != null else null""",
            """\tif not _same_scope():
\t\tstop()
\t\t_bind_scope()
\t\tif continuation or _scope == null:
\t\t\treturn false""")
    replace(files, port, "handle != _draft or not _enter(tick):", "handle != _draft or not _enter(tick, true):")
    replace(files, port, "(_book == null or is_same(_book.get_script(), Reader.Glossary))",
            "(_reader._glossary == null or is_same(_reader._glossary.get_script(), Reader.Glossary))")
    replace(files, port, "if _stopped or _epoch != _world():", "if _stopped or not _same_scope():")
    replace(files, port, "if not _enter(tick):\n\t\treturn false", "if not _enter(tick, true):\n\t\treturn false")
