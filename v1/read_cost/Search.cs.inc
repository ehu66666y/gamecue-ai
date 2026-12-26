        // This automaton can only disprove a match or narrow the first
        // possible UTF-16 start. Timed Regex owns every positive decision.
        static int Locate(string text, ushort[] code)
        {
            if (text == null) return 0;
            int last = (code[0] & 1) != 0 ? 1 : text.Length;
            bool atEnd = (code[0] & 2) != 0;
            long remaining = 6L * text.Length;
            for (int start = 0; start < last; ++start)
            {
                int state = 1;
                for (int i = start; i < text.Length; ++i)
                {
                    char unit = text[i];
                    // Non-space whitespace includes the final newline
                    // accepted by $ and \Z. Fall back to the full search.
                    if (--remaining < 0 || char.IsSurrogate(unit) ||
                        unit != ' ' && char.IsWhiteSpace(unit)) return 0;
                    int count = code[state] >> 1, p = state + 2;
                    state = code[state + 1];
                    while (count != 0)
                    {
                        int half = count >> 1, mid = p + 2 * half;
                        int key = code[mid];
                        if (key == unit) { state = code[mid + 1]; break; }
                        if (key < unit) { p = mid + 2; count -= half + 1; }
                        else count = half;
                    }
                    if (state == 0) break;
                    if ((code[state] & 1) != 0 && (!atEnd || i == text.Length - 1)) return start;
                }
            }
            return -1;
        }

        int First(string line)
        {
            bool search = screen != null && screen[0] >= 8;
            int first = screen == null || search ? 0 : Candidate(line);
            if (first < 0 || !Possible(line) || program != null && !Allows(line)) return -1;
            return search ? Locate(line, screen) : first;
        }

        internal bool IsMatch(string line)
        {
            int first = First(line);
            return first >= 0 && expression.IsMatch(line, first);
        }

        internal Match Match(string line)
        {
            int first = First(line);
            return first >= 0 ? expression.Match(line, first) : System.Text.RegularExpressions.Match.Empty;
        }
