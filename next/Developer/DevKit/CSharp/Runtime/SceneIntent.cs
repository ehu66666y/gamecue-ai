using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI
{
    /// <summary>A speech estimate only. Margin is a score gap, not a probability or an authorization.</summary>
    public readonly struct SceneHint
    {
        public string Role { get; }
        public float Margin { get; }
        public string Reference { get; }

        internal SceneHint(string role, int margin, string reference)
        {
            Role = role;
            Margin = (float)margin / SceneData.Quantum;
            Reference = reference;
        }
    }

    /// <summary>Pure CPU, no I/O. Use Inspect for debugging or suggested dialogue. Give control to ScopedTurns.</summary>
    public static class SceneIntent
    {
        static readonly Regex Tokenizer = new Regex(SceneData.Token, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(25));
        static readonly Regex Spaces = new Regex(@"\s+", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(25));
        static readonly Node Root = new Node();
        static readonly Dictionary<string, Regex> Checks = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly Dictionary<string, Regex> Ascii = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly Dictionary<string, Regex> NonLatin = new Dictionary<string, Regex>(StringComparer.Ordinal);
        static readonly string[] Names = new string[SceneData.Fields.Length];

        sealed class Node
        {
            internal readonly Dictionary<string, Node> Next = new Dictionary<string, Node>(StringComparer.Ordinal);
            internal sbyte[] Concept;
        }

        static SceneIntent()
        {
            Regex Compile(string pattern) => new Regex(pattern, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(25));
            foreach (var rule in SceneData.Checks)
            {
                var regex = Compile(rule.pattern);
                Checks.Add(rule.name, regex);
                NonLatin.Add(rule.name, rule.split > 0 ? Compile(rule.pattern.Substring(0, rule.split - 1)) : regex);
                Ascii.Add(rule.name, rule.split > 0 ? Compile(rule.pattern.Substring(rule.split)) : regex);
            }
            foreach (var pair in SceneData.Words)
            {
                Node current = Root;
                foreach (string term in pair.Key.Split(' '))
                {
                    if (!current.Next.TryGetValue(term, out Node child))
                        current.Next.Add(term, child = new Node());
                    current = child;
                }
                current.Concept = pair.Value;
            }
            for (int i = 0; i < Names.Length; ++i)
            {
                string t = SceneData.Fields[i];
                Names[i] = t == "red" || t == "blue" ? "colour" : t == "left" || t == "right" ? "side" : t;
            }
        }

        public static string ModelDigest => SceneData.Digest;
        public static void Warmup() { _ = Inspect("hello"); }

        public static SceneHint Inspect(string input)
        {
            if (!Rules.PlainLine(input, 256)) return new SceneHint("invalid", 0, "clarify");
            if (input.IndexOf("  ", StringComparison.Ordinal) >= 0 || input.Any(c => c != ' ' && char.IsWhiteSpace(c)))
            {
                try { input = Spaces.Replace(input, " "); }
                catch (RegexMatchTimeoutException) { return new SceneHint("invalid", 0, "clarify"); }
            }
            var text = input.Trim().ToLowerInvariant().Replace('’', '\'').Replace('‘', '\'')
                .Replace("dont ", "don't ").Replace("cant ", "can't ").Replace("i'ma ", "i will ")
                .Replace("plz", "please").Replace("i ll ", "i'll ");
            var tokens = new List<string>();
            var features = new HashSet<string>(StringComparer.Ordinal);
            string prior = "^";
            try
            {
                foreach (Match part in Tokenizer.Matches(text))
                {
                    string word = part.Value;
                    tokens.Add(word);
                    features.Add(word);
                    features.Add(prior + " " + word);
                    prior = word;
                }
            }
            catch (RegexMatchTimeoutException)
            {
                return new SceneHint("invalid", 0, "clarify");
            }
            features.Add(prior + " $");
            var first = new int[Names.Length];
            var last = new int[Names.Length];
            int pos = 0;
            string before = "^";
            prior = "^";
            for (int i = 0; i < tokens.Count;)
            {
                Node node = Root;
                sbyte[] found = null;
                int next = i + 1;
                for (int j = i; j < Math.Min(tokens.Count, i + SceneData.Max); j++)
                {
                    if (!node.Next.TryGetValue(tokens[j], out node)) break;
                    if (node.Concept == null) continue;
                    found = node.Concept;
                    next = j + 1;
                }
                i = next;
                if (found == null) continue;
                foreach (int key in found)
                {
                    if (key < 0 || Names[key] == "filler") continue;
                    ++pos;
                    if (first[key] == 0) first[key] = pos;
                    last[key] = pos;
                    string word = Names[key];
                    features.Add("#" + word);
                    features.Add("#" + prior + " " + word);
                    features.Add("~" + before + " " + word);
                    before = prior;
                    prior = word;
                }
            }
            features.Add("#" + prior + " $");
            var scores = new int[SceneData.Width];
            foreach (string feature in features)
            {
                if (!SceneData.Features.TryGetValue(feature, out var weights)) continue;
                for (int i = 0; i < weights.Length; i++) scores[i] += weights[i];
            }
            int winner = 0, second = int.MinValue;
            for (int i = 1; i < SceneData.Labels.Length; ++i)
            {
                if (scores[i] > scores[winner])
                {
                    second = scores[winner];
                    winner = i;
                }
                else if (scores[i] > second) second = scores[i];
            }
            int diff = scores[winner] - second;
            string role = SceneData.Labels[winner];
            string reference = SceneData.Resolve(role, diff, first, last, scores);
            try
            {
                var rules = text.All(c => c <= 127) ? Ascii : text.Any(c => c >= 'a' && c <= 'z') ? Checks : NonLatin;
                byte[] gate = SceneData.Candidates(text);
                reference = SceneData.Focus(reference, role, diff, first, last, scores, text, rules, gate);
                reference = SceneData.Guard(reference, diff, text, rules, gate);
                return new SceneHint(role, diff, SceneData.Compose(reference, role, diff, first, last, scores, text, rules, gate));
            }
            catch (RegexMatchTimeoutException)
            {
                return new SceneHint("invalid", 0, "clarify");
            }
        }
    }

    public sealed partial class ScopedTurns
    {
        // A live input invalidates the previous confirmation before classification.
        // No general text model and no remote reviewer participates in this path.
        ScopedTurn AskScene(string input, TurnContext context, long tick)
        {
            bool running = receipt?.State == "running";
            if (running) Release();
            else if (receipt?.State == "preview")
            {
                string verb = offerVerb ?? receipt.Verb;
                var ids = offerIds ?? receipt.Options;
                if (!Offer(context, tick, verb, ids.ToArray())) return Stale();
            }
            SceneHint hint = SceneIntent.Inspect(input);
            string key = hint.Reference;
            if (key == "cancel")
            {
                Release();
                return Reply("cancel", "withdrawn");
            }
            if (running) return Reply("clarify", "interrupted");
            if (key == "none") return Reply("none", "not_addressed");
            if (key == "clarify") return Reply("clarify", hint.Role == "invalid" ? "invalid_input" : "ambiguous");
            if (key == "breakfast" || key == "forecast" || key == "joke" || key == "hello" || key == "unknown")
                return Reply("aside", "conversation", GroundedAnswer(input, context.Actor, key == "unknown" ? "" : key));

            string action = key == "exit" ? "visit" : key == "wood" ? "light" : "bring";
            if (action == "bring" && receipt?.Verb != action)
                return Reply("clarify", "no_offer");
            var pool = Allowed(context, action);
            string id = action != "bring" ? (pool.Length == 1 ? pool[0].Id : "") :
                SceneTarget(key, context, pool);
            if (id.Length == 0) return Reply("clarify", "tied_or_missing");
            if (receipt?.Verb != action && !Offer(context, tick, action, pool.Select(i => i.Id).ToArray()))
                return Reply("clarify", "unavailable");
            if (!receipt.Options.Contains(id)) return Reply("clarify", "outside_offer");
            return Choose(id, action == "bring" ? "current_scene" : "live_verb");
        }

        static string SceneTarget(string key, TurnContext context, ObservedItem[] pool)
        {
            bool invert = key.StartsWith("!", StringComparison.Ordinal);
            if (invert && pool.Length != 2) return "";
            if (invert) key = key.Substring(1);
            string target;
            if (key == "red" || key == "blue")
            {
                string[] terms = key == "red" ? new[] { "red", "红", "红色", "scarlet" } : new[] { "blue", "蓝", "蓝色" };
                var matches = pool.Where(i => i.Names.Concat(new[] { i.Label }).Any(n =>
                    terms.Contains(n, StringComparer.OrdinalIgnoreCase))).ToArray();
                if (matches.Length != 1) return "";
                target = matches[0].Id;
            }
            else
            {
                if (pool.Length < 2) return "";
                if (key.EndsWith("_cost", StringComparison.Ordinal))
                {
                    if (!context.EffortByDistance) return "";
                    key = key.Replace("_cost", "_near");
                }
                bool player = key == "player_near" || key == "player_far";
                bool side = key == "left" || key == "right";
                if (!side && !player && key != "actor_near" && key != "actor_far") return "";
                var axis = player ? context.PlayerDistances : side ? context.Horizontal : null;
                if (axis != null && pool.Any(i => !axis.ContainsKey(i.Id))) return "";
                float sign = key == "right" || key.EndsWith("_far", StringComparison.Ordinal) ? -1 : 1;
                float Rank(ObservedItem i) => sign * (axis == null ? i.Distance : axis[i.Id]);
                var pair = pool.OrderBy(Rank).Take(2).ToArray();
                if (Rank(pair[1]) - Rank(pair[0]) <= 0.001f) return "";
                target = pair[0].Id;
            }
            return invert ? pool.First(i => i.Id != target).Id : target;
        }
    }
}
