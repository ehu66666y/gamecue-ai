"""Install additive reader parts in memory. The older published reader stays replayable."""
import json
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "reader"


def text(name):
    return (SOURCE / name).read_text("utf8")


def append(files, name, code):
    files[name] += ("\n\n" + code).encode()


def edits(files, cs, gd, replace):
    words = json.loads(text("edits.json"))
    pairs = {}
    for kind, entries in words.items():
        for word in entries:
            if (kind not in {"previous", "first", "cancel"} or word in pairs or not word or
                    word != word.lower().strip() or len(word) > 96 or any(c in word for c in '"\\\r\n')):
                raise ValueError("Ambiguous edit alias " + word)
            pairs[word] = kind
    c = "\n".join('            { "' + w + '", "' + k + '" },' for w, k in pairs.items())
    g = "\n".join('\t"' + w + '": "' + k + '",' for w, k in pairs.items())
    files[cs+"EditHistory.cs"] = text("EditHistory.cs").replace("            // EDIT_WORDS", c).encode()
    append(files, gd+"dialogue_port.gd", text("edit_history.gd.inc").replace("\t# EDIT_WORDS", g))
    append(files, gd+"speech_reader.gd", text("revisit.gd.inc"))

    port = cs+"DialoguePort.cs"
    replace(files, port, "sealed class DialoguePort", "sealed partial class DialoguePort")
    replace(files, port, "void Forget() {", "void Forget() { trail.Clear();")
    replace(files, port, "remaining = 3;", "remaining = followups + 1;")
    replace(files, port, 'commands.Reply(text,tick,prior,prior == "" ? "" : subject)', 'ReadEdit(text, tick, prior)')
    replace(files, port, "remaining = 2;", "remaining = followups;")
    replace(files, port, "subject = next.TargetId;", "subject = next.TargetId;\n                    Remember(next);")
    replace(files, port, "                    --remaining;\n                else Forget();",
            "                {\n                    trail.Clear();\n                    --remaining;\n                }\n                else Forget();")
    replace(files, cs+"CommandPort.cs", "string offeredVerb, string subject)",
            'string offeredVerb, string subject, string previousTarget = "")')
    replace(files, cs+"CommandPort.cs", "var reply = reader.Answer",
            'var reply = previousTarget != "" ? reader.RevisitPreview(frame, tick, offeredVerb, previousTarget) :\n'
            '                    reader.Answer')

    port = gd+"dialogue_port.gd"
    replace(files, port, "func _forget() -> void:", "func _forget() -> void:\n\t_trail.clear()")
    replace(files, port, "_remaining = 3", "_remaining = _followups + 1")
    replace(files, port, '_commands._reply(text,tick,prior,_subject if not prior.is_empty() else "")',
            '_read_edit(text, tick, prior)')
    replace(files, port, "_remaining = 2", "_remaining = _followups")
    replace(files, port, "_subject = next.target", "_subject = next.target\n\t\t_remember(next)")
    replace(files, port, "\n\t\t_remaining -= 1\n\telse:\n\t\t_forget()",
            "\n\t\t_trail.clear()\n\t\t_remaining -= 1\n\telse:\n\t\t_forget()")
    replace(files, gd+"command_port.gd", "offered_verb: String, subject: String) -> Dictionary:",
            'offered_verb: String, subject: String, previous_target := "") -> Dictionary:')
    replace(files, gd+"command_port.gd", "var reply := _reader._answer",
            'var reply := _reader._revisit_preview(frame, tick, offered_verb, previous_target) if previous_target != "" else \\\n'
            '\t\t\t\t_reader._answer')


def component(name):
    spec = importlib.util.spec_from_file_location("gamecue_" + name.replace("/", "_"), HERE / (name+".py"))
    extension = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extension)
    return extension


def closure(files, cs, gd, replace):
    c, g = component("reader/scope").render(component("reader/boundaries").rules(), component("speed/install"))
    files[cs+"ClausalConsensus.cs"] = text("ClausalConsensus.cs").encode()
    append(files, gd+"speech_reader.gd", text("clausal_consensus.gd.inc"))
    files[cs+"FinalIntent.cs"] = text("FinalIntent.cs").replace("// V1_PATTERNS", c).encode()
    append(files, gd+"speech_reader.gd", text("final_intent.gd.inc").replace("# V1_PATTERNS", g))
    # Pay the cost of table initialization at the same measured setup point
    # as the existing heads. Do not run queries or touch a scene to warm them.
    base = cs+"SpeechReader.cs"
    replace(files, base, "typeof(CommitmentHead),\n                };",
            "typeof(CommitmentHead), typeof(Latest), typeof(Clause),\n                };")
    mark = "System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(typeof(CommitmentHead).TypeHandle);"
    replace(files, base, mark, mark + "\n                " + mark.replace("CommitmentHead","Latest") +
            "\n                " + mark.replace("CommitmentHead","Clause"))
    replace(files, base, "typeof(SpeechActHead),\n                })",
            "typeof(SpeechActHead), typeof(DialoguePort), typeof(CommandPort),\n                })")
    key = cs+"Decision.cs"
    replace(files, key,
            "internal Result Answer(string input, TurnContext context, long tick, string offeredVerb, string subject)\n        {",
            "Result ReadCandidate(string input, TurnContext context, long tick, string offeredVerb, string subject,\n"
            "            out Utterance parsed, out string foldedRequest)\n        {\n"
            "            parsed = null;\n            foldedRequest = null;")
    replace(files, key, "offeredVerb, out Utterance parsed, out string foldedRequest);",
            "offeredVerb, out parsed, out foldedRequest);")
    replace(files, gd+"speech_reader.gd",
            "func _answer(text: String, frame: Dictionary, tick: int, offered_verb: String, subject: String) -> Dictionary:\n"
            "\tvar scan := {}\n\tif _glossary",
            "func _read_candidate(text: String, frame: Dictionary, tick: int, offered_verb: String, subject: String,\n"
            "\t\tscan: Dictionary) -> Dictionary:\n\tif _glossary")


def shortcuts(files, cs, gd, replace):
    files[cs+"ClosedForm.cs"] = text("ClosedForm.cs").encode()
    append(files, gd+"speech_reader.gd", text("closed_form.gd.inc"))
    mark = "            var response=HearResult(input,context,tick,offeredVerb,subject,parsed,foldedRequest,shown);"
    replace(files, cs+"Decision.cs", mark, """            if (glossary != null && shown.Route == "preview")
            {
                try { if (ClosedForm(shown, parsed, offeredVerb, subject)) return shown; }
                catch (RegexMatchTimeoutException) { return ExpireRead(input); }
            }
""" + mark)
    mark = "\tvar response := _hear_result(text,frame,tick,offered_verb,subject,scan,shown)"
    replace(files, gd+"speech_reader.gd", mark,
            '\tif _glossary != null and shown.route == "preview" and _v1_closed_form(shown, scan.get("turn", {}), offered_verb, subject):\n'
            '\t\treturn shown\n' + mark)


def screen_boundaries(files, gd, replace):
    """Reuse the normalized, full-input surface scan. Unknown masks run every rule."""
    compiler = component("speed/install")
    scopes = component("reader/scope")
    rules = {**scopes.PATTERNS, **component("reader/boundaries").rules()}
    name = gd + "speech_reader.gd"
    source = files[name].decode()
    old, table = compiler._table(source, "SURFACE_TESTS")
    first = 30 + len(compiler.SURFACE)
    if any(row[2] >> first for row in table.values()):
        raise ValueError("Colliding filter bits")
    replace(files, name, "\tif _v1_detached.search(folded) != null:",
            '\tvar proof: int = scan.get("_raw_proof", -1)\n\tif _v1_detached.search(folded) != null:')
    component("speed/partition").render(files, name, rules, replace, compiler, table, first)
    # These terminal rules inspect the original full text. A clear bit
    # excludes every alternative. Missing proofs always run the expression.
    prior = component("pragmatics/withdrawal").patterns(component("intent/grammar"))
    bit = max(row[2].bit_length() for row in table.values())
    for key in ("earlier_task", "cancel_prior", "keep_prior"):
        proof = compiler._proof(prior[key], True)
        if bit >= 63 or not proof or any(slot for _, slot, _ in proof):
            continue
        for _, _, part in proof:
            table.setdefault(part, [0, 0, 0])[2] |= 1 << bit
        test = f"_cl_{key}.search(folded) != null"
        replace(files, name, test, f"(proof & {1 << bit}) != 0 and " + test)
        bit += 1
    rows = "".join(f"\t{k}: {json.dumps(row)},\n" for k,row in sorted(table.items()))
    replace(files, name, old, "const SURFACE_TESTS := {\n" + rows + "}")


def preflight(files, cs, gd, replace):
    primary = cs+"SpeechReader.cs"
    later = cs+"Decision.cs"
    # A boundary is local to one input. Null means the live read did not
    # reach the full-text scan, in which case the outer layer checks it.
    for path in (primary, later):
        port = "out Utterance parsed, out string foldedRequest)"
        names = ("ReadLine", "Inspect") if path == primary else ("ReadCandidate",)
        for method in names:
            prefix = "Result " + method + "("
            source = files[path].decode()
            idx = source.index(prefix)
            before = source[idx:source.index(port,idx)+len(port)]
            replace(files, path, before, before[:-1]+", out string boundary)")
        anchor = "            foldedRequest = null;"
        replace(files, path, anchor, anchor+"\n            boundary = null;")
        anchor = "offeredVerb, out parsed, out foldedRequest);"
        replace(files, path, anchor, anchor[:-2]+", out boundary);\n            if (SealedTurn(boundary)) return shown;")
    anchor = "                var control = ControlTurn(text,first.Route);"
    replace(files, primary, anchor, """                boundary = CheckBoundary(text);
                if (SealedTurn(boundary)) return Current = FinishBoundary(boundary);
""" + anchor)
    primary = gd+"speech_reader.gd"
    anchor = "\t\t_surface_tests(folded,scan)"
    replace(files, primary, anchor, anchor+"""
		scan.boundary = _v1_boundary(folded, scan)
		if _v1_sealed(scan.boundary):
			return _v1_finish(scan.boundary)""")
    for method in ("_inspect", "_read_line"):
        anchor = f"\tvar shown := {method}(text, frame, tick, offered_verb, scan)"
        replace(files, primary, anchor, anchor+"""
	if scan.has("boundary") and _v1_sealed(scan.boundary):
		return shown""")


def install(files, cs, gd, replace):
    component("speed/install").install(files, cs, gd, replace)
    component("spatial/install").install(files, cs, gd, replace)
    edits(files, cs, gd, replace)
    closure(files, cs, gd, replace)
    shortcuts(files, cs, gd, replace)
    screen_boundaries(files, gd, replace)
    preflight(files, cs, gd, replace)
    component("throughput/install").install(files, cs, gd, replace)
    component("managed_speed/install").install(files, cs, gd, replace)
    component("intent/install").install(files, cs, gd, replace, component)
    component("intent/single_pass").install(files, cs, gd, replace)
    component("speed/install").scope_filters(files, gd, replace)
    component("gd_lexical/install").install(files, cs, gd, replace)
    component("gd_lexical/short_scores").install(files, gd)
    component("sessions/epoch/install").install(files, cs, gd, replace)
    component("grounding/install").install(files, cs, gd, replace, component)
    component("morphology/install").install(files, cs, gd, replace, component)
    component("aspect/install").install(files, cs, gd, replace, component)
    component("read_cost/install").install(files, cs, gd, replace, component)
    component("sessions/reservations/install").install(files, cs, gd, replace)
    component("speed/observation").install(files, gd, replace)
    component("speed/install").answer_filters(files, gd, replace)
