        static bool TableInt(string text, int lower, int upper, out int value)
        {
            value = 0;
            return text.Length > 0 && text.Length <= 5 &&
                int.TryParse(text, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out value) &&
                value >= lower && value <= upper && value.ToString(CultureInfo.InvariantCulture) == text;
        }

        // A cue is a local hint. The compiler's sentences and margins never go to a provider.
        internal static Dictionary<string, int> ReadDelivery(string source, string expected)
        {
            if (source == null || source.Length < 10 || source.Length > 180240 ||
                expected == null || expected.Length != 64 || source[source.Length-1] != '\n')
                return null;
            try
            {
                foreach (char c in source)
                    if (c > 127) return null;
                using (var sha = System.Security.Cryptography.SHA256.Create())
                {
                    var raw = sha.ComputeHash(Encoding.ASCII.GetBytes(source));
                    if (!string.Equals(BitConverter.ToString(raw).Replace("-", "").ToLowerInvariant(),
                            expected, StringComparison.Ordinal)) return null;
                }
                var rows = source.Split('\n');
                bool compare = rows[0].StartsWith("GCVM3\t", StringComparison.Ordinal);
                if (!compare && source.Length > 163840) return null;
                bool context = compare || rows[0] == "GCVM2";
                if (rows.Length < 3 || rows.Length > 4098 || (!context && rows[0] != "GCVM1")) return null;
                var cues = new Dictionary<string, int>(StringComparer.Ordinal);
                if (context) cues.Add(":", compare ? 3 : 2); // ':' is forbidden in user markers.
                if (compare)
                {
                    string[] header = rows[0].Split('\t');
                    if (header.Length != 3 || !TableInt(header[1], 1, 4000, out int shift) ||
                        !TableInt(header[2], 1, 300, out int seconds)) return null;
                    cues.Add(":shift", shift);
                    cues.Add(":seconds", seconds);
                }
                string prior = "";
                for (int i = 1; i < rows.Length - 1; ++i)
                {
                    string[] cells = rows[i].Split('\t');
                    if (cells.Length != (compare ? 3 : 2) || string.CompareOrdinal(cells[0], prior) <= 0) return null;
                    prior = cells[0];
                    if (context)
                    {
                        if (prior.Length < 3 || prior[1] != ':' || "opt".IndexOf(prior[0]) < 0 ||
                            !Marker(prior.Substring(2))) return null;
                    }
                    else if (!Marker(prior)) return null;
                    int value;
                    switch (cells[1])
                    {
                        case "+": value = 1; break;
                        case "-": value = -1; break;
                        case "?": value = 0; break;
                        case "++": case "--":
                            if (!context || prior[0] != 't') return null;
                            value = cells[1] == "++" ? 2 : -2;
                            break;
                        default: return null;
                    }
                    if (compare)
                    {
                        if (!TableInt(cells[2], -2000, 2000, out int margin)) return null;
                        cues.Add(":" + prior, margin);
                    }
                    cues.Add(prior, value);
                }
                return cues;
            }
            catch (Exception) { return null; }
        }
