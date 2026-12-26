        // A screen recognizes a superset of a fixed pattern. It can only
        // disprove a match or skip impossible starting offsets. Always run
        // the original timed Regex for a candidate, on the full subject.
        readonly ushort[] screen;

        static ushort[] ScreenTable(string data)
        {
            var raw = Convert.FromBase64String(data);
            var table = new ushort[raw.Length / 2];
            for (int i = 0; i < table.Length; ++i)
                table[i] = (ushort)(raw[i * 2] | raw[i * 2 + 1] << 8);
            return table;
        }

        static int Prefix(string text, ushort[] code)
        {
            for (int i = 0; i < text.Length; ++i)
            {
                int unit = text[i];
                for (int k = code[1 + (unit & 127)]; k != 0; k = code[k])
                    if (unit == code[k+2]) return Math.Max(0, i - code[0] + 2);
                if (i+1 == text.Length) break;
                int bucket = 129 + ((unit*197 + text[i+1]) & 255);
                for (int k = code[bucket]; k != 0; k = code[k])
                {
                    int length = code[k+1];
                    if (length > text.Length-i || unit != code[k+2]) continue;
                    int j = 1;
                    while (j < length && text[i+j] == code[k+2+j]) ++j;
                    if (j == length) return Math.Max(0, i - code[0] + 2);
                }
            }
            return -1;
        }


        int Candidate(string text)
        {
            var code = screen;
            if (text == null) return 0;
            if (code[0] == 6) return Prefix(text, code) < 0 ? -1 : 0;
            if (code[0] == 5) return Math.Max(0, text.Length - code[1]);
            if (code[0] >= 2) return Prefix(text, code);
            if ((code[1] & 1) != 0) return 0;
            int state = 1, found = -1;
            bool reverse = code[0] != 0;
            int index = reverse ? text.Length - 1 : 0;
            int step = reverse ? -1 : 1;
            while (index >= 0 && index < text.Length)
            {
                char unit = text[index];
                if (char.IsSurrogate(unit) || unit != ' ' && char.IsWhiteSpace(unit)) return 0;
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
                if ((code[state] & 1) != 0)
                {
                    if (!reverse) return 0;
                    found = index;
                }
                index += step;
            }
            return found;
        }

        internal bool IsMatch(string line)
        {
            int first = screen == null ? 0 : Candidate(line);
            return first >= 0 && Possible(line) && (program == null || Allows(line)) &&
                expression.IsMatch(line, first);
        }

        internal Match Match(string line)
        {
            int first = screen == null ? 0 : Candidate(line);
            return first >= 0 && Possible(line) && (program == null || Allows(line)) ?
                expression.Match(line, first) : System.Text.RegularExpressions.Match.Empty;
        }
