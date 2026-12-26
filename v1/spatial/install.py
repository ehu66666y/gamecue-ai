"""Install the same spatial constraints in the 0.9.7 C# and Godot readers."""
from __future__ import annotations

import json


# Work on the alias-masked line. A name such as "Left Bank" is opaque.
# Keep ordinal and relative rankings independent of the room's origin.
RANK = (
    r"(?:left|right)[ -]?most|(?:far|extreme|outermost|f[au]rthest|all the way|way (?:over|off|out)"
    r"|(?:first|last) (?:one|\ue001))(?: over)?(?: (?:on|to|at))?(?: (?:my|our|the|your))? (?:left|right)"
    r"|from (?:the |my |your )?(?:left|right)|(?:left|right) (?:end|edge)"
    r"|最(?:靠|偏|往|居)?[左右]|[左右](?:手边?|边|侧|面)?最|(?:从|由|靠)[左右]|第[一二三四五六七八九十两0-9]"
)
SIDE = (
    r"(?<![a-z0-9_])(?:(?:on|to|at) (?:my|your|our|the) (?:left|right)(?![a-z0-9_-]| of )"
    r"|(?:left|right)(?:[ -]hand)? (?:\ue001|one(?![a-z0-9_])|side(?![a-z0-9_])))"
    r"|[左右](?:手[边侧旁]?|边|侧|面|头|端|的?\ue001)"
)


def install(files, CS, GD, replace):
    cs = CS + "CommandLanguage.cs"
    gd = GD.removesuffix("gamecue_reader/") + "gamecue_ai/command_language.gd"
    rank, side = (json.dumps(pattern.replace(r"\ue001", "\ue001"), ensure_ascii=False)
                  for pattern in (RANK, SIDE))
    marker = "        // BEGIN command_grammar.py"
    replace(files, cs, marker, f"""        // A direction describes the signed room axis. A rank only compares peers.
        static readonly Regex RoomRank = new Regex({rank},
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));
        static readonly Regex RoomSide = new Regex({side},
            RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

        internal static int RequiredSide(string line)
        {{
            if (line.IndexOf('左') < 0 && line.IndexOf('右') < 0 &&
                !line.Contains("left") && !line.Contains("right")) return 0;
            var located = RoomSide.Match(line);
            if (!located.Success || RoomRank.IsMatch(line)) return 0;
            return located.Value.Contains("left") || located.Value.Contains("左") ? -1 : 1;
        }}

""" + marker)
    marker = "# BEGIN command_grammar.py"
    replace(files, gd, marker, f"""# The host uses +X for the right side of the room. Ranks are origin independent.
static var _room_rank := RegEx.create_from_string({rank})
static var _room_side := RegEx.create_from_string({side})


static func required_side(line: String) -> int:
	if not (line.contains("左") or line.contains("右") or line.contains("left") or line.contains("right")):
		return 0
	var located := _room_side.search(line)
	if located == null or _room_rank.search(line) != null:
		return 0
	return -1 if located.get_string().contains("left") or located.get_string().contains("左") else 1


""" + marker)
    # A tied first candidate's flag cannot represent the whole set. Consider
    # all peers for geometry, even if an individual winner cannot be used.
    replace(files, cs, "            bool available = false;",
            "            bool available = false, anyAllowed = false;")
    replace(files, cs, "                if (capabilities && !supports) continue;",
            "                if (capabilities && !supports) continue;\n                anyAllowed |= supports;")
    replace(files, cs, """            if (!available) return End("clarify", "unavailable");
            if (axis == "gaze" ? (best > -0.9f || next - best <= 0.00100012) : next - best <= 0.001)
                return End("clarify", "ambiguous");""",
            """            if (!anyAllowed) return End("clarify", "unavailable");
            if (next - best <= (axis == "gaze" ? 0.00100012 : 0.001))
                return End("clarify", "ambiguous");
            if (!available) return End("clarify", "unavailable");
            if (axis == "gaze" && best > -0.9f) return End("clarify", "ambiguous");
            if (best >= 0 && (axis == "left" || axis == "right"))
            {
                try
                {
                    if (RequiredSide(line) == (axis == "left" ? -1 : 1))
                        return End("clarify", "unverified_axis");
                }
                catch (RegexMatchTimeoutException) { return End("none", "timeout"); }
            }""")
    replace(files, gd, "\tvar available := false", "\tvar available := false\n\tvar any_allowed := false")
    replace(files, gd, "\t\tif capabilities and not supports:\n\t\t\tcontinue",
            "\t\tif capabilities and not supports:\n\t\t\tcontinue\n\t\tany_allowed = any_allowed or supports")
    replace(files, gd, """	if not available:
		return _end("clarify", "unavailable")
	if second - best <= 0.001 or (axis == "gaze" and (best > -lens[0] or second - best <= 0.00100012)):
		return _end("clarify", "ambiguous")""",
            """	if not any_allowed:
		return _end("clarify", "unavailable")
	if second - best <= (0.00100012 if axis == "gaze" else 0.001):
		return _end("clarify", "ambiguous")
	if not available:
		return _end("clarify", "unavailable")
	if axis == "gaze" and best > -lens[0]:
		return _end("clarify", "ambiguous")
	if best >= 0 and axis in ["left","right"] and required_side(line) == (-1 if axis == "left" else 1):
		return _end("clarify", "unverified_axis")""")

    # A discourse reread can bypass the initial ranking. Recheck the resulting
    # receipt against the actual masked request, including contextual edits.
    marker = '                        return Current=Hold("unclear_participant");'
    replace(files, CS + "Decision.cs", marker, marker + """
                    if (parsed != null && parsed.Names.Count <= 1 && response.Reason != "ordinal")
                    {
                        int side = CommandLanguage.RequiredSide(s);
                        if (side != 0 && (!context.Horizontal.TryGetValue(response.TargetId, out float x) ||
                            side * x <= 0)) return Current=Hold("unverified_axis");
                    }""")
    marker = '\t\t\t_current = _hold("unclear_participant")\n\t\t\treturn current()'
    replace(files, GD + "speech_reader.gd", marker, marker + """
		if not evidence.is_empty() and evidence.names.size() <= 1 and response.reason != "ordinal":
			var side := Language.required_side(s)
			if side != 0:
				for item: Dictionary in frame.items:
					if item.id == response.target and side * item.get("horizontal", 0.0) <= 0:
						_current = _hold("unverified_axis")
						return current()""")
