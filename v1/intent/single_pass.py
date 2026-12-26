"""Stop reinterpreting a complete turn after its observable slots are proven.

These insertions run only after the live read and the same first control
screen as the long form. The original disambiguators stay on the open path.
"""
from pathlib import Path


def install(files, cs, gd, replace):
    source = cs + "Decision.cs"
    primary = gd + "speech_reader.gd"
    old = "            var response=HearResult(input,context,tick,offeredVerb,subject,parsed,foldedRequest,shown);"
    replace(files, source, old, """            if (glossary != null && boundary == "" && parsed != null && foldedRequest != null &&
                foldedRequest.Length <= 192 && input != null && input.Length <= 256 &&
                (shown.Route == "none" || shown.Route == "clarify" || shown.Route == "preview" ||
                 shown.Route == "cancel") && (parsed.Actions.Count > 1 || parsed.Names.Count > 1 ||
                parsed.Line.Length >= 8 && shown.Route != "preview"))
            {
                try
                {
                    var resolved = ReadScope(foldedRequest,context,tick,offeredVerb ?? "",subject ?? "",shown,ref parsed);
                    if (resolved != null)
                    {
                        boundary = "resolved";
                        return Current = resolved;
                    }
                }
                catch (RegexMatchTimeoutException) { return ExpireRead(input); }
            }
""" + old)
    old = "\tvar response := _hear_result(text,frame,tick,offered_verb,subject,scan,shown)"
    replace(files, primary, old, """	if (_glossary != null and scan.get("boundary", null) == "" and scan.has("turn") and
			scan.has("text") and scan.text.length() <= 192 and text.length() <= 256 and
			shown.route in ["none","clarify","preview","cancel"]):
		var turn: Dictionary = scan.turn
		if ((turn.actions.size() > 1 or turn.names.size() > 1 or
				(shown.route != "preview" and (turn.line.length() >= 8 or
				(turn.line.length() >= 4 and turn.line.to_utf16_buffer().size() >= 16)))) and
				(scan.text.length() <= 96 or scan.text.to_utf16_buffer().size() <= 384) and
				(text.length() <= 128 or text.to_utf16_buffer().size() <= 512)):
			var resolved := _read_scope(scan.text,frame,tick,offered_verb,subject,shown,turn,scan.get("scene",{}))
			if not resolved.is_empty():
				scan.boundary = "resolved"
				_current = resolved
				return current()
""" + old)
