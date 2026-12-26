        // An authoring tool has already compiled each delivery into one
        // of three hints. No game-specific text or scores reach a provider.
        internal static Dictionary<string, int> ReadDelivery(string source, string expected)
        {
            if (source == null || source.Length < 10 || source.Length > 163840 ||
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
                if (rows.Length < 3 || rows.Length > 4098 || rows[0] != "GCVM1") return null;
                var cues = new Dictionary<string, int>(StringComparer.Ordinal);
                string prior = "";
                for (int i = 1; i < rows.Length - 1; ++i)
                {
                    string[] cells = rows[i].Split('\t');
                    if (cells.Length != 2 || !Marker(cells[0]) || string.CompareOrdinal(cells[0], prior) <= 0 ||
                        (cells[1] != "+" && cells[1] != "-" && cells[1] != "?")) return null;
                    prior = cells[0];
                    cues.Add(prior, cells[1] == "+" ? 1 : cells[1] == "-" ? -1 : 0);
                }
                return cues;
            }
            catch (Exception) { return null; }
        }
