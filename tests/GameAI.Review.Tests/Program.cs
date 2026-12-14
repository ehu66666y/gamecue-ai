using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using LSM.GameAI.Review;

await ReviewCases.RunAsync();

internal static partial class ReviewCases
{
    private static readonly string Token = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));
    private const string FakeKey = "synthetic-broker-test-only";
    private const string Url = "https://review.invalid/v1/chat/completions";
    private const string Preview = """{"decision":"preview","choiceId":"c2"}""";
    private const string Clarify = """{"decision":"clarify","choiceId":null}""";
    private const string Abstain = """{"decision":"abstain","choiceId":null}""";
    private const string Player = "请拿靠窗的雨伞";
    private static int _checks;

    internal static async Task RunAsync()
    {
        Configuration();
        Validation();
        await ConversationsAsync();
        await InvalidRepliesAsync();
        await LimitsAsync();
        await CancellationAsync();
        await LoopbackAsync();
        Console.WriteLine($"Review broker passed {_checks} checks with synthetic data and loopback only.");
    }

    private static void Check(bool condition, string name)
    {
        if (!condition) throw new Exception("Failed: " + name);
        _checks++;
    }

    private static void Reject<T>(Action run, string name) where T : Exception
    {
        try { run(); }
        catch (T) { _checks++; return; }
        throw new Exception("Expected rejection: " + name);
    }

    private static ReviewSettings Config(params (string Name, string? Value)[] changes)
    {
        var values = new Dictionary<string, string?>
        {
            ["TOKEN"] = Token, ["ENABLED"] = "1", ["PROVIDER"] = "cloud",
            ["MODEL"] = "vendor/synthetic-v1", ["ENDPOINT"] = Url, ["API_KEY"] = FakeKey
        };
        foreach (var (name, value) in changes) values[name] = value;
        return ReviewSettings.Read(name => values.GetValueOrDefault(name["GAMECUE_REVIEW_".Length..]));
    }

    private static JsonObject Example() => new()
    {
        ["id"] = Guid.NewGuid().ToString("N"),
        ["revision"] = 123456789,
        ["actorHash"] = new string('d', 64),
        ["lang"] = "zh-Hans",
        ["deadlineMs"] = 3000,
        ["text"] = Player,
        ["choices"] = new JsonArray
        {
            new JsonObject { ["id"] = "c1", ["label"] = "拿靠门的雨伞", ["kind"] = "bring", ["rank"] = 1 },
            new JsonObject { ["id"] = "c2", ["label"] = "拿靠窗的雨伞", ["kind"] = "bring", ["rank"] = 2 }
        }
    };

    private static ReviewRequest Parse(string json) => ReviewWire.Parse(Encoding.UTF8.GetBytes(json));

    private static ReviewRequest Input(Action<JsonObject>? edit = null)
    {
        var data = Example();
        edit?.Invoke(data);
        return Parse(data.ToJsonString());
    }

    private static string Envelope(string content) => JsonSerializer.Serialize(new
    {
        choices = new[] { new { index = 0, finish_reason = "stop", message = new { role = "assistant", content } } }
    });

    private static HttpResponseMessage JsonResponse(string payload) => new(HttpStatusCode.OK)
    {
        Content = new StringContent(payload, Encoding.UTF8, "application/json")
    };

    private sealed class FakeHandler(Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> run)
        : HttpMessageHandler
    {
        internal int Sent;
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        {
            Interlocked.Increment(ref Sent);
            return run(request, token);
        }
    }

    private sealed class FakeModel(Func<CancellationToken, Task<string>> run) : IReviewModel
    {
        internal int Sent;
        public Task<string> GenerateAsync(string system, string user, IReadOnlyList<string> choiceIds,
            CancellationToken cancellationToken)
        {
            Interlocked.Increment(ref Sent);
            return run(cancellationToken);
        }
        public void Dispose() { }
    }

    private static Task<ReviewReply> Review(ReviewBroker broker, ReviewRequest? request = null,
        CancellationToken token = default) =>
        broker.ReviewAsync(request ?? Input(), TimeProvider.System.GetTimestamp(), token);

    private static void Fallback(ReviewReply reply, string reason, string test) =>
        Check(reply is { Source: "local", Decision: "abstain", ChoiceId: null } && reply.Reason == reason, test);
}
