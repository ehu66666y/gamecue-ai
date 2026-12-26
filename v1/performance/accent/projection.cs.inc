        internal const string AccentInstructions = "@INSTRUCTIONS@";

        // This is a lossy presentation of a single cosmetic candidate, never a wire format.
        internal static string Accent(string instructions, string prompt, Dictionary<string,int> delivery = null)
        {
            try
            {
                // Keep Permitted authoritative. Read the very same immutable string locally.
                if (!Permitted(instructions, prompt, 1)) return "";
                var p = Read(prompt);
                var gesture = (string)((Items)p["choices"])[0];
                var parts = new List<string>();
                var traits = (Items)p["traits"];
                if (traits.Count > 0) parts.Add("Actor: " + string.Join(", ", traits) + ".");
                var history = new List<string>();
                var observations = new List<string>();
                var culture = CultureInfo.InvariantCulture;
                foreach (Map e in (Items)p["recent"])
                {
                    if ((string)e["kind"] == "observed") observations.Add((string)e["id"]);
                    else history.Add(string.Format(culture, "{0} {1} {2}s ago", e["kind"], e["id"], e["age_s"]));
                }
                if (history.Count > 0) parts.Add("Recent: " + string.Join(", ", history) + ".");
                foreach (Map h in (Items)p["habits"])
                    if ((string)h["id"] == gesture && (long)h["count"] > 0)
                        parts.Add(string.Format(culture, "Repeated {0} {1} times.", gesture, h["count"]));
                if (Get(p, Weeks) is Map weights && (long)weights[gesture] > 0)
                    parts.Add(string.Format(culture, "Habit: {0}.", weights[gesture]));
                parts.Add("Gesture: " + gesture + ". Scene: " + p["scene"] + ". " + p["plot"] + ".");
                if (observations.Count > 0) parts.Add(string.Join(", ", observations) + ".");
                parts.Add("Speaking: " + p["beat"] + ". Tone: " + p["tone"] + ".");
                if (delivery != null && delivery.TryGetValue((string)p["tone"], out int accent) && accent != 0)
                    parts.Add(accent > 0 ? "The speaker sounds emphatic and lively." :
                                           "The speaker sounds subdued and gentle.");
                // Markers cannot contain literal whitespace. Normalize after joining.
                return string.Join(" ", string.Join(" ", parts).Replace('_', ' ')
                    .Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
            }
            catch (Exception) { return ""; } // No fallback to unvalidated text.
        }
