"""Normalize public vocabulary boundaries in the developer kit, after the J freeze."""
# Spacing characters (Unicode Zs), except ASCII space. A name never contains controls.
SPACES = [160, 0x1680, *range(0x2000,0x200B), 0x202F, 0x205F, 0x3000]


def once(s, a, b):
    if s.count(a) != 1:
        raise ValueError("Unrecognized frozen glossary at "+a)
    return s.replace(a, b)


def patch(cs, gd):
    # Source files used in the original J capture must remain byte-for-byte replayable.
    cs = once(cs, "string term = Fold(original);", """if (Forbidden(original))
                    throw new ArgumentException("Invalid control or separator in public noun.");
                string term = Fold(original);""")
    cs = once(cs, "        static string Fold(string s)", """        static bool Forbidden(string text)
        {
            foreach (char c in text)
                if (Char.IsControl(c) || c == 0x2028 || c == 0x2029 || (c >= 0xe000 && c <= 0xe002))
                    return true;
            return false;
        }

        static string Fold(string s)""")
    cs = once(cs,"var text = s.Trim()", """foreach (char space in "\\u00a0\\u1680\\u2000\\u2001\\u2002\\u2003\\u2004\\u2005\\u2006\\u2007\\u2008\\u2009\\u200a\\u202f\\u205f\\u3000")
                if (s.IndexOf(space) >= 0) s = s.Replace(space,' ');
            var text = s.Trim()""")
    cs = once(cs, "input.Length > 256 || frame == null", "input.Length > 256 || frame == null || Forbidden(input)")
    gd = gd.replace("Language._normalize(", "_fold(")
    gd = once(gd, "func load_nouns(nouns: Array) -> bool:", """static func _forbidden(value: String) -> bool:
\tfor i in value.length():
\t\tvar code := value.unicode_at(i)
\t\tif code < 32 or (code >= 127 and code < 160) or code == 0x2028 or code == 0x2029 or (code >= 0xe000 and code <= 0xe002):
\t\t\treturn true
\treturn false


static func _fold(value: String) -> String:
\tfor code: int in """+str(SPACES)+""":
\t\tvar separator := String.chr(code)
\t\tif value.contains(separator):
\t\t\tvalue = value.replace(separator, " ")
\treturn Language._normalize(value).strip_edges()


func load_nouns(nouns: Array) -> bool:""")
    gd = once(gd, "A failed load leaves the object unusable. Use a new instance to change domains.",
              "Retry is allowed until a complete valid vocabulary has been loaded.")
    gd = once(gd, "_width(word) > 96:", "_width(word) > 96 or _forbidden(word):")
    gd = once(gd, "_width(text) > 256 or not frame", "_width(text) > 256 or _forbidden(text) or not frame")
    gd = once(gd, "var line: String = _fold(text)", "var line: String = _fold(text)\n\tif line.is_empty():\n\t\treturn true")
    return cs, gd
