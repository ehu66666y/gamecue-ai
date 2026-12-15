using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;

namespace LSM.GameAI.Cooperation
{
    /// <summary>Immutable, shareable pair of quantized speech-act models. No model downloads.</summary>
    public sealed class SpeechHead
    {
        const int Header = 16, Width = 14, Checksum = 32;
        const int Verb = 0xe000, Noun = 0xe001;
        readonly byte[] bytes;
        readonly Dictionary<int, int> offsets;
        readonly int plain, contrast;

        static int Int(byte[] a, int i) => a[i] | a[i+1] << 8 | a[i+2] << 16 | a[i+3] << 24;

        /// <summary>Load data from the developer's build, once. The checksum detects damage, not provenance.</summary>
        public SpeechHead(byte[] data)
        {
            if (data == null || data.Length < Header + Width + Checksum ||
                data.Length > Header + Width*65536 + Checksum)
                throw new InvalidDataException("Invalid speech file size.");
            bytes = (byte[])data.Clone();
            int count = Int(bytes, 12);
            plain = Int(bytes, 4);
            contrast = Int(bytes, 8);
            if (Int(bytes, 0) != 0x39304347 || plain <= 0 || contrast <= 0 ||
                count < 1 || count > 65536 || Header + Width*count + Checksum != bytes.Length)
                throw new InvalidDataException("Invalid speech header.");
            using (var digest = SHA256.Create())
            {
                var hash = digest.ComputeHash(bytes, 0, bytes.Length - Checksum);
                for (int i = 0; i < Checksum; ++i)
                    if (hash[i] != bytes[bytes.Length - Checksum + i])
                        throw new InvalidDataException("Speech file checksum mismatch.");
            }
            offsets = new Dictionary<int, int>(count);
            int previous = int.MinValue;
            for (int i = 0, p = Header; i < count; ++i, p += Width)
            {
                int key = Int(bytes, p);
                if (key <= previous) throw new InvalidDataException("Invalid speech feature order.");
                offsets.Add(key, p + 4);
                previous = key;
            }
        }

        // Return the two sets of five logits. A margin is not a probability of correct behavior.
        internal double[] EditScores(string line, bool offered) => Scores(line, offered, true, true);

        internal double[] Scores(string line, bool offered, bool roles = false, bool edits = false, bool stance = false)
        {
            var tokens = new List<int>(line.Length+2) { 0x10001 };
            int word = 0, first = 0, last = 0, nouns = 0, verbs = 0;
            for (int i = 0; i <= line.Length; ++i)
            {
                int n = i == line.Length ? 32 : line[i];
                if (n >= 'a' && n <= 'z' || n >= '0' && n <= '9' || n == '_' || n == '\'')
                {
                    word = unchecked(word * 131 + n) & int.MaxValue;
                    continue;
                }
                if (word != 0) { tokens.Add(unchecked(200000 + word)); word = 0; }
                if (n <= 32) continue;
                if (n == Verb || n == Noun)
                {
                    if (n == Verb) ++verbs; else ++nouns;
                    last = n - Verb + 1;
                    if (first == 0) first = last;
                }
                if (i + 1 < line.Length && char.IsSurrogatePair(line, i))
                {
                    n = char.ConvertToUtf32(line, i);
                    ++i;
                }
                tokens.Add(n);
            }
            tokens.Add(0x10002);
            var features = new Dictionary<int,int>(tokens.Count*3+10);
            for (int i = 0; i < tokens.Count; ++i)
            {
                int v = 1777;
                for (int j = i; j < tokens.Count && j < i+3; ++j)
                {
                    v = unchecked(v*65537 + tokens[j]) & int.MaxValue;
                    features[v] = j == i ? 2 : 1;
                }
            }
            int count = Math.Min(2, nouns) + 3*Math.Min(2, verbs);
            int key = offered ? 1 : 0, q = line.IndexOf('?') < 0 ? 0 : 1;
            int size = tokens.Count < 6 ? 0 : tokens.Count < 10 ? 1 : tokens.Count < 17 ? 2 : 3;
            features[-1] = 2;
            features[-3-key] = 3;
            features[-10-count] = 3;
            features[-30-10*key-count] = 4;
            features[-50-count-10*key-20*q] = 2;
            features[-100-10*size-count] = 2;
            features[-150-q] = 2;
            features[-160-size] = 2;
            if (first != 0) { features[-200-first] = 2; features[-210-last] = 2; }
            var output = new double[roles ? 15 : 10];
            if (stance)
            {
                StanceModel.Accumulate(features,output);
                return output;
            }
            foreach (var f in features)
                if (offsets.TryGetValue(f.Key, out int offset))
                    for (int j = 0; j < 10; ++j) output[j] += f.Value * unchecked((sbyte)bytes[offset+j]);
            for (int j = 0; j < 10; ++j) output[j] = output[j]*1000/(j<5 ? plain : contrast);
            if (edits && EditModel.Enabled) EditModel.Accumulate(features,output);
            else if (roles) RoleModel.Accumulate(features,output);
            return output;
        }
    }
}
