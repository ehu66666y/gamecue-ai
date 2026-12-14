using System;
using System.Collections.Generic;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// Optional public noun list, shared by readers of the same language/domain.
    /// Stores no instance IDs, permissions, coordinates, message history or live frame.
    /// A matching term can only veto a proposal. It can never nominate a target.
    /// </summary>
    public sealed class SpeechGlossary
    {
        sealed class Node
        {
            public Dictionary<char, Node> Next;
            public string Term;
        }

        readonly Node root = new Node();
        public int Count { get; private set; }

        public SpeechGlossary(IEnumerable<string> publicNouns)
        {
            if (publicNouns == null) throw new ArgumentNullException(nameof(publicNouns));
            int given = 0;
            foreach (string original in publicNouns)
            {
                if (++given > 4096 || String.IsNullOrWhiteSpace(original) || original.Length > 96)
                    throw new ArgumentException("Provide at most 4096 public nouns of 1-96 UTF-16 units.");
                string term = Fold(original);
                foreach (char c in term)
                    if (Char.IsControl(c) || (c >= '\ue000' && c <= '\ue002'))
                        throw new ArgumentException("Control and marker characters are not noun labels.");
                var node = root;
                foreach (char c in term)
                {
                    if (node.Next == null) node.Next = new Dictionary<char,Node>();
                    if (!node.Next.TryGetValue(c,out var next))
                        node.Next[c] = next = new Node();
                    node = next;
                }
                if (node.Term == null) ++Count;
                node.Term = term;
            }
            if (Count == 0) throw new ArgumentException("Provide a public noun or disable this option.");
        }

        static string Fold(string s)
        {
            var text = s.Trim().ToLowerInvariant().Replace('’','\'').Replace('‘','\'')
                .Replace('，',',').Replace('、',',').Replace('。','.').Replace('！','!')
                .Replace('？','?').Replace('　',' ').Replace('；',';').Replace('：',':');
            while (text.Contains("  ")) text = text.Replace("  "," ");
            return text;
        }

        static bool Word(char c) => (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_';

        /// <summary>Fail closed on bad input. Check a bounded host frame after a proposed action.</summary>
        public bool Missing(string input, TurnContext frame)
        {
            if (String.IsNullOrWhiteSpace(input) || input.Length > 256 || frame == null) return true;
            var line = Fold(input);
            HashSet<string> visible = null;
            for (int start=0; start<line.Length;)
            {
                if (start>0 && Word(line[start-1]) && Word(line[start])) { ++start; continue; }
                Node node = root;
                string best = null;
                for (int i=start; i<line.Length && node.Next!=null; ++i)
                {
                    if (!node.Next.TryGetValue(line[i],out var next)) break;
                    node = next;
                    if (node.Term!=null && (i+1==line.Length || !Word(line[i]) || !Word(line[i+1])))
                        best=node.Term;
                }
                if (best == null) { ++start; continue; }
                if (visible == null)
                {
                    bool exact = false;
                    foreach (var item in frame.Items)
                    {
                        if (item.Label == best) { exact = true; break; }
                        foreach (var alias in item.Names)
                            if (alias == best) { exact = true; break; }
                        if (exact) break;
                    }
                    if (exact) { start += best.Length; continue; }
                    visible = new HashSet<string>(StringComparer.Ordinal);
                    foreach (var item in frame.Items)
                    {
                        visible.Add(Fold(item.Label));
                        foreach (var name in item.Names) visible.Add(Fold(name));
                    }
                }
                if (!visible.Contains(best)) return true;
                start += best.Length;
            }
            return false;
        }
    }
}
