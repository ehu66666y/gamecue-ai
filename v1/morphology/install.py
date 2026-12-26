"""Install the same closed English request frames in the two host readers."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def install(files, cs, gd, replace, component):
    grammar = component("morphology/grammar")
    expressions, regexes = [], []
    for name, expression in grammar.rules().items():
        pattern = expression.translate(str.maketrans({"#": "\ue001", "@": "\ue000", "~": "\ue002"}))
        value = json.dumps(pattern, ensure_ascii=False)
        field = name.title().replace("_", "")
        expressions.append(f'        static readonly LiteralGuard Form{field} = new LiteralGuard({value}, 40, "");')
        regexes.append(f'static var _form_{name} := RegEx.create_from_string({value})')
    irregular = grammar.IRREGULAR
    managed = (HERE / "ActionForms.cs").read_text("utf8")
    managed = managed.replace("// EXPRESSIONS", "\n".join(expressions))
    managed = managed.replace("// IRREGULAR", "\n".join(
        f'            {{ "{key}", "{value}" }},' for key, value in irregular.items()))
    script = (HERE / "action_forms.gd.inc").read_text("utf8")
    script = script.replace("# EXPRESSIONS", "\n".join(regexes))
    script = script.replace("# IRREGULAR", "\n".join(
        f'\t"{key}": "{value}",' for key, value in irregular.items()))
    name = gd + "speech_reader.gd"
    if cs + "ActionForms.cs" in files:
        if (files[cs + "ActionForms.cs"] != managed.encode() or script.encode() not in files[name] or
                files[cs + "ClauseReading.cs"].count(b"var form = ReadActionForm(") != 1 or
                files[name].count(b"var form := _read_action_form(") != 1 or
                files[cs + "FinalIntent.cs"].count(b"FormReportCue.IsMatch(") != 1 or
                files[name].count(b"_form_report_cue.search(") != 1):
            raise ValueError("Conflicting action form installation")
        return
    files[cs + "ActionForms.cs"] = managed.encode()
    files[name] += ("\n\n" + script).encode()
    anchor = '            if (reply.Route == "preview" || u.Collision || a > 2 || n > 2 ||'
    replace(files, cs + "ClauseReading.cs", anchor, """            if (n <= 2 && a <= 2 && line.IndexOf(' ') >= 0)
            {
                var form = ReadActionForm(u, text, frame, tick, offered, reply);
                if (form != null) return form;
            }
""" + anchor)
    anchor = '\tif (reply.route == "preview" or u.collision or a > 2 or n > 2 or reply.reason in ['
    replace(files, name, anchor, """	if n <= 2 and a <= 2 and line.contains(" "):
		var form := _read_action_form(u,text,frame,tick,offered,reply,scene)
		if not form.is_empty():
			return form
""" + anchor)
    # A report can veto an existing proposal without the optional glossary.
    # Never run the positive form resolver in this live-only fallback.
    anchor = "                if (Clause.RejectCue.IsMatch(text))"
    replace(files, cs + "FinalIntent.cs", anchor, """                if (reply.Route == "preview" && text.IndexOf(' ') >= 0 && FormReportCue.IsMatch(text))
                {
                    if (parsed == null) parsed = Mark(text,context);
                    if (parsed.Names.Count == 1 && FormPastClaim.IsMatch(parsed.Line))
                        return Current = Hold("observed_event","none");
                }
""" + anchor)
    anchor = "\tif _cl_reject_cue.search(folded) != null:"
    replace(files, name, anchor, """	if reply.route == "preview" and folded.contains(" ") and _form_report_cue.search(folded) != null:
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		if marked.names.size() == 1 and _form_past_claim.search(marked.line) != null:
			_current = _hold("observed_event","none")
			return current()
""" + anchor)
