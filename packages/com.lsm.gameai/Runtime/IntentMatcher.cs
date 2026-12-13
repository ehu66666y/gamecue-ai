using System;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public interface ITextEmbedder
    {
        // One pooled vector per input string, in the original order. Do not block the frame.
        Task<float[][]> EmbedAsync(string[] texts, CancellationToken cancellationToken);
    }

    public sealed class IntentMatcher
    {
        private readonly ITextEmbedder _embedder;
        private readonly double _minSimilarity;
        private readonly double _minMargin;
        private Cache _cache;

        // These thresholds are starting values, not calibrated probabilities.
        public IntentMatcher(ITextEmbedder embedder, double minSimilarity = 0.72, double minMargin = 0.05)
        {
            _embedder = embedder ?? throw new ArgumentNullException(nameof(embedder));
            if (!(minSimilarity >= -1 && minSimilarity <= 1))
                throw new ArgumentOutOfRangeException(nameof(minSimilarity));
            if (!(minMargin >= 0 && minMargin <= 2))
                throw new ArgumentOutOfRangeException(nameof(minMargin));
            _minSimilarity = minSimilarity;
            _minMargin = minMargin;
        }

        internal static int InputLength(GameCue cue)
        {
            int length = cue.input.Length;
            foreach (var option in cue.options) length += option.label.Length;
            return length;
        }

        private async Task<float[][]> EmbedAsync(string[] texts, CancellationToken token)
        {
            // Preserve the original provider contract and response bound. Each batch starts
            // with the query, including for asymmetric embedders. Only one deadline applies.
            if (texts.Length <= 9) return await _embedder.EmbedAsync(texts, token).ConfigureAwait(false);
            var rows = new float[texts.Length][];
            for (int start = 1; start < texts.Length; start += 8)
            {
                token.ThrowIfCancellationRequested();
                int count = Math.Min(8, texts.Length - start);
                var batch = new string[count + 1];
                batch[0] = texts[0];
                Array.Copy(texts, start, batch, 1, count);
                var result = await _embedder.EmbedAsync(batch, token).ConfigureAwait(false);
                if (result == null || result.Length != batch.Length)
                    throw new InvalidOperationException("Unexpected embedding batch size.");
                if (start == 1) rows[0] = result[0];
                Array.Copy(result, 1, rows, start, count);
            }
            return rows;
        }

        private async Task<double[]> ScoresAsync(string input, GameOption[] options, CancellationToken token)
        {
            Cache cache = Volatile.Read(ref _cache);
            bool hit = cache != null && cache.Matches(options);
            var texts = new string[hit ? 1 : options.Length + 1];
            texts[0] = input;
            if (!hit)
                for (int i = 0; i < options.Length; i++) texts[i + 1] = options[i].label;

            token.ThrowIfCancellationRequested();
            var response = await EmbedAsync(texts, token).ConfigureAwait(false);
            token.ThrowIfCancellationRequested();
            if (response == null || response.Length != texts.Length)
                throw new InvalidOperationException("Unexpected embedding batch size.");
            var query = Unit(response[0]);
            if (!hit)
            {
                cache = new Cache(options, response, query.Length);
                // Store only the last set of public labels and normalized vectors, never player text.
                Volatile.Write(ref _cache, cache);
            }

            var scores = new double[options.Length];
            for (int i = 0; i < options.Length; i++)
            {
                var label = cache.Vectors[i];
                if (query.Length != label.Length)
                    throw new InvalidOperationException("Embedding dimensions changed.");
                double score = 0;
                for (int j = 0; j < query.Length; j++) score += (double)query[j] * label[j];
                scores[i] = score;
            }
            return scores;
        }

        internal async Task<string[]> FindAsync(SearchRequest request, CancellationToken token)
        {
            var scores = await ScoresAsync(request.input, request.entries, token).ConfigureAwait(false);
            var indices = new System.Collections.Generic.List<int>();
            for (int i = 0; i < scores.Length; i++)
                if (scores[i] >= _minSimilarity) indices.Add(i);
            // Search can show ties. Only a decision needs a winning margin.
            indices.Sort((a, b) => scores[a] == scores[b] ? a.CompareTo(b) : scores[b].CompareTo(scores[a]));
            var ids = new string[Math.Min(indices.Count, request.limit)];
            for (int i = 0; i < ids.Length; i++) ids[i] = request.entries[indices[i]].id;
            return ids;
        }

        internal async Task<string> SelectAsync(GameCue cue, CancellationToken token)
        {
            var scores = await ScoresAsync(cue.input, cue.options, token).ConfigureAwait(false);
            double best = double.NegativeInfinity, second = double.NegativeInfinity;
            int index = -1;
            for (int i = 0; i < scores.Length; i++)
            {
                double score = scores[i];
                if (score > best)
                {
                    second = best;
                    best = score;
                    index = i;
                }
                else if (score > second) second = score;
            }
            if (best < _minSimilarity || best <= second || best - second < _minMargin) return null;
            return cue.options[index].id;
        }

        private static float[] Unit(float[] vector)
        {
            if (vector == null || vector.Length == 0 || vector.Length > 2048)
                throw new InvalidOperationException("Invalid embedding size.");
            double sum = 0;
            foreach (float x in vector) sum += (double)x * x;
            if (sum <= 0 || double.IsNaN(sum) || double.IsInfinity(sum))
                throw new InvalidOperationException("Invalid embedding values.");
            var result = new float[vector.Length];
            double norm = Math.Sqrt(sum);
            for (int j = 0; j < vector.Length; j++) result[j] = (float)(vector[j] / norm);
            return result;
        }

        private sealed class Cache
        {
            private readonly string[] _labels;
            internal readonly float[][] Vectors;

            internal Cache(GameOption[] options, float[][] batch, int dimensions)
            {
                _labels = new string[options.Length];
                Vectors = new float[options.Length][];
                for (int i = 0; i < options.Length; i++)
                {
                    _labels[i] = options[i].label;
                    Vectors[i] = Unit(batch[i + 1]);
                    if (Vectors[i].Length != dimensions)
                        throw new InvalidOperationException("Inconsistent embedding dimensions.");
                }
            }

            internal bool Matches(GameOption[] options)
            {
                if (options.Length != _labels.Length) return false;
                for (int i = 0; i < options.Length; i++)
                    if (_labels[i] != options[i].label) return false;
                return true;
            }
        }
    }
}
