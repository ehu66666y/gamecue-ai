// Offline Windows CPU probe for Unity's bundled Mono. No UnityEngine or editor process.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

internal static class NativeSmoke
{
    static int checks;

    static void Expect(bool value, string name)
    {
        if (!value) throw new Exception("Native probe failed: " + name);
        checks++;
    }

    static async Task Throws<T>(Task task, string name) where T : Exception
    {
        try { await task; }
        catch (T) { checks++; return; }
        throw new Exception("Missing exception: " + name);
    }

    static async Task Review(NativeBundleRuntime runtime)
    {
        var items = new[]
        {
            new ObservedItem("blue", 1, "蓝伞", new[] { "bring" }, new[] { "rain" }, distance: 6),
            new ObservedItem("red", 1, "红伞", new[] { "bring" }, new[] { "rain" }, distance: 2)
        };
        var context = new TurnContext("mei", 1, items);
        var session = new ScopedTurns(new InteractionSession(1), TurnPolicy.Scoped,
            reviewer: runtime.ReviewAsync, budgetMs: 1500);
        bool preview = false;
        foreach (string query in new[] { "拿你手边最容易够到的那件给我。", "Bring the one with the fewest steps." })
        {
            session.Begin(context, 1, "bring", new[] { "blue", "red" });
            var pending = session.Ask(query, context, 1);
            Expect(pending.Route == "pending" && !pending.CanConfirm, "review waits without authority");
            var result = pending;
            var elapsed = Stopwatch.StartNew();
            while (result.Route == "pending" && elapsed.ElapsedMilliseconds < 2000)
            {
                await Task.Delay(2);
                result = session.Poll(context, 1);
            }
            Expect((result.Route == "preview" && result.TargetId == "red" && result.CanConfirm) ||
                (result.Route == "clarify" && result.Reason == "disagreed" && !result.CanConfirm),
                "review returned only the observed candidate or abstained: " + result.Reason);
            preview |= result.CanConfirm;
            Console.WriteLine("review result={0} target={1} ms={2:F1}", result.Route, result.TargetId, result.ElapsedMs);
            session.Invalidate();
            Expect(!result.CanConfirm, "expired preview");
        }
        Expect(preview, "at least one approved preview");
        Expect(runtime.RankedReviews > 0, "Qwen A/B ranking");
        Console.WriteLine("completed_rankings=" + runtime.RankedReviews);
    }

    static async Task Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        // Python checks bundle.json and forwards the public fields. GameBundle
        // computes both SHA-256 values from the actual sidecar files again.
        var bundle = new GameBundle
        {
            version = 1, runtime = "llama.cpp", storage = "sidecar", threads = int.Parse(args[1]),
            intent = new BundleFile { file = "intent.gguf", bytes = long.Parse(args[2]), sha256 = args[3] },
            generate = new BundleFile { file = "generate.gguf", bytes = long.Parse(args[4]), sha256 = args[5] }
        };
        string root = args[0], path = Path.Combine(root, bundle.intent.file);
        Expect(NativeBundleRuntime.IsSupported && NativeBundleRuntime.IsAvailable, "ABI");
        using (var runtime = new NativeBundleRuntime())
        {
            var timer = Stopwatch.StartNew();
            var client = await bundle.OpenAsync(root, runtime, profile: GameProfile.Authoring,
                onFailure: (stage, error) => throw new Exception(stage, error));
            Console.WriteLine("open_ms={0} tier={1}", timer.ElapsedMilliseconds, client.Tier);
            Expect(client.Tier == DeploymentTier.Generate, "combined bundle");
            var intent = await client.RunAsync(new GameCue
            {
                id = "fare", kind = GameTask.Intent, input = "船票多少钱", fallback = "weather",
                options = new[] { new GameOption { id = "price", label = "船票多少钱" },
                                  new GameOption { id = "weather", label = "暴风雨预报" } }
            });
            Console.WriteLine("intent={0} choice={1} ms={2}", intent.Reason, intent.ChoiceId, intent.ElapsedMs);
            Expect(intent.Reason == ReplyReason.Ok && intent.ChoiceId == "price", "BGE intent");
            var response = await client.RunAsync(new GameCue
            {
                id = "line", kind = GameTask.Dialogue, persona = "船夫", context = "船票两文钱。",
                input = "船票多少钱？", instruction = "只说一句船票的价格。", fallback = "休息中。"
            });
            Console.WriteLine("generation={0} text={1} ms={2}", response.Reason, response.Text, response.ElapsedMs);
            Expect(response.Reason == ReplyReason.Ok && !string.IsNullOrWhiteSpace(response.Text)
                && response.Text != "休息中。", "Qwen generation");
            await Review(runtime);
            var encoder = await runtime.LoadIntentAsync(path, bundle.threads, default);
            using (var second = new NativeBundleRuntime())
                await Throws<InvalidOperationException>(second.LoadIntentAsync(path, bundle.threads, default),
                    "concurrent owners");
            var sample = new[] { "雨衣" };
            await Throws<OperationCanceledException>(encoder.EmbedAsync(sample, new CancellationToken(true)),
                "pre-cancel");
            await Throws<InvalidOperationException>(encoder.EmbedAsync(new[] { "A\0B" }, default), "embedded NUL");
            var batch = Enumerable.Repeat("风大了，赶快靠岸。", 96).ToArray();
            Console.WriteLine("cancellation_probe=start backend abort messages may follow");
            using (var active = new CancellationTokenSource())
            using (var waiting = new CancellationTokenSource())
            {
                var first = encoder.EmbedAsync(batch, active.Token);
                var next = encoder.EmbedAsync(sample, waiting.Token);
                waiting.Cancel();
                await Throws<OperationCanceledException>(next, "queued cancel");
                await Task.Delay(15);
                Expect(!first.IsCompleted, "queued cancellation did not abort active operation");
                active.Cancel();
                await Throws<OperationCanceledException>(first, "in-flight cancel");
            }
            var again = await encoder.EmbedAsync(sample, default);
            Expect(again[0].Length == 512 && again[0].Any(x => x != 0), "recovery");
            var draining = encoder.EmbedAsync(batch, default);
            await Task.Delay(15);
            var close = runtime.CloseAsync();
            Expect(close == runtime.CloseAsync(), "idempotent close");
            await close;
            await Throws<OperationCanceledException>(draining, "close drains active operation");
            await Throws<ObjectDisposedException>(encoder.EmbedAsync(sample, default), "stale client");
            Console.WriteLine("cancellation_probe=passed queued, active, recovery, close, stale client");
        }
        using (var runtime = new NativeBundleRuntime())
        {
            var client = await bundle.OpenAsync(root, runtime, DeploymentTier.Intent);
            Expect(client.Tier == DeploymentTier.Intent, "reopen after release");
        }
        Console.WriteLine("GAMECUE_UNITY_NATIVE checks=" + checks + " failures=0");
    }
}
