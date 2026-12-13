using System.Text.Json;
using LSM.GameAI;
using LSM.GameAI.Local;

internal static class Benchmark
{
    public static async Task<int> RunAsync(GameAIClient client, CuePack pack, CommandLine settings,
                                            CancellationToken token)
    {
        var first = await client.RunAsync(pack.cues[0], token);
        var latencies = new List<long>();
        var fallbacks = new Dictionary<string, int>(StringComparer.Ordinal);
        int requests = 0;
        for (int round = 0; round < settings.Rounds; round++)
        {
            foreach (var cue in pack.cues)
            {
                var reply = await client.RunAsync(cue, token);
                requests++;
                if (reply.Reason == ReplyReason.Ok)
                {
                    latencies.Add(reply.ElapsedMs);
                    continue;
                }
                string key = JsonNamingPolicy.CamelCase.ConvertName(reply.Reason.ToString());
                fallbacks[key] = fallbacks.GetValueOrDefault(key) + 1;
            }
        }

        // Never mix instant fallback responses into the model latency distribution.
        latencies.Sort();
        long? Percentile(int p) => latencies.Count == 0 ? null :
            latencies[(int)Math.Ceiling(p * latencies.Count / 100.0) - 1];
        var report = new
        {
            profile = settings.ProfileName,
            rounds = settings.Rounds,
            warmup = new { first.Reason, first.ElapsedMs },
            requests,
            successes = latencies.Count,
            fallbacks,
            p50Ms = Percentile(50),
            p95Ms = Percentile(95)
        };
        Console.WriteLine(JsonSerializer.Serialize(report, GameJson.CreateOptions(true)));
        return fallbacks.Count == 0 ? 0 : 3;
    }
}
