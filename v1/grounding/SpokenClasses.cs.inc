            : this(publicNouns, sharedNicknames, EmptyClasses) {}

        static readonly IDictionary<string,string> EmptyClasses = new Dictionary<string,string>();
        readonly Dictionary<string,string> classTags;
        readonly List<string> classForms;
        internal bool HasSpokenClasses => classTags != null;
        internal bool GroupAlias(string head) => Count <= 256 && head.Length > 0 &&
            !requireFullName.Contains(head) && Longest(head,0) == head;
        internal string SpokenTag(string noun) =>
            classTags != null && classTags.TryGetValue(noun, out var tag) ? tag : "";

        // Veto-only, after a full spatial parse failed. An earlier reading of
        // "left" must not silently discard the user's comparison class.
        internal bool MentionsClass(string marked)
        {
            foreach (string term in classForms)
            {
                bool english = Word(term[0]);
                for (int i = marked.IndexOf(term,StringComparison.Ordinal); i >= 0;
                     i = marked.IndexOf(term,i+1,StringComparison.Ordinal))
                {
                    int end = i + term.Length;
                    if (!english || (i == 0 || !Word(marked[i-1])) &&
                        (end == marked.Length || !Word(marked[end]))) return true;
                }
            }
            return false;
        }

        // Keep the optional grammar out of the normal glossary startup path.
        static class ClassWords
        {
            internal static readonly System.Text.RegularExpressions.Regex Allowed =
                new System.Text.RegularExpressions.Regex(@alias@,
                    System.Text.RegularExpressions.RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));
        }

        static string PluralClass(string term)
        {
            if (term.EndsWith("y",StringComparison.Ordinal) && "aeiou".IndexOf(term[term.Length-2]) < 0)
                return term.Substring(0,term.Length-1) + "ies";
            return term + (term.EndsWith("x",StringComparison.Ordinal) || term.EndsWith("s",StringComparison.Ordinal) ||
                term.EndsWith("ch",StringComparison.Ordinal) || term.EndsWith("sh",StringComparison.Ordinal) ? "es" : "s");
        }

        Dictionary<string,string> CopyClasses(IDictionary<string,string> spokenClasses, out List<string> forms)
        {
            forms = null;
            if (spokenClasses.Count == 0) return null;
            forms = new List<string>(spokenClasses.Count*2);
            var copy = new Dictionary<string,string>(StringComparer.Ordinal);
            foreach (var pair in spokenClasses)
            {
                string raw = pair.Key;
                if (copy.Count >= 256 || String.IsNullOrWhiteSpace(raw) || raw.Length > 64 || Forbidden(raw))
                    throw new ArgumentException("Invalid class alias.", nameof(spokenClasses));
                string term = Fold(raw);
                if (!ClassWords.Allowed.IsMatch(term) || Longest(term,0) == term || copy.ContainsKey(term))
                    throw new ArgumentException("Invalid or ambiguous class alias.", nameof(spokenClasses));
                Rules.Identifier(pair.Value,64,nameof(spokenClasses));
                copy.Add(term,pair.Value);
                forms.Add(term);
                if (Word(term[0])) forms.Add(PluralClass(term));
            }
            return copy;
        }

        /// <summary>
        /// Copy up to 256 localized spatial noun phrases and their case-sensitive observation tags.
        /// Class aliases never become public object names and cannot identify an instance on their own.
        /// </summary>
        public SpeechGlossary(IEnumerable<string> publicNouns, IEnumerable<string> sharedNicknames,
            IDictionary<string,string> spokenClasses)
