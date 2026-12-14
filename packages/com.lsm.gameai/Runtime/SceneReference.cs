using System;
using System.Collections.Generic;

namespace LSM.GameAI
{
    /// <summary>One permitted choice. Each feature is a group of public synonyms.</summary>
    public sealed class SceneCandidate
    {
        public int Rank { get; }
        public int? X { get; }
        public int? Y { get; }
        internal readonly string[][] Features;
        internal readonly ReviewRequest Observation;
        internal readonly ReviewChoice Choice;

        /// <summary>Unbound rows work for Resolve only. Use SceneReference.Publish for voting.</summary>
        public SceneCandidate(int rank, string[][] features, int? x = null, int? y = null)
            : this(rank, features, x, y, null, null) { }

        internal SceneCandidate(int rank, string[][] features, int? x, int? y,
            ReviewRequest observation, ReviewChoice choice)
        {
            Rank = rank;
            X = x;
            Y = y;
            Observation = observation;
            Choice = choice;
            if (features == null || features.Length > 8) return;
            var copy = new string[features.Length][];
            for (int i = 0; i < copy.Length; i++)
            {
                var group = features[i];
                if (group == null || group.Length < 1 || group.Length > 8) return;
                copy[i] = (string[])group.Clone();
            }
            Features = copy;
        }
    }

    /// <summary>Local diagnostics. Index is zero-based in the ranked rows, or -1 on abstention.</summary>
    public sealed class SceneReferenceResult
    {
        public int Index { get; }
        public string Reason { get; }
        public string Relation { get; }
        public int Clues { get; }
        public int Matches { get; }
        public bool Immediate { get; }
        public bool Corrected { get; }
        internal int Mask { get; }

        internal SceneReferenceResult(string reason, string relation = "", int mask = 0,
            int clues = 0, bool immediate = false, bool corrected = false)
        {
            int index = -1, count = 0;
            for (int i = 0; i < 8; i++)
                if ((mask & (1 << i)) != 0) { index = i; count++; }
            Matches = count;
            Mask = mask;
            Index = count == 1 && reason == "" ? index : -1;
            Reason = reason != "" ? reason : count == 1 ? "match" : count > 1 ? "ambiguous" : "no_match";
            Relation = relation;
            Clues = clues;
            Immediate = immediate;
            Corrected = corrected;
        }
    }

    /// <summary>Optional local evidence for a host-gated turn. No action inference, history or I/O.</summary>
    public static class SceneReference
    {
        /// <summary>Bind to the exact public request and choice. Republish on every observation.</summary>
        public static SceneCandidate Publish(ReviewRequest current, ReviewChoice choice,
            string[][] features, int? x = null, int? y = null)
        {
            if (current == null || choice == null || !Coordinates(x, y)) return null;
            foreach (var offer in current.Choices)
            {
                if (offer != choice) continue;
                var row = new SceneCandidate(choice.Rank, features, x, y, current, choice);
                if (row.Features == null) return null;
                foreach (var group in row.Features)
                    if (Array.IndexOf(group, null) >= 0) return null;
                return row;
            }
            return null;
        }

        static bool Coordinates(int? x, int? y) => !x.HasValue && !y.HasValue ||
            x >= -32767 && x <= 32767 && y >= -32767 && y <= 32767;

        /// <summary>Recompute from the complete public text. Null means ask or abstain.</summary>
        public static ReviewVote Vote(ReviewRequest current, SceneCandidate[] ranked,
            string[] nouns, string[] actionPrefixes = null)
        {
            if (current == null || ranked == null || current.Choices.Count != ranked.Length ||
                ReviewProtocol.Encode(current) == null) return null;
            foreach (var choice in current.Choices)
            {
                var row = ranked[choice.Rank - 1];
                if (row == null || row.Observation != current || row.Choice != choice) return null;
            }
            var result = Resolve(current.Text, ranked, nouns, actionPrefixes);
            if (result.Index < 0) return null;
            var scores = new int[ranked.Length];
            for (int i = 0; i < scores.Length; i++)
                if (current.Choices[i].Rank == result.Index + 1) scores[i] = 10000;
            return new ReviewVote(current, "scene_reference", scores, 10000, 10000);
        }

        // E precedes an anchor, Z follows it, M compares the filtered target set.
        // Words outside the grammar must be public terms from this observation.
        static readonly Dictionary<string, string> Syntax = Grammar();

        static Dictionary<string, string> Grammar()
        {
            var table = new Dictionary<string, string>(StringComparer.Ordinal);
            string[] rules =
            {
                "PAD|the|this|that|a|an|one|的|那|这|个|一|枚|件|只|颗",
                "AND|and|且|并且|又", "WITH|和|与|跟", "AT|在|位于|夹在",
                "PROPERTY|with|带有|带|有",
                "STEP|immediately|directly|just|one cell|one step|正|一格",
                "NO|no", "CHANGE|actually|i mean|scratch that|不对|我是说|改成|改为|换成",
                "NOT|not|不是|不要|别选", "BUT|but|而是|是|要", "EXCEPT|instead of",
                "E_left|left of|to the left of|on the left of",
                "E_right|right of|to the right of|on the right of",
                "E_above|above|over", "E_below|below|under|beneath",
                "E_diagonal|diagonal to|diagonal from|diagonally opposite|diagonally across from|diagonally from",
                "E_adjacent|next to|adjacent to|beside", "E_between|between",
                "Z_left|左|左边|左侧|左面|左方", "Z_right|右|右边|右侧|右面|右方",
                "Z_above|上|上方|上面|上边", "Z_below|下|下方|下面|下边",
                "Z_diagonal|对角|斜对角|对角线|呈对角", "Z_adjacent|旁边|相邻|紧邻", "Z_between|之间|中间",
                "M_leftmost|leftmost|left-most|far left|on the far left|最左边|最左侧|最左|最靠左",
                "M_rightmost|rightmost|right-most|far right|on the far right|最右边|最右侧|最右|最靠右",
                "M_topmost|topmost|top-most|uppermost|最上面|最上方|最上边|最上",
                "M_bottommost|bottommost|bottom-most|lowermost|最下面|最下方|最下边|最下"
            };
            foreach (string rule in rules)
            {
                var terms = rule.Split('|');
                for (int i = 1; i < terms.Length; i++) table.Add(Key(terms[i]), terms[0]);
            }
            return table;
        }

        // ASCII words stay whole. Han characters allow longest matching without spaces.
        static List<string> Words(string text, int limit)
        {
            if (string.IsNullOrEmpty(text) || text.Length > limit) return null;
            var words = new List<string>();
            int start = -1;
            for (int i = 0; i <= text.Length; i++)
            {
                char c = i < text.Length ? text[i] : ' ';
                if (c >= 'A' && c <= 'Z' || c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '-')
                {
                    if (start < 0) start = i;
                    continue;
                }
                if (start >= 0)
                {
                    string word = text.Substring(start, i - start);
                    words.Add(word == "A" ? word : word.ToLowerInvariant());
                    start = -1;
                }
                if (c == ' ' || c == '\u3000') continue;
                if (c >= '\u3400' && c <= '\u4dbf' || c >= '\u4e00' && c <= '\u9fff') words.Add(c.ToString());
                else if (c == ',' || c == '，' || c == '—' || c == '、') words.Add(",");
                else if (c == '.' || c == '。' || c == '!' || c == '！') words.Add(".");
                else return null;
            }
            return words;
        }

        static string Key(string term)
        {
            var words = Words(term, 48);
            if (words == null || words.Count < 1 || words.Count > 16 || words.Contains(",") ||
                words.Contains(".")) return null;
            return string.Join(" ", words);
        }

        sealed class Vocabulary
        {
            readonly Dictionary<string, string> tokens = new Dictionary<string, string>(Syntax, StringComparer.Ordinal);
            internal readonly Dictionary<string, int> Masks = new Dictionary<string, int>(StringComparer.Ordinal);

            internal bool Register(string[] names, string role, int bit = 0)
            {
                if (names == null || names.Length > 16) return false;
                foreach (var name in names)
                {
                    string key = Key(name);
                    if (key == null) return false;
                    string value = bit == 0 ? role : key;
                    if (tokens.TryGetValue(key, out string other) && other != value) return false;
                    tokens[key] = value;
                    if (bit == 0) continue;
                    Masks.TryGetValue(key, out int mask);
                    Masks[key] = mask | bit;
                }
                return true;
            }

            internal List<string> Scan(List<string> words)
            {
                var result = new List<string>();
                for (int i = 0; i < words.Count;)
                {
                    if (words[i] == ",") { result.Add(","); i++; continue; }
                    string key = "", found = null;
                    int end = i;
                    for (int j = i; j < Math.Min(i + 16, words.Count); j++)
                    {
                        key += (j == i ? "" : " ") + words[j];
                        if (tokens.TryGetValue(key, out string value)) { found = value; end = j + 1; }
                    }
                    // Preserve an explicitly published letter A. Otherwise it is an article.
                    if (found == null && words[i] == "A") { found = "PAD"; end = i + 1; }
                    if (found == null) return null;
                    result.Add(found);
                    i = end;
                }
                return result;
            }
        }

        /// <summary>Rows must be ordered by ephemeral rank. X increases right, Y increases down.</summary>
        public static SceneReferenceResult Resolve(string phrase, SceneCandidate[] ranked,
            string[] nouns, string[] actionPrefixes = null)
        {
            var words = Words(phrase, 256);
            if (words == null || words.Count == 0) return new SceneReferenceResult("invalid_text");
            if (words[words.Count - 1] == ".") words.RemoveAt(words.Count - 1);
            if (ranked == null || ranked.Length < 1 || ranked.Length > 8) return new SceneReferenceResult("invalid_rows");
            var vocabulary = new Vocabulary();
            if (!vocabulary.Register(nouns, "PAD") ||
                actionPrefixes != null && !vocabulary.Register(actionPrefixes, "ACTION"))
                return new SceneReferenceResult("invalid_vocabulary");
            for (int i = 0; i < ranked.Length; i++)
            {
                var row = ranked[i];
                if (row == null || row.Rank != i + 1 || row.Features == null || !Coordinates(row.X, row.Y))
                    return new SceneReferenceResult("invalid_rows");
                foreach (var group in row.Features)
                    if (!vocabulary.Register(group, "", 1 << i)) return new SceneReferenceResult("invalid_vocabulary");
            }
            var tokens = vocabulary.Scan(words);
            if (tokens == null) return new SceneReferenceResult("unknown_word");
            return new Reader(vocabulary, ranked).Read(tokens);
        }

        sealed class Reader
        {
            readonly Vocabulary vocabulary;
            readonly SceneCandidate[] rows;

            internal Reader(Vocabulary vocabulary, SceneCandidate[] ranked)
            {
                this.vocabulary = vocabulary;
                rows = ranked;
            }

            internal SceneReferenceResult Read(List<string> words)
            {
                if (words.Count > 0 && words[0] == "ACTION") words.RemoveAt(0);
                bool negative = words.Count > 0 && words[0] == "NOT";
                if (negative) words.RemoveAt(0);
                int split = negative ? words.FindIndex(t => t == "BUT" || t == ",")
                    : words.FindIndex(t => t == "CHANGE" || t == "NO" || t == "EXCEPT" || t == "NOT");
                if (split < 0) return negative ? new SceneReferenceResult("incomplete") : Clause(words, false);
                bool reverse = words[split] == "EXCEPT" || words[split] == "NOT";
                // "Red, no blue" may exclude blue. Only a delimited "no" replaces the target.
                if (words[split] == "NO" && (split == 0 || words[split - 1] != "," ||
                    split + 1 >= words.Count || words[split + 1] != ",")) return new SceneReferenceResult("incomplete");
                if (!negative && words[split] == "NOT" && (split < 1 || words[split - 1] != ","))
                    return new SceneReferenceResult("incomplete");
                int left = split, right = split + 1;
                if (left > 0 && words[left - 1] == ",") left--;
                if (negative && right < words.Count && words[right] == "BUT") right++;
                if (right < words.Count && words[right] == ",") right++;
                var first = words.GetRange(0, left);
                var second = words.GetRange(right, words.Count - right);
                if (second.Count > 0 && second[0] == "ACTION") second.RemoveAt(0);
                var discarded = Clause(reverse ? second : first, false);
                if (discarded.Reason != "match" && discarded.Reason != "ambiguous")
                    return new SceneReferenceResult("invalid_correction");
                var answer = Clause(reverse ? first : second, true);
                if ((negative || reverse) && answer.Index >= 0 && (discarded.Mask & (1 << answer.Index)) != 0)
                    return new SceneReferenceResult("conflict");
                return answer;
            }

            // A description is the intersection of all its named features. Never default to rank one.
            int Describe(List<string> words, ref int clues)
            {
                int mask = (1 << rows.Length) - 1;
                bool pending = false, seen = false;
                foreach (string word in words)
                {
                    if (word == "PAD") continue;
                    if (word == "AND" || word == "WITH" || word == "," || word == "PROPERTY")
                    {
                        if (pending || !seen && word != "PROPERTY") return -1;
                        pending = true;
                        continue;
                    }
                    if (!vocabulary.Masks.TryGetValue(word, out int feature)) return -1;
                    mask &= feature;
                    clues++;
                    pending = false;
                    seen = true;
                }
                return pending ? -1 : mask;
            }

            static bool Spatial(string token) => token.Length > 2 && token[1] == '_' &&
                (token[0] == 'E' || token[0] == 'Z' || token[0] == 'M');

            SceneReferenceResult Clause(List<string> words, bool corrected)
            {
                int pos = words.FindIndex(Spatial);
                if (pos >= 0 && words.FindLastIndex(Spatial) != pos) return new SceneReferenceResult("conflict");
                string op = pos < 0 ? "" : words[pos];
                string relation = pos < 0 ? "attribute" : op.Substring(2);
                int clues = 0;
                bool step = false;
                SceneReferenceResult Result(string reason, int mask = 0) =>
                    new SceneReferenceResult(reason, relation, mask, clues, step, corrected);
                var target = words;
                var anchors = new List<string>();
                if (pos >= 0)
                {
                    int start = pos, end = pos + 1;
                    if (start > 0 && words[start - 1] == "STEP") { start--; step = true; }
                    if (op[0] == 'Z' && end < words.Count && words[end] == "STEP") { end++; step = true; }
                    if (step && (op[0] == 'M' || relation == "between")) return Result("conflict");
                    var before = words.GetRange(0, start);
                    var after = words.GetRange(end, words.Count - end);
                    if (op[0] == 'M') { target = before; target.AddRange(after); }
                    else if (op[0] == 'E') { target = before; anchors = after; }
                    else
                    {
                        int at = before.FindIndex(t => t == "AT" ||
                            (t == "WITH" && (relation == "diagonal" || relation == "adjacent")));
                        anchors = before.GetRange(at + 1, before.Count - at - 1);
                        target = at < 0 ? after : before.GetRange(0, at);
                        if (at >= 0) target.AddRange(after);
                    }
                }
                int candidates = Describe(target, ref clues);
                if (candidates < 0 || pos < 0 && clues == 0) return Result("incomplete");
                if (pos < 0) return Result("", candidates);
                foreach (var row in rows)
                    if (!row.X.HasValue) return Result("missing_geometry");
                for (int i = 0; i < rows.Length; i++)
                    for (int j = 0; j < i; j++)
                        if (rows[i].X == rows[j].X && rows[i].Y == rows[j].Y) return Result("duplicate_cell");
                if (op[0] == 'M') return Result("", Extreme(candidates, relation));
                var other = new List<string>();
                if (relation == "between")
                {
                    int join = anchors.FindIndex(t => t == "AND" || t == "WITH");
                    if (join < 0 || join != anchors.FindLastIndex(t => t == "AND" || t == "WITH"))
                        return Result("conflict");
                    other = anchors.GetRange(join + 1, anchors.Count - join - 1);
                    anchors.RemoveRange(join, anchors.Count - join);
                }
                int a = Anchor(anchors, ref clues);
                int b = relation == "between" ? Anchor(other, ref clues) : a;
                if (a == -1 || b == -1) return Result("missing_anchor");
                if (a < 0 || b < 0) return Result("ambiguous_anchor");
                if (relation == "between" && a == b) return Result("conflict");
                int survivors = 0;
                for (int i = 0; i < rows.Length; i++)
                    if ((candidates & (1 << i)) != 0 && i != a && i != b &&
                        Relative(rows[i], rows[a], rows[b], relation, step)) survivors |= 1 << i;
                return Result("", survivors);
            }

            int Anchor(List<string> words, ref int clues)
            {
                int previous = clues;
                int mask = Describe(words, ref clues);
                if (mask <= 0 || clues == previous) return -1;
                if ((mask & (mask - 1)) != 0) return -2;
                int index = 0;
                while ((mask >>= 1) != 0) index++;
                return index;
            }

            int Extreme(int candidates, string relation)
            {
                int best = int.MinValue, winners = 0;
                for (int i = 0; i < rows.Length; i++)
                {
                    if ((candidates & (1 << i)) == 0) continue;
                    int score = relation == "leftmost" ? -rows[i].X.Value :
                        relation == "rightmost" ? rows[i].X.Value :
                        relation == "topmost" ? -rows[i].Y.Value : rows[i].Y.Value;
                    if (score > best) { winners = 0; best = score; }
                    if (score == best) winners |= 1 << i;
                }
                return winners;
            }

            static bool Relative(SceneCandidate row, SceneCandidate a, SceneCandidate b, string relation, bool step)
            {
                long x = row.X.Value - a.X.Value, y = row.Y.Value - a.Y.Value;
                if (step && Math.Max(Math.Abs(x), Math.Abs(y)) != 1) return false;
                switch (relation)
                {
                    case "above": return x == 0 && y < 0;
                    case "below": return x == 0 && y > 0;
                    case "left": return x < 0 && y == 0;
                    case "right": return x > 0 && y == 0;
                    case "diagonal": return Math.Abs(x) == Math.Abs(y);
                    case "adjacent": return Math.Abs(x) + Math.Abs(y) == 1;
                    case "between":
                        long dx = row.X.Value - b.X.Value, dy = row.Y.Value - b.Y.Value;
                        return x * dy == y * dx && x * dx + y * dy < 0;
                    default: return false;
                }
            }
        }
    }
}
