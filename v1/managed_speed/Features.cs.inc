    // Immutable local indexes over the validated coefficient tables.
    // A token is compared directly with the corresponding part of the line.
    internal sealed class SpeechFeatures
    {
        const long Block = 1L << 36;
        readonly byte[] bytes;
        readonly int scale;
        readonly long[] keys;
        readonly int[] offsets;
        readonly string[] terms;
        readonly int[] codes;

        static int Size(int count)
        {
            int size = 2;
            while (size < count + count/2) size <<= 1;
            return size;
        }

        internal SpeechFeatures(Dictionary<string,int> vocabulary, Dictionary<long,int> weights,
            byte[] bytes, int scale)
        {
            this.bytes = bytes;
            this.scale = scale;
            keys = new long[Size(weights.Count)];
            offsets = new int[keys.Length];
            foreach (var pair in weights)
            {
                int i = Position(pair.Key);
                while (offsets[i] != 0) i = (i+1) & (offsets.Length-1);
                keys[i] = pair.Key;
                offsets[i] = pair.Value;
            }
            terms = new string[Size(vocabulary.Count)];
            codes = new int[terms.Length];
            foreach (var pair in vocabulary)
            {
                int i = TokenIndex(pair.Key, 0, pair.Key.Length);
                while (terms[i] != null) i = (i+1) & (terms.Length-1);
                terms[i] = pair.Key;
                codes[i] = pair.Value;
            }
        }

        int Position(long key)
        {
            ulong bits = unchecked((ulong)key * 0x9E3779B97F4A7C15UL);
            return (int)(bits >> 40) & (offsets.Length-1);
        }

        int TokenIndex(string text, int start, int end)
        {
            int hash = 0;
            for (int i = start; i < end; ++i) hash = unchecked(hash * 131 + text[i]);
            return (hash ^ (hash >> 16)) & (terms.Length-1);
        }

        int Lookup(string text, int start, int end)
        {
            int i = TokenIndex(text, start, end);
            while (terms[i] != null)
            {
                string term = terms[i];
                if (term.Length == end-start && string.CompareOrdinal(text, start, term, 0, term.Length) == 0)
                    return codes[i];
                i = (i+1) & (terms.Length-1);
            }
            return 0;
        }

        // Track active rows, not an upper bound based on UTF-16 length.
        // Only a densely populated table grows beyond the stack buffer.
        ref struct Accumulator
        {
            readonly SpeechFeatures source;
            Span<int> seen;
            int used;
            readonly double[] output;
            int a, b, c, d;
            internal int v, n;

            internal Accumulator(SpeechFeatures source, Span<int> seen, double[] output)
            {
                this.source = source;
                this.seen = seen;
                this.output = output;
                a = b = c = d = v = n = used = 0;
            }

            void Grow()
            {
                var larger = new int[seen.Length*2];
                foreach (int offset in seen)
                {
                    if (offset == 0) continue;
                    int slot = (offset >> 1) & (larger.Length-1);
                    while (larger[slot] != 0) slot = (slot+1) & (larger.Length-1);
                    larger[slot] = offset;
                }
                seen = larger;
            }

            internal void Add(long key, int count = 1)
            {
                int i = source.Position(key);
                int offset;
                while ((offset = source.offsets[i]) != 0)
                {
                    if (source.keys[i] == key)
                    {
                        int at = (offset >> 1) & (seen.Length-1);
                        while (seen[at] != 0)
                        {
                            if (seen[at] == offset) return;
                            at = (at+1) & (seen.Length-1);
                        }
                        seen[at] = offset;
                        if (++used * 3 >= seen.Length * 2) Grow();
                        var data = source.bytes;
                        for (int j = 0; j < 6; ++j)
                            output[j] += unchecked((sbyte)data[offset+j]) * count;
                        return;
                    }
                    i = (i+1) & (source.offsets.Length-1);
                }
            }

            internal void Token(int code)
            {
                int word = code & 4095, role = code >> 12;
                if (code == 1) role = 20;
                if (code == 2) role = 21;
                if (word != 0)
                {
                    Add(word, 2);
                    if (b != 0)
                    {
                        Add(b*4096L+word);
                        if (a != 0) Add((a*4096L+b)*4096+word);
                    }
                    if (role < 1 || role > 3) Add(Block+(v*3+n+1)*4096+word);
                }
                a = b; b = word;
                if (role == 1 && v < 2) v++;
                if (role == 2 && n < 2) n++;
                if (role == 0) return;
                Add(Block+100000+c*1024+d*32+role);
                Add(Block+150000+d*32+role);
                c = d; d = role;
            }
        }

        static bool Word(char c) => (c>='a' && c<='z') || (c>='0' && c<='9') || c=='_' || c=='\'';

        internal double[] Scores(string text, int phase, bool shared)
        {
            Span<int> seen = stackalloc int[256];
            seen.Clear();
            var output = new double[6];
            var sums = new Accumulator(this, seen, output);
            sums.Token(1);
            int pos = 0, size = 0;
            while (pos < text.Length)
            {
                int start = pos;
                char ch = text[pos++];
                if (ch <= 32) continue;
                if (Word(ch)) while (pos < text.Length && Word(text[pos])) ++pos;
                else if (char.IsSurrogatePair(text, start)) ++pos;
                sums.Token(Lookup(text, start, pos));
                ++size;
            }
            sums.Token(2);
            int shape = sums.n + 3*sums.v + (shared ? 9 : 0);
            size = Math.Min(5, size/4);
            sums.Add(Block+200000);
            sums.Add(Block+200001+phase, 2);
            sums.Add(Block+201000+shape, 2);
            sums.Add(Block+202000+shape+phase*20, 3);
            sums.Add(Block+203000+shape+phase*20+(text.IndexOf('?')<0 ? 0 : 60), 2);
            sums.Add(Block+204000+shape+20*size);
            sums.Add(Block+205000+size+phase*8);
            for (int i = 0; i < output.Length; ++i) output[i] = output[i]*1000/scale;
            return output;
        }
    }
