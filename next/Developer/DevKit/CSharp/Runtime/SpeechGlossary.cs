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

        readonly HashSet<string> requireFullName = new HashSet<string>(StringComparer.Ordinal);

        public SpeechGlossary(IEnumerable<string> publicNouns) : this(publicNouns, Array.Empty<string>()) {}

        /// <summary>
        /// An optional subset of publicly known terms which must never identify an
        /// object by themselves. A matching longer public name takes precedence.
        /// The policy is copied at construction and only removes proposals.
        /// </summary>
        public SpeechGlossary(IEnumerable<string> publicNouns, IEnumerable<string> sharedNicknames)
        {
            if (publicNouns == null) throw new ArgumentNullException(nameof(publicNouns));
            int given = 0;
            foreach (string original in publicNouns)
            {
                if (++given > 4096 || String.IsNullOrWhiteSpace(original) || original.Length > 96)
                    throw new ArgumentException("Provide at most 4096 public nouns of 1-96 UTF-16 units.");
                if (Forbidden(original))
                    throw new ArgumentException("Invalid control or separator in public noun.");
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
                if (node.Term == null)
                {
                    ++Count;
                    if (Count<=256) directedTerms.Add(term);
                }
                node.Term = term;
            }
            if (Count == 0) throw new ArgumentException("Provide a public noun or disable this option.");
            if (sharedNicknames == null) throw new ArgumentNullException(nameof(sharedNicknames));
            int index = 0;
            foreach (var raw in sharedNicknames)
            {
                if (++index > 4096 || String.IsNullOrWhiteSpace(raw) || raw.Length > 96 || Forbidden(raw))
                    throw new ArgumentException("Invalid public nickname.");
                var term = Fold(raw);
                var n = root;
                foreach (char ch in term)
                {
                    if (n.Next == null || !n.Next.TryGetValue(ch,out var child))
                        throw new ArgumentException("Nickname outside the public vocabulary.");
                    n = child;
                }
                if (n.Term == null) throw new ArgumentException("Nickname is not a complete public term.");
                requireFullName.Add(term);
            }
        }

        static bool Forbidden(string text)
        {
            foreach (char c in text)
                if (Char.IsControl(c) || c == 0x2028 || c == 0x2029 || (c >= 0xe000 && c <= 0xe002))
                    return true;
            return false;
        }

        internal static string Fold(string s) => CommandLanguage.Normalize(s);

        internal bool ClassPrefix(string noun)
        {
            if (noun.Length < 2) return false;
            var node = root;
            foreach (char c in noun)
                if (node.Next == null || !node.Next.TryGetValue(c,out node)) return false;
            return node.Next != null && (!Word(noun[noun.Length-1]) || node.Next.ContainsKey(' '));
        }

        static bool Word(char c) => (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_';

        /// <summary>Fail closed on bad input. Check a bounded host frame after a proposed action.</summary>
        internal string Longest(string line, int start)
        {
            if (start > 0 && Word(line[start-1]) && Word(line[start])) return null;
            var node = root;
            string best = null;
            for (int i = start; i < line.Length && node.Next != null; ++i)
            {
                if (!node.Next.TryGetValue(line[i], out var next)) break;
                node = next;
                if (node.Term != null && (i+1 == line.Length || !Word(line[i]) || !Word(line[i+1])))
                    best = node.Term;
            }
            return best;
        }

        public bool Missing(string input, TurnContext frame)
        {
            if (String.IsNullOrWhiteSpace(input) || input.Length > 256 || frame == null || Forbidden(input)) return true;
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
                if (requireFullName.Count > 0 && requireFullName.Contains(best)) return true;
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
                        foreach (var term in item.PublicNames) visible.Add(term);
                    }
                }
                if (!visible.Contains(best)) return true;
                start += best.Length;
            }
            return false;
        }
        // Veto only. No labels or instance identifiers leave the glossary.
        // An off-screen term with the same modifier must not make the
        // remaining candidate appear unique. Bound the traversal as well.
        readonly List<string> directedTerms = new List<string>();
        internal bool DirectedHead(string head,IReadOnlyList<string> names)
        {
            if (Count>256 || head=="" || requireFullName.Contains(head)) return false;
            string suffix=Word(head[0]) ? " "+head : head;
            foreach (string term in directedTerms)
            {
                if (term==head || !term.EndsWith(suffix,StringComparison.Ordinal)) continue;
                bool known=false;
                foreach (string name in names)
                    if (term==name) { known=true; break; }
                if (!known) return false;
            }
            return true;
        }

        internal bool ConfirmsPrefix(string prefix, IReadOnlyList<string> names)
        {
            Node node=root;
            foreach (char c in prefix)
                if (node.Next==null || !node.Next.TryGetValue(c,out node)) return false;
            var pending=new Stack<Node>();
            pending.Push(node);
            int seen=0, complete=0;
            while (pending.Count>0)
            {
                var current=pending.Pop();
                if (++seen>256) return false;
                if (current.Term!=null)
                {
                    bool matched=false;
                    foreach (string entry in names)
                        if (entry==current.Term) { matched=true; break; }
                    if (!matched || requireFullName.Contains(current.Term)) return false;
                    ++complete;
                }
                if (current.Next!=null)
                {
                    if (current.Next.Count+pending.Count+seen>256) return false;
                    foreach (var child in current.Next.Values) pending.Push(child);
                }
            }
            return complete>0;
        }
    }
}
