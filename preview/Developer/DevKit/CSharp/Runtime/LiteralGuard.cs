using System;
using System.Text.RegularExpressions;

namespace LSM.GameAI
{
    // Every match requires at least one of these literals. An empty list
    // disables filtering. Neither the line nor any match is saved here.
    internal sealed class LiteralGuard
    {
        readonly Regex expression;
        readonly string words;
        readonly ushort[] heads, next, offsets;

        internal LiteralGuard(string pattern, int milliseconds, string terms)
        {
            expression = new Regex(pattern, RegexOptions.CultureInvariant,
                TimeSpan.FromMilliseconds(milliseconds));
            if (terms.Length == 0 || terms.Length >= ushort.MaxValue) return;
            int count = 1;
            foreach (char ch in terms) if (ch == '|') ++count;
            words = terms;
            int size = 8;
            while (size < 128 && size < count * 2) size *= 2;
            heads = new ushort[size];
            next = new ushort[count];
            offsets = new ushort[count+1];
            // A single packed string keeps startup independent of the number
            // of individual string constants in a generated alternation.
            for (int i = 0, at = 0; i < count; ++i)
            {
                int key = terms[at] & (size-1);
                next[i] = heads[key];
                heads[key] = (ushort)(i+1);
                offsets[i] = (ushort)at;
                while (at < terms.Length && terms[at] != '|') ++at;
                ++at;
            }
            offsets[count] = (ushort)(terms.Length + 1);
        }

        bool Possible(string line)
        {
            if (words == null || line == null) return true;
            // Position -1 is a virtual start marker. All other comparisons
            // use the actual UTF-16 units, independent of language or culture.
            for (int i = -1; i < line.Length; ++i)
            {
                char c = i < 0 ? '\u0001' : line[i];
                if (char.IsSurrogate(c)) return true;
                for (int p = heads[c & (heads.Length-1)]; p != 0; p = next[p-1])
                {
                    int at = offsets[p-1], length = offsets[p]-at-1;
                    if (words[at] != c || length > line.Length - i) continue;
                    int j = 1;
                    while (j < length && line[i+j] == words[at+j]) ++j;
                    if (j == length) return true;
                }
            }
            return false;
        }

        internal bool IsMatch(string line) => Possible(line) && expression.IsMatch(line);
        internal Match Match(string line) => Possible(line) ? expression.Match(line) :
            System.Text.RegularExpressions.Match.Empty;
    }
}
