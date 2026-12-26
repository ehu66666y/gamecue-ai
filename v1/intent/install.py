"""Build shared on-device clause checks. No inventory names or saved commands."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(files, cs, gd, replace, component):
    grammar = component("intent/grammar")
    compiler = component("speed/install")
    scopes = component("reader/scope")
    csharp = []
    godot = []
    frames = component("intent/frames")
    rules = grammar.rules() | frames.patterns(grammar) | component("intent/complements").patterns(grammar,frames)
    rules.update(component("intent/commitments").patterns(grammar,frames))
    rules.update(component("intent/closure").patterns(grammar))
    rules.update(component("intent/polarity").patterns(grammar))
    rules.update(component("intent/predicate").patterns(grammar))
    rules.update(component("intent/direct").patterns(grammar))
    rules.update(component("pragmatics/grammar").patterns(grammar))
    slots = component("pragmatics/constructions")
    rules.update(slots.patterns(grammar))
    rules.update(component("pragmatics/exchange").patterns(grammar))
    rules.update(component("pragmatics/stance").patterns(grammar))
    rules.update(component("pragmatics/roles").patterns(grammar))
    rules.update(component("pragmatics/allocation").patterns(grammar))
    rules.update(component("pragmatics/transitions").patterns(grammar))
    rules.update(component("pragmatics/resumption").patterns(grammar))
    effects = component("pragmatics/outcomes")
    rules.update(effects.patterns(grammar))
    outcome_cs, outcome_gd = effects.sources()
    rules.update(component("pragmatics/restart").patterns(grammar))
    rules.update(component("pragmatics/background").patterns(grammar))
    rules.update(component("pragmatics/withdrawal").patterns(grammar))
    slot_cs, slot_gd = slots.sources()
    hints = component("speed/hints")
    for name, pattern in rules.items():
        probe = pattern if isinstance(pattern, grammar.Presence) else None
        if probe is not None:
            pattern = probe.pattern()
        # PCRE2 (Godot) rejects backslash-u escapes in regex source.
        pattern = pattern.replace(r"\u3400-\u9fff", "\u3400-\u9fff")
        if r"\u" in pattern or r"\U" in pattern:
            raise ValueError("Use literal code points in shared rules: " + name)
        expression = pattern.translate(str.maketrans({"@":"\ue000", "#":"\ue001", "~":"\ue002"}))
        literal = json.dumps(expression, ensure_ascii=False)
        terms = json.dumps(scopes.literals(expression, compiler), ensure_ascii=False)
        field = name.title().replace("_", "")
        csharp.append(f"            internal static readonly LiteralGuard {field} = new LiteralGuard({literal}, 40, {terms});")
        if probe is not None:
            literal = json.dumps(hints.compile_boolean(probe), ensure_ascii=False)
        godot.append(f"static var _cl_{name} := RegEx.create_from_string({literal})")
    source = (HERE / "Discourse.cs").read_text("utf8")
    revision = HERE.parent / "pragmatics"
    source = source.replace("// REPAIRS", (revision / "Repair.cs.inc").read_text("utf8") + "\n" + slot_cs + "\n" + outcome_cs + "\n" +
                            (revision / "Exchange.cs.inc").read_text("utf8") + "\n" +
                            (revision / "Roles.cs.inc").read_text("utf8") + "\n" +
                            (revision / "Resumption.cs.inc").read_text("utf8") + "\n" +
                            (revision / "Transitions.cs.inc").read_text("utf8"))
    files[cs + "ClauseReading.cs"] = source.replace("// PATTERNS", "\n".join(csharp)).encode()
    name = gd + "speech_reader.gd"
    # A fully spelled positive operand may be present in a live-only
    # frame. Its two object mentions were both resolved from that frame.
    # Preserve the catalog veto whenever one is configured.
    cs_guard = ("Result BindEditPair(string verb, string target, string reason, string text, TurnContext frame, long tick)\n"
                "        {\n            if (glossary.Missing(text,frame))")
    replace(files, cs+"EditFrame.cs", cs_guard, cs_guard.replace("if (glossary.", "if (glossary != null && glossary."))
    gd_guard = ("func _bind_edit_pair(op: String, target: String, why: String, text: String, frame: Dictionary,\n"
                "\t\ttick: int, scene: Dictionary) -> Dictionary:\n\tif _missing_scene(text,frame,scene):")
    replace(files, name, gd_guard, gd_guard.replace("if _missing_scene", "if _glossary != null and _missing_scene"))
    files[name] += ("\n\n" + "\n".join(godot) + "\n\n" + (HERE / "discourse.gd.inc").read_text("utf8")).encode()
    files[name] += ("\n\n" + (revision / "repair.gd.inc").read_text("utf8") + "\n\n" + slot_gd + "\n\n" + outcome_gd + "\n\n" +
                    (revision / "exchange.gd.inc").read_text("utf8") + "\n\n" +
                    (revision / "roles.gd.inc").read_text("utf8") + "\n\n" +
                    (revision / "resumption.gd.inc").read_text("utf8") + "\n\n" +
                    (revision / "transitions.gd.inc").read_text("utf8")).encode()
    spot = "                if (Latest.Pivot.IsMatch(text) && !Latest.Indirect.IsMatch(text))"
    replace(files, cs+"FinalIntent.cs", spot,
            """                var scopedReply = ReadScope(text, context, tick, offeredVerb ?? "", subject ?? "", reply, ref parsed);
                if (scopedReply != null) return Current = scopedReply;
""" + spot)
    spot = '\tif _v1_pivot.search(folded) != null and _v1_indirect.search(folded) == null:'
    replace(files, name, spot, '''	var scoped_reply := _read_scope(folded, frame, tick, offered_verb, subject, reply, marked, scan.get("scene", {}))
	if not scoped_reply.is_empty():
		_current = scoped_reply
		return current()
''' + spot)
    replace(files, cs + "SpeechReader.cs", "typeof(CommitmentHead), typeof(Latest),",
            "typeof(CommitmentHead), typeof(Latest), typeof(Clause),")
    anchor = "System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(Latest).TypeHandle);"
    replace(files, cs + "SpeechReader.cs", anchor, anchor + "\n                " + anchor.replace("Latest", "Clause"))
