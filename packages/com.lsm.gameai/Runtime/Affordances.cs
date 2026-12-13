using System;
using System.Linq;
using System.Collections.Generic;

namespace LSM.GameAI
{
    // Host-provided vocabulary. Load the same JSON as the Godot adapter or construct it directly.
    public sealed class Affordances
    {
        public int version;
        public Dictionary<string,string[]> verbs, concepts;
        public string[] stop, questions, point;

        private static bool Word(char c) => (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_';

        internal static bool Contains(string input, string phrase)
        {
            if (!Rules.PlainLine(phrase, 128)) return false;
            var term = phrase.Trim().ToLowerInvariant();
            if (term.Length == 0) return false;
            int offset = 0;
            while (offset < input.Length)
            {
                int at = input.IndexOf(term, offset, StringComparison.Ordinal);
                if (at < 0) break;
                int end = at + term.Length;
                if ((at == 0 || !Word(term[0]) || !Word(input[at - 1])) &&
                    (end == input.Length || !Word(term[term.Length - 1]) || !Word(input[end]))) return true;
                offset = at + 1;
            }
            return false;
        }

        private static bool Valid(string[] terms) => terms != null && terms.Length > 0 && terms.Length <= 64 &&
            terms.All(t => Rules.PlainLine(t, 64));

        // A host embedding provider can use searchIds only for a clarification on an unresolved description.
        public string Resolve(InteractionSession session, Interaction observation, string text,
            out string searchVerb, out string[] searchIds)
        {
            searchVerb = null;
            searchIds = Array.Empty<string>();
            if (version != 1 || !Valid(stop) || !Valid(questions) || !Valid(point) ||
                verbs == null || concepts == null || verbs.Count > 128 || concepts.Count > 128 ||
                !verbs.Values.All(Valid) || !concepts.Values.All(Valid) ||
                observation == null || observation.State != "observed" || !Rules.PlainLine(text, 256)) return "none";
            string input = text.Trim().ToLowerInvariant().Replace('’', (char)39);
            bool Has(string term) => Contains(input, term);
            if (stop.Any(Has) || questions.Any(Has)) return "none";
            var actions = verbs.Where(v => v.Value.Any(Has)).Select(v => v.Key).ToArray();
            if (actions.Length != 1) return "none";
            string goal = actions[0];
            var tags = concepts.Where(c => c.Value.Any(Has)).Select(c => c.Key).ToArray();
            var named = observation.Items.Where(i => i.Names.Any(Has) || Has(i.Label)).ToArray();
            bool pointing = point.Any(Has);
            var options = (named.Length == 0 ? observation.Items.AsEnumerable() : named)
                .Where(i => i.Verbs.Contains(goal) && tags.All(i.Tags.Contains)).ToArray();
            if (options.Length == 0 || options.Length > 32) return "none";
            if (!pointing && tags.Length == 0 && named.Length == 0)
            {
                searchVerb = goal;
                searchIds = options.Select(i => i.Id).ToArray();
                return "search";
            }
            if (pointing && options.Length > 1)
            {
                double Score(ObservedItem i) => i.Alignment + 0.08 / (1 + i.Distance);
                var ordered = options.OrderByDescending(Score).ToArray();
                if (ordered[0].Alignment >= 0.8 && Score(ordered[0]) - Score(ordered[1]) >= 0.2)
                    options = new[] { ordered[0] };
            }
            return session.Propose(observation, goal, options.Select(i => i.Id).ToArray()) ? observation.State : "none";
        }
    }
}
