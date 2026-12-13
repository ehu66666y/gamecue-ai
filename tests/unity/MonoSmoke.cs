using System;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

// Managed-only test. No UnityEngine, editor license, model or network required.
internal static class MonoSmoke
{
    private sealed class Embeddings : ITextEmbedder
    {
        public Task<float[][]> EmbedAsync(string[] texts, CancellationToken token)
        {
            if (texts.Length == 1) return Task.FromResult(new[] { new[] { 1f, 0f } }); // Cached labels
            if (texts.Length != 3) throw new ArgumentException("Unexpected batch");
            return Task.FromResult(new[] { new[] { 1f, 0f }, new[] { 1f, 0f }, new[] { 0f, 1f } });
        }
    }

    private static async Task Main()
    {
        var line = new GameCue { id = "test", kind = GameTask.Bark, fallback = "起雾了。" };
        var offline = new GameAIClient();
        if ((await offline.RunAsync(line)).Text != line.fallback) throw new Exception("Offline");

        var provider = DelegateModel.FromBlocking((_, token) => "风停了。");
        var client = new GameAIClient(provider);
        if ((await client.RunAsync(line)).Text != "风停了。") throw new Exception("Dispatch");

        var delayed = new DelegateModel(async (_, token) =>
        {
            await Task.Delay(Timeout.Infinite, token);
            return "late";
        });
        var bounded = new GameAIClient(delayed, new GameProfile(640, 24, 80, 100));
        if ((await bounded.RunAsync(line)).Reason != ReplyReason.Timeout) throw new Exception("Timeout");

        var intent = new GameCue
        {
            id = "ask", kind = GameTask.Intent, input = "几时开？", fallback = "other",
            options = new[] { new GameOption { id = "time", label = "几点开船" },
                              new GameOption { id = "other", label = "其他" } }
        };
        var matcher = new GameAIClient(intents: new IntentMatcher(new Embeddings()));
        if ((await matcher.RunAsync(intent)).ChoiceId != "time") throw new Exception("Intent");
        var search = await matcher.SearchAsync(new SearchRequest { id = "book", input = "boat", entries = intent.options, limit = 1 });
        if (search.Reason != ReplyReason.Ok || search.Matches.Length != 1 || search.Matches[0] != "time")
            throw new Exception("Search " + search.Reason);
        var route = new ControlRequest
        {
            id = "route", input = "go", actorId = "lin", revision = 3, fallback = "stop",
            options = new[] {
                new ControlOption { id = "go", label = "pier", action = "walk", pace = 0.6f, targetId = "dock" },
                new ControlOption { id = "stop", label = "wait", action = "stop" }
            }
        };
        var move = await matcher.DecideAsync(route);
        if (!move.IsCurrent("lin", 3) || move.Action != "walk") throw new Exception("Control");
        var picture = await new MediaClient().GenerateAsync(new MediaRequest
            { id = "card", kind = "image", prompt = "river", width = 512, height = 512, fallbackAssetId = "dusk" });
        if (picture.AssetId != "dusk") throw new Exception("Media");
        Console.WriteLine("Mono managed checks passed: offline, dispatch, timeout, intent, search, control, media.");
    }
}
