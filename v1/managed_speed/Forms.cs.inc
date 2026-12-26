        // Frozen aliases only. Calls carry their own text and cursor. No
        // command, receipt, candidate set, or frame is shared between reads.
        internal sealed class Forms
        {
            internal struct Entry
            {
                internal string Term, Id;
                internal char Kind;
                internal int Next;
            }

            readonly Entry[] entries;
            readonly int[] heads;
            readonly bool singles;

            Forms(Entry[] entries)
            {
                this.entries = entries;
                int capacity = 16;
                while (capacity < entries.Length * 2) capacity *= 2;
                heads = new int[capacity];
                // Traverse links in declaration order to preserve tied IDs.
                for (int j = entries.Length-1; j >= 0; --j)
                {
                    string word = entries[j].Term;
                    if (word.Length == 0) continue;
                    int slot = Bucket(word[0], word.Length > 1 ? word[1] : -1);
                    if (word.Length == 1) singles = true;
                    entries[j].Next = heads[slot];
                    heads[slot] = j+1;
                }
            }

            internal Forms(List<(string Alias, char Kind, string Id)> vocabulary)
                : this(vocabulary.ConvertAll(v => new Entry { Term=v.Alias, Kind=v.Kind, Id=v.Id }).ToArray()) { }

            internal Forms(List<(char role, string alias, string key)> vocabulary)
                : this(vocabulary.ConvertAll(v => new Entry { Term=v.alias, Kind=v.role, Id=v.key }).ToArray()) { }

            internal static Forms Visible(IReadOnlyList<ObservedItem> items)
            {
                int count = 0;
                for (int i = 0; i < items.Count; ++i) count += items[i].LiteralNames.Count;
                var entries = new Entry[count];
                int cursor = 0;
                for (int i = 0; i < items.Count; ++i)
                {
                    var item = items[i];
                    var names = item.LiteralNames;
                    for (int j = 0; j < names.Count; ++j)
                        entries[cursor++] = new Entry { Term=names[j], Kind=Noun, Id=item.Id };
                }
                return new Forms(entries);
            }

            int Bucket(char unit, int next) => (unit*197 + next) & (heads.Length-1);

            internal bool Contains(string word)
            {
                if (word.Length == 0) return false;
                int slot = Bucket(word[0], word.Length > 1 ? word[1] : -1);
                for (int k = heads[slot]; k != 0; k = entries[k-1].Next)
                    if (entries[k-1].Term == word) return true;
                return false;
            }

            internal Cursor Search(string line) => new Cursor(this, line);

            internal struct Cursor
            {
                readonly Forms forms;
                readonly string line;
                int link;
                bool single;
                internal Entry Match;
                internal int Start;

                internal Cursor(Forms forms, string line)
                {
                    this.forms = forms;
                    this.line = line;
                    single = false;
                    link = 0;
                    Start = -1;
                    Match = default;
                }

                internal bool MoveNext()
                {
                    while (true)
                    {
                        while (link != 0)
                        {
                            var candidate = forms.entries[link-1];
                            link = candidate.Next;
                            string term = candidate.Term;
                            if ((term.Length == 1) != single) continue;
                            int end = Start + term.Length;
                            if (end > line.Length || (end < line.Length && Word(line[end-1]) && Word(line[end])))
                                continue;
                            if (string.CompareOrdinal(line, Start, term, 0, term.Length) != 0) continue;
                            Match = candidate;
                            return true;
                        }
                        if (forms.singles && !single && Start >= 0)
                        {
                            single = true;
                            link = forms.heads[forms.Bucket(line[Start], -1)];
                        }
                        else
                        {
                            do
                            {
                                if (++Start >= line.Length) return false;
                            }
                            while (Start > 0 && Word(line[Start-1]) && Word(line[Start]));
                            single = false;
                            if (Start+1 < line.Length) link = forms.heads[forms.Bucket(line[Start], line[Start+1])];
                        }
                    }
                }
            }
        }
