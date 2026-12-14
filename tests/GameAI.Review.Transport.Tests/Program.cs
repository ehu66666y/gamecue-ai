// Run with tests/review_transport.py. This same probe also compiles under Unity 2022.3.
using System;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using LSM.GameAI;

internal static class TransportTest
{
    const string Text = "找一把 \"雨伞\" \\ 🔎";
    static int _checks;

    static string Setting(string name) => Environment.GetEnvironmentVariable("GAMECUE_TRANSPORT_" + name)
        ?? throw new InvalidOperationException("Use tests/review_transport.py.");

    static void Check(bool condition, string label)
    {
        _checks++;
        if (!condition) throw new InvalidOperationException(label);
    }

    static string Id()
    {
        using var random = RandomNumberGenerator.Create();
        var bytes = new byte[16];
        random.GetBytes(bytes);
        return BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
    }

    static ReviewRequest Request(int revision, int deadline = 3000, string text = Text, string lang = "zh-Hans",
        string id = null, ReviewChoice[] choices = null)
    {
        choices = choices ?? new[] { new ReviewChoice("c2", "窗边 🔎", "inspect", 1),
            new ReviewChoice("c1", "Bring \"umbrella\" \\", "bring", 2) };
        var request = new ReviewRequest(id ?? Id(), revision, text, lang, deadline, choices);
        if (choices.Length > 0) choices[0] = null; // Must not change the snapshot sent to the broker.
        return request;
    }

    static void InvalidConfiguration(int port, string token)
    {
        try { using var unused = new LoopbackReviewClient(port, token); }
        catch (ArgumentException) { Check(true, "rejected config"); return; }
        Check(false, "bad configuration accepted");
    }

    static async Task Main()
    {
        int port = int.Parse(Setting("PORT"), CultureInfo.InvariantCulture);
        string token = Setting("TOKEN");
        InvalidConfiguration(0, token);
        InvalidConfiguration(65536, token);
        InvalidConfiguration(port, token + "\r\nX: 1");
        InvalidConfiguration(port, "A" + token.Substring(1));
        InvalidConfiguration(port, new string('a', 64));
        int real = int.Parse(Setting("BROKER_PORT"), CultureInfo.InvariantCulture);
        using (var broker = new LoopbackReviewClient(real, Setting("BROKER_TOKEN")))
        {
            string[] kinds = { "bring", "visit", "light", "dialogue", "inspect", "follow", "gesture", "custom" };
            var choices = new ReviewChoice[kinds.Length];
            for (int i = 0; i < kinds.Length; i++)
                choices[i] = new ReviewChoice("c" + (i + 1), new StringBuilder().Insert(0, "🔎", 60).ToString(),
                    kinds[i], kinds.Length - i);
            var request = Request(int.MaxValue, text: new StringBuilder().Insert(0, "🔎", 512).ToString(), choices: choices);
            var reply = await broker.ReviewAsync(request);
            Check(reply.Source == "local" && reply.Decision == "abstain" && reply.Reason == "disabled" &&
                reply.Id == request.Id && reply.Revision == int.MaxValue && reply.ChoiceId == null, "disabled broker");
        }
        using (var wrong = new LoopbackReviewClient(real, token))
            Check((await wrong.ReviewAsync(Request(0))).Reason == "unavailable", "401");

        using var client = new LoopbackReviewClient(port, token);
        foreach (var request in new[] {
            Request(-1), Request(0, 0), Request(0, 10001), Request(0, text: "a\nb"), Request(0, text: "\u3000"),
            Request(0, text: new string('a', 1023) + "🔎"), Request(0, text: "\ud800"),
            Request(0, text: "\u2067a"), Request(0, lang: "zh--Hans"), Request(0, lang: "abcd12345"),
            Request(0, id: new string('A', 32)), Request(0, choices: Array.Empty<ReviewChoice>()),
            Request(0, choices: new ReviewChoice[] { null }),
            Request(0, choices: new[] { new ReviewChoice("c1", "title", "run", 1) }),
            Request(0, choices: new[] { new ReviewChoice("c2", "title", "custom", 1) }),
            Request(0, choices: new[] { new ReviewChoice("c1", new string('a', 121), "visit", 1) }),
            Request(0, choices: new[] { new ReviewChoice("c1", "x", "light", 1), new ReviewChoice("c1", "y", "light", 2) }),
            Request(0, choices: new[] { new ReviewChoice("c1", "x", "light", 1), new ReviewChoice("c2", "y", "light", 1) })
        })
        {
            var reply = await client.ReviewAsync(request);
            Check(reply.Source == "local" && reply.Decision == "abstain" && reply.Reason == "invalid", "bad request");
        }
        try { await client.ReviewAsync(Request(0), new CancellationToken(true)); Check(false, "pre-cancel"); }
        catch (OperationCanceledException) { Check(true, "pre-cancel"); }

        int revision = 0;
        foreach (string row in Setting("CASES").Split(','))
        {
            string[] expected = row.Split('|');
            var request = Request(++revision);
            var reply = await client.ReviewAsync(request);
            Check(reply.Id == request.Id && reply.Revision == request.Revision &&
                reply.Decision == expected[1] && reply.ChoiceId == (expected[2] == "" ? null : expected[2]) &&
                reply.Source == expected[3] && reply.Reason == expected[4], expected[0]);
        }

        var clock = Stopwatch.StartNew();
        Check((await client.ReviewAsync(Request(9000, 250))).Reason == "timeout" &&
            clock.ElapsedMilliseconds < 1500, "header deadline");
        clock.Restart();
        Check((await client.ReviewAsync(Request(9001, 250))).Reason == "timeout" &&
            clock.ElapsedMilliseconds < 1500, "body deadline");
        using var stop = new CancellationTokenSource(250);
        clock.Restart();
        try { await client.ReviewAsync(Request(9002), stop.Token); Check(false, "cancellation"); }
        catch (OperationCanceledException) { Check(clock.ElapsedMilliseconds < 1500, "late cancellation"); }

        Check((await client.ReviewAsync(Request(9003))).Decision == "preview", "reuse after cancellation");
        var pending = client.ReviewAsync(Request(9004));
        await Task.Delay(250);
        client.Dispose();
        Check((await pending).Reason == "unavailable", "dispose in flight");
        Check((await client.ReviewAsync(Request(0))).Reason == "unavailable", "after dispose");
        Console.WriteLine("GAMECUE_REVIEW_TRANSPORT checks=" + _checks);
    }
}
