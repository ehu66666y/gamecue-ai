using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Serialization;

internal sealed record Trial(int Index, int Scene, string Text);
internal sealed record Batch(string Lang, Scene[] Scenes, Trial[] Trials);
internal sealed record Sample(int Index, Evidence Evidence, Vote Vote, long[] TotalUs, long[] EncodeUs);

internal static class Program
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow
    };

    private static long Now() => Stopwatch.GetTimestamp();
    private static long Micros(long start) => Stopwatch.GetElapsedTime(start).Ticks / 10;

    public static void Main(string[] args)
    {
        if (args is ["--test"]) { Checks.Run(); return; }
        if (args.Length != 6 || args[0] is not ("raw" or "semantic") ||
            !int.TryParse(args[5], out int passes) || passes is < 2 or > 20)
            throw new ArgumentException("mode nativeDir model batchPath outputPath passes");
        var batch = JsonSerializer.Deserialize<Batch>(File.ReadAllBytes(args[3]), Json)!;
        if (batch.Scenes.Length is < 1 or > 1024 || batch.Trials.Length is < 1 or > 10000)
            throw new InvalidDataException("Batch size");
        string lang = batch.Lang;
        bool raw = args[0] == "raw";
        using var host = new NativeHost();
        long start = Now();
        host.Verify(args[1], args[2], lang);
        long verifyUs = Micros(start);
        start = Now();
        host.Open(args[1], args[2]);
        long openUs = Micros(start);

        var scopes = new List<LabelIndex>();
        var indexes = new List<object>();
        foreach (var scene in batch.Scenes)
        {
            start = Now();
            var index = new LabelIndex(scene, lang, raw, host.Encode);
            indexes.Add(new { buildUs = Micros(start), index.VectorCount });
            scopes.Add(index);
        }

        var rows = new Dictionary<int, Sample>();
        long encodeUs = 0;
        float[] Encode(string text)
        {
            long begin = Now();
            var vector = host.Encode(text);
            encodeUs = Micros(begin);
            return vector;
        }

        for (int pass = 0; pass < passes; ++pass)
        {
            foreach (var trial in batch.Trials)
            {
                encodeUs = 0;
                start = Now();
                Evidence evidence = scopes[trial.Scene].Measure(trial.Text, Encode);
                Vote vote = Decision.Pick(evidence);
                long totalUs = Micros(start);
                if (pass == 0)
                    rows.Add(trial.Index, new(trial.Index, evidence, vote, new long[passes], new long[passes]));
                var row = rows[trial.Index];
                if (row.Vote != vote || !Same(row.Evidence, evidence))
                    throw new InvalidDataException("Repeated inference changed");
                row.TotalUs[pass] = totalUs;
                row.EncodeUs[pass] = encodeUs;
            }
        }

        // Outside measurement, rebuild each offer in reverse and re-encode every query.
        var reversed = batch.Scenes.Select(scene =>
            new LabelIndex(scene with { Labels = scene.Labels.Reverse().ToArray() }, lang, raw, host.Encode)).ToArray();
        foreach (var trial in batch.Trials)
        {
            var prior = rows[trial.Index];
            Evidence reverse = reversed[trial.Scene].Measure(trial.Text, host.Encode);
            Vote vote = Decision.Pick(reverse);
            if (vote.Reason != prior.Vote.Reason || vote.Slot != reverse.Full.Length - 1 - prior.Vote.Slot ||
                !Same(prior.Evidence, new(reverse.Full.Reverse().ToArray(), reverse.Clean.Reverse().ToArray(),
                    reverse.Peak.Reverse().ToArray(), reverse.Covered.Reverse().ToArray(), reverse.Veto)))
                throw new InvalidDataException("Candidate order changed the result");
        }

        using var output = File.Open(args[4], FileMode.CreateNew, FileAccess.Write);
        JsonSerializer.Serialize(output, new
        {
            mode = args[0], lang, passes, verifyUs, openUs, indexes, reversed = rows.Count, rows = rows.Values
        }, Json);
    }

    private static bool Same(Evidence left, Evidence right) =>
        left.Veto == right.Veto && left.Full.SequenceEqual(right.Full) && left.Clean.SequenceEqual(right.Clean) &&
        left.Peak.SequenceEqual(right.Peak) && left.Covered.SequenceEqual(right.Covered);
}
