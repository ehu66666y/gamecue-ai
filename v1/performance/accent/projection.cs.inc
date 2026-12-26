        internal const string AccentInstructions = "@INSTRUCTIONS@";

        internal const string ContextInstructions = "@CONTEXT@";

        // Only the most recent visible facts in *this* scene and plot can
        // supply an observation. Conflicting strong signals favor restraint.
        static int DeliveryDirection(Map p, Dictionary<string,int> cues, List<string> observed)
        {
            cues.TryGetValue("t:" + p["tone"], out int voice);
            cues.TryGetValue("p:" + p["plot"], out int plot);
            int nearest = 5, witness = 0;
            bool conflict = false;
            foreach (Map e in (Items)p["recent"])
            {
                if ((string)e["kind"] != "observed" || (string)e["scene"] != (string)p["scene"] ||
                    (string)e["plot"] != (string)p["plot"]) continue;
                int age = (int)(long)e["age_s"];
                if (age > nearest) continue;
                if (age < nearest)
                {
                    observed.Clear();
                    nearest = age;
                    witness = 0;
                    conflict = false;
                }
                string id = (string)e["id"];
                if (observed.Contains(id)) continue;
                observed.Add(id);
                if (!cues.TryGetValue("o:" + id, out int signal) || signal == 0) continue;
                if (witness != 0 && witness != signal) conflict = true;
                witness = signal;
            }
            if (conflict || witness * plot < 0) return -1;
            if (witness != 0) return witness;
            // A plot alone can give a matter-of-fact line some weight. Keep
            // an expressive delivery or an explicitly quiet one intact.
            if (voice > 0 || voice == -2) return voice;
            return plot == 0 ? voice : plot;
        }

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
                bool context = delivery != null && delivery.ContainsKey(":");
                var culture = CultureInfo.InvariantCulture;
                foreach (Map e in (Items)p["recent"])
                {
                    if ((string)e["kind"] == "observed")
                    {
                        if (!context) observations.Add((string)e["id"]);
                    }
                    else history.Add(string.Format(culture, "{0} {1} {2}s ago", e["kind"], e["id"], e["age_s"]));
                }
                if (history.Count > 0) parts.Add("Recent: " + string.Join(", ", history) + ".");
                foreach (Map h in (Items)p["habits"])
                    if ((string)h["id"] == gesture && (long)h["count"] > 0)
                        parts.Add(string.Format(culture, "Repeated {0} {1} times.", gesture, h["count"]));
                if (Get(p, Weeks) is Map weights && (long)weights[gesture] > 0)
                    parts.Add(string.Format(culture, "Habit: {0}.", weights[gesture]));
                parts.Add("Gesture: " + gesture + ". Scene: " + p["scene"] + ". " + p["plot"] + ".");
                int direction = context ? DeliveryDirection(p, delivery, observations) : 0;
                if (observations.Count > 0) parts.Add(string.Join(", ", observations) + ".");
                parts.Add("Speaking: " + p["beat"] + ". Tone: " + p["tone"] + ".");
                if (direction != 0)
                    parts.Add(direction > 0 ? "This moment calls for a clear, emphatic delivery." :
                                              "The speaker needs quiet restraint here, without emphasis.");
                else if (!context && delivery != null && delivery.TryGetValue((string)p["tone"], out int accent) && accent != 0)
                    parts.Add(accent > 0 ? "The speaker sounds emphatic and lively." :
                                           "The speaker sounds subdued and gentle.");
                // Markers cannot contain literal whitespace. Normalize after joining.
                return string.Join(" ", string.Join(" ", parts).Replace('_', ' ')
                    .Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries));
            }
            catch (Exception) { return ""; } // No fallback to unvalidated text.
        }
