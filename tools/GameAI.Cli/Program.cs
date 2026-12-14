using System.Text;
using System.Text.Json;
using LSM.GameAI;
using LSM.GameAI.Local;

Console.OutputEncoding = new UTF8Encoding(false);
const string usage = """
    GameAI.Cli validate PACK.json
    GameAI.Cli play PACK.json [--profile pocket|standard|authoring] [--model NAME [--upstream-port 8080]]
    GameAI.Cli bake PACK.json NEW.draft.json --model NAME [--upstream-port 8080] [--profile authoring]
    GameAI.Cli bench PACK.json [--model NAME [--upstream-port 8080]] [--profile pocket] [--rounds 3]
    GameAI.Cli control REQUEST.json [same options as play]
    GameAI.Cli check-control REQUEST.json CHECKS.json --tier offline|intent|generate [model options]
    GameAI.Cli search REQUEST.json [--embed-model NAME [--embed-port 8081]] [--tier auto|offline|intent|generate]
    GameAI.Cli media REQUEST.json [--media-port PORT] [--media-timeout-ms 30000] [--tier auto|offline|intent|generate]
    play and bench also accept --embed-model NAME [--embed-port 8081] for intent cues.
    play and bench accept --tier auto|offline|intent|generate (default auto).
    """;

if (args is ["--help"] or ["-h"] or [])
{
    Console.WriteLine(usage);
    return 0;
}

using var stop = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; stop.Cancel(); };
try
{
    bool bake = args[0] == "bake";
    bool bench = args[0] == "bench";
    bool check = args[0] == "check-control";
    int start = bake || check ? 3 : 2;
    if (args.Length < start || args[0] is not ("play" or "validate" or "bake" or "bench" or "control" or "media" or "search" or "check-control")
        || (args[0] == "validate" && args.Length != 2))
        throw new ArgumentException(usage);

    if (args[0] == "validate")
    {
        Console.WriteLine($"OK | {GameJson.ReadPack(args[1]).cues.Length} cues");
        return 0;
    }

    if (bake && (File.Exists(args[2]) || !args[2].EndsWith(".draft.json", StringComparison.OrdinalIgnoreCase)))
        throw new ArgumentException("Select a new *.draft.json file. Existing files are never overwritten.");

    var settings = CommandLine.Parse(args[start..], bake: bake, bench: bench, media: args[0] == "media");
    var json = GameJson.CreateOptions();
    if (args[0] == "media")
    {
        using var file = File.OpenRead(args[1]);
        var request = JsonSerializer.Deserialize<MediaRequest>(file, json) ?? throw new ArgumentException("Missing media request.");
        using var adapter = settings.OpenMedia();
        var media = new MediaClient(adapter, adapter, settings.MediaTimeoutMs, settings.Tier);
        var answer = await media.GenerateAsync(request, cancellationToken: stop.Token);
        Console.WriteLine(JsonSerializer.Serialize(answer, json));
        return answer.Reason is ReplyReason.Ok or ReplyReason.Offline ? 0 : 3;
    }
    using var model = settings.OpenModel();
    using var embedder = settings.OpenEmbedder();
    var client = new GameAIClient(model, settings.Profile, embedder == null ? null : new IntentMatcher(embedder), settings.Tier);
    if (args[0] == "search")
    {
        using var file = File.OpenRead(args[1]);
        var request = JsonSerializer.Deserialize<SearchRequest>(file, json) ?? throw new ArgumentException("Missing search request.");
        var answer = await client.SearchAsync(request, cancellationToken: stop.Token);
        Console.WriteLine(JsonSerializer.Serialize(answer, json));
        return answer.Reason is ReplyReason.Ok or ReplyReason.Offline ? 0 : 3;
    }
    if (args[0] == "control" || check)
    {
        using var file = File.OpenRead(args[1]);
        var request = JsonSerializer.Deserialize<ControlRequest>(file, json) ?? throw new ArgumentException("Missing control request.");
        if (check)
        {
            using var plan = File.OpenRead(args[2]);
            var cases = JsonSerializer.Deserialize<ControlChecks>(plan, json) ?? throw new ArgumentException("Missing checks.");
            var report = await cases.RunAsync(client, request, settings.Tier, stop.Token);
            Console.WriteLine(JsonSerializer.Serialize(report, json));
            return report.Ok ? 0 : 3;
        }
        var answer = await client.DecideAsync(request, cancellationToken: stop.Token);
        Console.WriteLine(JsonSerializer.Serialize(answer, json));
        return answer.Reason is ReplyReason.Ok or ReplyReason.Offline ? 0 : 3;
    }
    var pack = GameJson.ReadPack(args[1]);
    if (bench)
        return await Benchmark.RunAsync(client, pack, settings, stop.Token);
    var failures = new Dictionary<string, int>(StringComparer.Ordinal);
    foreach (var cue in pack.cues)
    {
        stop.Token.ThrowIfCancellationRequested();
        // Authoring never changes a gameplay decision or its default.
        if (bake && cue.kind is GameTask.Choice or GameTask.Intent) continue;
        var reply = await client.RunAsync(cue, stop.Token);
        Console.WriteLine(JsonSerializer.Serialize(reply, json));
        if ((model != null || embedder != null) && reply.Reason != ReplyReason.Ok)
        {
            string reason = JsonNamingPolicy.CamelCase.ConvertName(reply.Reason.ToString());
            failures[reason] = failures.GetValueOrDefault(reason) + 1;
        }
        if (bake && reply.Reason == ReplyReason.Ok) cue.fallback = reply.Text;
    }

    if (failures.Count > 0)
    {
        Console.Error.WriteLine($"{failures.Values.Sum()} cue(s) used fallback. No draft written.");
        // Keep diagnostic output safe to share without cue IDs, text or backend payloads.
        Console.Error.WriteLine($"Fallback reasons: {JsonSerializer.Serialize(failures)}");
        return 3;
    }
    if (bake)
    {
        if (pack.cues.All(x => x.kind is GameTask.Choice or GameTask.Intent))
            throw new ArgumentException("The pack has no text to generate.");
        stop.Token.ThrowIfCancellationRequested();
        GameJson.WriteNewPack(args[2], pack);
        Console.Error.WriteLine("Draft saved. Review the text before shipping it.");
    }
    return 0;
}
catch (OperationCanceledException) { return 130; }
catch (Exception error) when (error is JsonException or ArgumentException or IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine(error.Message);
    return 2;
}
