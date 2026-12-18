using System;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace LSM.GameAI
{
    /// <summary>Read-only proposal scores. The host owns its history, catalog and every visible pose.</summary>
    public sealed class GestureHabits
    {
        readonly Dictionary<string, int[]> table = new Dictionary<string, int[]>(StringComparer.Ordinal);
        readonly string[] catalog;
        int repeat, margin;
        public bool Ready { get; }

        public GestureHabits(string profile, string[] choices)
        {
            if (!ValidList(choices, true)) return;
            catalog = (string[])choices.Clone();
            Array.Sort(catalog, StringComparer.Ordinal);
            Ready = Read(profile);
        }

        static bool Marker(string text, bool word = false)
        {
            if (string.IsNullOrEmpty(text) || text.Length > 32) return false;
            foreach (char c in text)
                if (!(c >= 'a' && c <= 'z' || c >= '0' && c <= '9' ||
                      !word && (c >= 'A' && c <= 'Z' || c == '_' || c == '-' || c == '.'))) return false;
            return true;
        }

        static bool ValidList(string[] ids, bool choices = false)
        {
            if (ids == null || ids.Length > 8 || choices && ids.Length == 0) return false;
            for (int i = 0; i < ids.Length; ++i)
                if (!Marker(ids[i]) || Array.IndexOf(ids, ids[i]) != i ||
                    choices && (ids[i] == "none" || ids[i] == "still")) return false;
            return true;
        }

        bool Known(string name) => name == "none" || Array.IndexOf(catalog, name) >= 0;

        bool Feature(string text)
        {
            if (text.Length < 3 || text[1] != ':') return false;
            string suffix = text.Substring(2);
            switch (text[0])
            {
                case 'w': return Marker(suffix, true);
                case 'p': return suffix.Length == 4 && Marker(suffix, true);
                case 'l': return Known(suffix);
                case 'r': return suffix.Length == 1 && suffix[0] >= '1' && suffix[0] <= '4';
                default: return false;
            }
        }

        static bool Number(string text, int min, int max, out int value) =>
            int.TryParse(text, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out value)
            && value >= min && value <= max && value.ToString(CultureInfo.InvariantCulture) == text;

        bool Read(string raw)
        {
            if (raw == null || raw.Length > 131072) return false;
            foreach (char c in raw) if (c > 127) return false;
            string text = raw.Replace("\r\n", "\n");
            string[] lines = text.Split('\n');
            int end = lines.Length - 2;
            if (end < 2 || end > 2049 || lines[end + 1] != "" || lines[end].Length != 64) return false;
            var header = lines[0].Split('|');
            if (header.Length != 4 || header[0] != "GCH1" || header[3] != string.Join(",", catalog) ||
                !Number(header[1], 0, 4, out repeat) || !Number(header[2], 1, 1000, out margin)) return false;
            using (var sha = SHA256.Create())
            {
                var bytes = Encoding.ASCII.GetBytes(text.Substring(0, text.Length - 65));
                if (BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant()
                    != lines[end]) return false;
            }
            string previous = "";
            for (int i = 1; i < end; ++i)
            {
                var row = lines[i].Split('|');
                if (row.Length != catalog.Length + 2 || !Feature(row[0]) ||
                    string.CompareOrdinal(previous, row[0]) >= 0) return false;
                var values = new int[catalog.Length + 1];
                for (int j = 0; j < values.Length; ++j)
                    if (!Number(row[j + 1], -1000, 1000, out values[j])) return false;
                table.Add(previous = row[0], values);
            }
            return true;
        }

        static void Words(Dictionary<string, int> terms, string text, int strength)
        {
            void Add(string term, int value)
            {
                if (!terms.TryGetValue(term, out int old) || old < value) terms[term] = value;
            }
            foreach (string word in text.ToLowerInvariant().Split('_', '-', '.'))
            {
                if (word.Length == 0) continue;
                Add("w:" + word, 2 * strength);
                if (word.Length >= 5) Add("p:" + word.Substring(0, 4), strength);
            }
        }

        /// <summary>Oldest to newest receipts. Empty means skip. Passing null to Direction delegates instead.</summary>
        public Dictionary<string, int> Scores(string plot, string beat, string tone, string[] traits,
            string[] played, string role = "", string[] words = null)
        {
            var result = new Dictionary<string, int>(StringComparer.Ordinal);
            words = words ?? Array.Empty<string>();
            if (!Ready || !Marker(plot) || !Marker(beat) || !Marker(tone) || role != "" && !Marker(role)
                || !ValidList(traits) || !ValidList(words) || played == null || played.Length > 64) return result;
            foreach (string name in played) if (!Known(name)) return result;

            var terms = new Dictionary<string, int>(StringComparer.Ordinal);
            Words(terms, beat, 2);
            Words(terms, tone, 2);
            foreach (string word in words) Words(terms, word, 2);
            bool known = false;
            foreach (string key in terms.Keys) if (table.ContainsKey(key)) { known = true; break; }
            if (!known) return result;
            Words(terms, plot, 1);
            Words(terms, role, 1);
            foreach (string trait in traits) Words(terms, trait, 1);

            int last = played.Length - 1, run = 0;
            if (last >= 0)
            {
                while (run < 4 && last >= run && played[last - run] == played[last]) ++run;
                terms["l:" + played[last]] = 2;
                terms["r:" + run.ToString(CultureInfo.InvariantCulture)] = 2;
            }
            var totals = new int[catalog.Length + 1];
            int weight = 0;
            foreach (var pair in terms)
            {
                if (!table.TryGetValue(pair.Key, out var row)) continue;
                weight += pair.Value;
                for (int i = 0; i < totals.Length; ++i) totals[i] += pair.Value * row[i];
            }
            int winner = 0, best = 0, second = 0;
            for (int i = 0; i < totals.Length; ++i)
            {
                int value = Math.Max(0, totals[i]) / weight;
                if (i != 0 && repeat != 0)
                {
                    string id = catalog[i - 1];
                    for (int age = 0; age < 4 && age <= last; ++age)
                        if (played[last - age] == id) value = Math.Max(0, value - (100 >> age));
                    if (run >= repeat && id == played[last]) value = 0;
                }
                if (value > best) { second = best; best = value; winner = i; }
                else second = Math.Max(second, value);
            }
            if (winner != 0 && best - second >= margin) result[catalog[winner - 1]] = best;
            return result;
        }
    }
}
