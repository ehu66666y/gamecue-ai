using System.Text;
using System.Text.RegularExpressions;

// One invocation sees one authorized candidate scope. Positions are local to that scope.
// An index contains only the host's public labels. The query text and its vector are transient.
internal sealed record Scene(string Kind, string Noun, string[] Labels);
internal sealed record Evidence(int[] Full, int[] Clean, int[] Peak, bool[] Covered, string? Veto = null);
internal readonly record struct Vote(int? Slot, string Reason);

internal static class Cue
{
    internal static string Normalize(string text) => text.Normalize(NormalizationForm.FormKC)
        .ToLowerInvariant().Replace('’', '\'');

    // Closed-class grammar and the two actions in the input contract. No world lexicon.
    private const string EnglishFiller =
        @"\b(a|an|the|of|in|on|for|with|at|to|from|that|which|it|me|i|can|could|would|will|you|this|there|is|are|has|have|its|please)\b|[^\p{L}\p{N}]+";
    private const string ChineseFiller =
        @"[这那]一?[只件台块枚把个本张条架座盏部辆种颗支份面朵位副扇头双套片顶箱袋]|帮我|给我|我想要|我要|麻烦|一下|[请的着啊吧呢吗]|[^\p{L}\p{N}]+";
    private const string EnglishReference =
        @"\b(above|below|adjacent|between|beside|opposite|diagonally|across|farther|nearer|nearest|closest|next to|left of|right of|over|in from|up from|down from|behind|in front of)\b";
    private const string ChineseReference =
        @"之间|挨|相邻|比|旁边|斜对|对面|正[上下左右前后]|[往向][上下左右前后]|隔壁|靠[近前后边]";
    private const string EnglishScope =
        @"\b(no|not|never|without|except|neither|either|or|nor|and|both|but|instead|sorry|correction|actually|meant|rather|stop|cancel|ignore)\b|n't\b";
    private const string ChineseScope =
        @"不|没|别|无|除|或|和|以及|同时|取消|换|改|说|其实|算了|停下";

    internal static (string Text, string? Veto) Parse(string text, Scene world, string lang)
    {
        string line = Normalize(text);
        bool zh = lang == "zh";
        string action = zh ? world.Kind == "bring" ? "拿来|递给我" : "检查" : @"\b" + world.Kind + @"\b";
        if (Regex.Count(line, action) != 1 ||
            !zh && !Regex.IsMatch(line, @"^\s*(?:(?:could|would|can|will) you )?(?:please )?" + action))
            return ("", "command");
        if (Regex.IsMatch(line, zh ? ChineseScope : EnglishScope)) return ("", "scope");
        if (!zh) line = Regex.Replace(line, @"\bbring over\b", "bring");
        if (Regex.IsMatch(line, zh ? ChineseReference : EnglishReference)) return ("", "relation");
        string body = Regex.Replace(line, action, " ");
        if (zh) body = Regex.Replace(body, @"^\s*(?:请|麻烦|帮我|能|可以)*把", "");
        string cue = Describe(body, world.Noun, lang);
        return cue.EnumerateRunes().Count() < 2 ? ("", "empty") : (cue, null);
    }

    internal static string Describe(string text, string noun, string lang)
    {
        string key = Regex.Escape(Normalize(noun));
        bool zh = lang == "zh";
        string value = Regex.Replace(Normalize(text).Replace("'s ", " "), zh ? key : @"\b" + key + @"\b", " ");
        if (zh) return Regex.Replace(value, ChineseFiller, "");
        return Regex.Replace(Regex.Replace(value, EnglishFiller, " "), @"\s+", " ").Trim();
    }

    internal static string[] Tokens(string descriptor, string lang) =>
        lang == "zh" ? descriptor.EnumerateRunes().Select(c => c.ToString()).ToArray()
                     : descriptor.Split(' ', StringSplitOptions.RemoveEmptyEntries);

    // Treat every retained term as a constraint. Require an adjacent pair as well for Chinese.
    internal static bool Covers(string descriptor, string[] words, string lang)
    {
        var remaining = Tokens(descriptor, lang).ToList();
        if (words.Length == 0 || !words.All(remaining.Remove)) return false;
        return lang != "zh" || words.Zip(words.Skip(1)).Any(p =>
            descriptor.Contains(p.First + p.Second, StringComparison.Ordinal));
    }

    internal static IEnumerable<string> Fragments(string descriptor, string[] room, string lang)
    {
        // Group adjacent terms that occur in the same subset of candidates. A shared attribute
        // then competes on every item that carries it. Such a tie cannot win the semantic vote.
        var sets = room.Select(text => Tokens(text, lang).ToHashSet(StringComparer.Ordinal)).ToArray();
        string[] words = Tokens(descriptor, lang);
        int[] support = words.Select(token => sets.Select((set, j) => set.Contains(token) ? 1 << j : 0).Sum()).ToArray();
        for (int i = 0, end; i < words.Length; i = end)
        {
            end = i + 1;
            while (end < words.Length && support[end] == support[i]) ++end;
            if (support[i] == (1 << room.Length) - 1 || lang == "zh" && end == i + 1) continue;
            yield return string.Join(lang == "zh" ? "" : " ", words[i..end]);
        }
    }
}

internal sealed class LabelIndex
{
    private sealed record Candidate(string Descriptor, float[] Full, float[] Clean, float[][] Fragments);
    private readonly Scene _scene;
    private readonly string _lang;
    private readonly bool _raw;
    private readonly Candidate[] _labels;
    internal int VectorCount { get; }

    internal LabelIndex(Scene scene, string lang, bool raw, Func<string, float[]> encode)
    {
        if (scene.Labels.Length is < 2 or > 8 || lang is not ("en" or "zh") ||
            scene.Kind is not ("bring" or "inspect") || string.IsNullOrWhiteSpace(scene.Noun) ||
            scene.Labels.Any(s => string.IsNullOrWhiteSpace(s) || s.Length > 256))
            throw new InvalidDataException("Scene");
        (_scene, _lang, _raw) = (scene, lang, raw);
        var cache = new Dictionary<string, float[]>(StringComparer.Ordinal);
        float[] Label(string text)
        {
            if (!cache.TryGetValue(text, out var vector)) cache[text] = vector = encode(text);
            return vector;
        }
        string[] clean = scene.Labels.Select(label => raw ? "" : Cue.Describe(label, scene.Noun, lang)).ToArray();
        _labels = scene.Labels.Select((label, i) =>
        {
            string descriptor = clean[i];
            float[] full = Label(label);
            if (raw || descriptor.Length == 0) return new Candidate(descriptor, full, full, []);
            var fragments = Cue.Fragments(descriptor, clean, lang).Where(f => f != descriptor)
                .Distinct(StringComparer.Ordinal).Take(12).Select(Label).ToArray();
            return new Candidate(descriptor, full, Label(descriptor), fragments);
        }).ToArray();
        VectorCount = cache.Count;
    }

    // Preserve ReviewVote.Cosines' accumulation order and units for a direct parity check.
    private static int Cosine(float[] query, float[] label)
    {
        if (query.Length != label.Length || query.Length == 0) throw new InvalidDataException("Vector shape");
        double qa = 0, qb = 0, dot = 0;
        for (int j = 0; j < query.Length; j++)
        {
            double a = query[j], b = label[j];
            qa += a * a;
            qb += b * b;
            dot += a * b;
        }
        double cosine = dot / Math.Sqrt(qa * qb);
        if (!double.IsFinite(cosine)) throw new InvalidDataException("Vector norm");
        return (int)Math.Round(cosine * 10000, MidpointRounding.AwayFromZero);
    }

    internal Evidence Measure(string text, Func<string, float[]> query)
    {
        if (string.IsNullOrWhiteSpace(text) || text.Length > 512) throw new InvalidDataException("Query");
        if (_raw)
        {
            float[] raw = query(text);
            return new(_labels.Select(item => Cosine(raw, item.Full)).ToArray(), [], [], []);
        }
        var (cue, veto) = Cue.Parse(text, _scene, _lang);
        if (veto != null) return new([], [], [], [], veto);
        if (_labels.Any(item => item.Descriptor.Length == 0)) return new([], [], [], [], "incomplete");
        float[] vector = query(cue);
        string[] tokens = Cue.Tokens(cue, _lang);
        int[] full = new int[_labels.Length], clean = new int[_labels.Length], peak = new int[_labels.Length];
        bool[] covered = new bool[_labels.Length];
        for (int i = 0; i < _labels.Length; i++)
        {
            var item = _labels[i];
            full[i] = Cosine(vector, item.Full);
            clean[i] = peak[i] = Cosine(vector, item.Clean);
            foreach (var part in item.Fragments) peak[i] = Math.Max(peak[i], Cosine(vector, part));
            covered[i] = Cue.Covers(item.Descriptor, tokens, _lang);
        }
        return new(full, clean, peak, covered);
    }
}

internal static class Decision
{
    private static int Winner(int[] vector, int floor, int gap)
    {
        int best = Array.IndexOf(vector, vector.Max());
        return vector[best] >= floor && vector[best] - vector.Where((_, i) => i != best).Max() >= gap ? best : -1;
    }

    internal static Vote Pick(Evidence e)
    {
        if (e.Veto != null) return new(null, e.Veto);
        if (e.Clean.Length == 0)
        {
            int raw = Winner(e.Full, 7200, 500);
            return raw < 0 ? new(null, "uncertain") : new(raw, "raw");
        }
        int support = e.Covered.Count(x => x);
        if (support > 1) return new(null, "shared");
        if (support == 1)
        {
            int literal = Winner(e.Clean, 5000, 200);
            return literal >= 0 && e.Covered[literal] ? new(literal, "literal") : new(null, "conflict");
        }
        int best = Winner(e.Clean, 5000, 500);
        if (best < 0 || Winner(e.Peak, 6000, 500) != best) return new(null, "uncertain");
        return Winner(e.Full, 5000, 500) == best ? new(best, "semantic") : new(null, "context");
    }
}
