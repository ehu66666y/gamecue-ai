using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace LSM.GameAI
{
    // A fixed vocabulary. Neither player input nor assets are compiled as patterns.
    internal static partial class RoleData
    {
        static readonly Dictionary<string, Regex> Patterns = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly Dictionary<string, Regex> Latin = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly Dictionary<string, Regex> NonLatin = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly Dictionary<string, sbyte[]> Weights = new Dictionary<string, sbyte[]>(StringComparer.Ordinal);
        static readonly Regex Tokens = Pattern(TokenPattern);

        static Regex Pattern(string source) =>
            new Regex(source, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

        static RoleData() => Populate();

        static void Register(string key, string source, int split)
        {
            var both = Pattern(source);
            Patterns.Add(key, both);
            Latin.Add(key, split > 0 ? Pattern(source.Substring(split)) : both);
            NonLatin.Add(key, split != 0 ? Pattern(source.Substring(0, Math.Abs(split) - 1)) : both);
        }

        static Regex For(string signal, string text)
        {
            bool latin = false, nonAscii = false;
            foreach (char c in text)
            {
                latin |= c >= 'a' && c <= 'z';
                nonAscii |= c > 127;
                if (latin && nonAscii) return Patterns[signal];
            }
            return latin ? Latin[signal] : NonLatin[signal];
        }

        internal static string[] Parts(string text) =>
            Array.FindAll(Array.ConvertAll(Patterns["cut"].Split(text), part => part.Trim()),
                part => part.Length > 0);

        internal static bool Hit(string signal, string text) => For(signal, text).IsMatch(text);
        internal static int First(string signal, string text)
        {
            var hit = For(signal, text).Match(text);
            return hit.Success ? hit.Index : -1;
        }

        internal static int Last(string signal, string text)
        {
            int last = -1;
            for (var hit = For(signal, text).Match(text); hit.Success; hit = hit.NextMatch())
                last = hit.Index;
            return last;
        }

        // This score can inform abstention. It cannot identify a scene object or approve an effect.
        internal static string Hint(string text, out int margin)
        {
            margin = 0;
            if (string.IsNullOrWhiteSpace(text) || text.Length > 256) return "";
            var keys = new HashSet<string>(StringComparer.Ordinal);
            string previous = "^";
            for (var hit = Tokens.Match(text); hit.Success; hit = hit.NextMatch())
            {
                string word = hit.Value;
                keys.Add(word);
                keys.Add(previous + " " + word);
                previous = word;
            }
            keys.Add(previous + " $");
            var scores = new double[Labels.Length];
            int n = 0;
            foreach (string k in keys)
            {
                if (!Weights.TryGetValue(k, out var row)) continue;
                n++;
                for (int i = 0; i < scores.Length; i++) scores[i] += row[i];
            }
            if (n < 2) return "";
            int best = 0;
            double total = 0, second = 0;
            double norm = Scale * Math.Sqrt(n);
            for (int i = 0; i < scores.Length; i++)
            {
                scores[i] = Math.Exp(scores[i] / norm);
                total += scores[i];
                if (i == 0) continue;
                if (scores[i] > scores[best])
                {
                    second = scores[best];
                    best = i;
                }
                else second = Math.Max(second, scores[i]);
            }
            margin = (int)(1000 * (scores[best] - second) / total);
            return Labels[best];
        }
    }
}
