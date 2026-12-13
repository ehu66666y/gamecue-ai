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

        internal async Task<string> SelectAsync(GameCue cue, CancellationToken token)
        {
            var options = cue.options;
            Cache cache = Volatile.Read(ref _cache);
            bool hit = cache != null && cache.Matches(options);
            var texts = new string[hit ? 1 : options.Length + 1];
            texts[0] = cue.input;
            if (!hit)
                for (int i = 0; i < options.Length; i++) texts[i + 1] = options[i].label;

            token.ThrowIfCancellationRequested();
            var response = await _embedder.EmbedAsync(texts, token).ConfigureAwait(false);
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

            double best = double.NegativeInfinity, second = double.NegativeInfinity;
            int index = -1;
            for (int i = 0; i < options.Length; i++)
            {
                var label = cache.Vectors[i];
                if (query.Length != label.Length)
                    throw new InvalidOperationException("Embedding dimensions changed.");
                double score = 0;
                for (int j = 0; j < query.Length; j++) score += (double)query[j] * label[j];
                if (score > best)
                {
                    second = best;
                    best = score;
                    index = i;
                }
                else if (score > second) second = score;
            }
            if (best < _minSimilarity || best <= second || best - second < _minMargin) return null;
            return options[index].id;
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
