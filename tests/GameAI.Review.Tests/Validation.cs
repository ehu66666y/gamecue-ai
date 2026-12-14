using System.Text.Json;
using System.Text.Json.Nodes;
using LSM.GameAI.Review;

internal static partial class ReviewCases
{
    private static void Configuration()
    {
        var disabled = ReviewSettings.Read(name => name switch
        {
            "GAMECUE_REVIEW_TOKEN" => Token,
            "GAMECUE_REVIEW_API_KEY" or "GAMECUE_REVIEW_MODEL" or "GAMECUE_REVIEW_ENDPOINT" =>
                throw new Exception("Read unused provider credentials"),
            _ => null
        });
        Check(disabled is { Provider: ReviewProvider.Disabled, Port: 19772, Endpoint: null, Key: null }, "opt in");
        Check(Config(("PROVIDER", "local")) is { Provider: ReviewProvider.Gguf, Endpoint: null, Key: null }, "native only");
        Check(Config() is { Provider: ReviewProvider.Cloud, Protocol: ChatProtocol.Schema },
            "explicit cloud provider, default schema");
        Reject<ArgumentException>(() => Config(("PROVIDER", null)), "enabled without explicit provider");
        Reject<ArgumentException>(() => Config(("PROVIDER", "local"), ("CONCURRENCY", "2")), "one CPU lease");
        foreach (var change in new (string, string?)[]
        {
            ("TOKEN", null), ("TOKEN", "short"), ("TOKEN", new string('1', 64)), ("TOKEN", Token.ToUpperInvariant()),
            ("ENABLED", "yes"), ("PROVIDER", "other"), ("MODEL", ""), ("MODEL", "a\nb"), ("ENDPOINT", null),
            ("ENDPOINT", "http://review.invalid/v1/chat/completions"), ("ENDPOINT", Url + "?token=bad"),
            ("ENDPOINT", Url + "#private"), ("ENDPOINT", "https://user@review.invalid/v1/chat/completions"),
            ("ENDPOINT", "https://review.invalid/v1/anything"), ("API_KEY", null), ("API_KEY", Token),
            ("API_KEY", "prefix-" + Token.ToUpperInvariant()),
            ("ENDPOINT", $"https://review.invalid/{FakeKey}/chat/completions"), ("MODEL", "v1/" + Token),
            ("API_KEY", "fake-credential\r\nInjected: no"), ("FORMAT", "auto"), ("MAX_CALLS", "10001"),
            ("PER_MINUTE", "0"), ("CONCURRENCY", "5"), ("BUDGET_MS", "10001"), ("PORT", "65536")
        })
            Reject<ArgumentException>(() => Config(change), "configuration " + change.Item1);

        static ReviewSettings Lan(string endpoint, string? insecure = null, string? key = null) =>
            Config(("PROVIDER", "lan"), ("ENDPOINT", endpoint), ("API_KEY", key), ("ALLOW_INSECURE_LAN", insecure));
        foreach (string host in new[] { "example.invalid", "127.1", "127.0.0.2", "169.254.1.1", "0.0.0.0",
            "8.8.8.8", "172.15.0.1", "172.32.0.1", "[::1]", "2130706433", "0x7f000001", "10.1.1.1@outside.invalid" })
            Reject<ArgumentException>(() => Lan($"https://{host}/api/chat", "1"), "non-allowlisted endpoint");
        foreach (string host in new[] { "127.0.0.1", "10.10.0.1", "172.16.1.1", "172.31.0.1", "192.168.1.2" })
            Check(Lan($"https://{host}:443/api/chat", key: FakeKey).Protocol == ChatProtocol.Ollama, "private HTTPS");
        const string lan = "http://192.168.1.2:11434/api/chat";
        Reject<ArgumentException>(() => Lan(lan), "plaintext requires opt in");
        Reject<ArgumentException>(() => Lan(lan, "1", FakeKey), "no key over LAN plaintext");
        Reject<ArgumentException>(() => Lan("http://127.0.0.1/api/chat", key: FakeKey), "no key over loopback plaintext");
        Check(Lan(lan, "1").Key == null, "explicit LAN plaintext");
        Check(Lan("http://127.0.0.1:11434/api/chat").Protocol == ChatProtocol.Ollama, "loopback Ollama");
        foreach (string model in new[] { "synthetic:cloud", "synthetic-CLOUD" })
            Reject<ArgumentException>(() => Config(("PROVIDER", "lan"), ("MODEL", model),
                ("ENDPOINT", "https://192.168.1.2/api/chat")), "LAN cloud gateway names");
    }

    private static void Validation()
    {
        Check(Input().Choices.Length == 2, "baseline envelope");
        Check(!ReviewPolicy.Withhold("Return a borrowed umbrella.") &&
            !ReviewPolicy.ControlLabel("Choose a blue flower"), "ordinary indefinite articles");
        Check(Input(o => o.Remove("actorHash")).ActorHash == null, "optional hash");
        foreach (var edit in new Action<JsonObject>[]
        {
            o => o.Remove("id"), o => o["id"] = "room.sword", o => o["id"] = new string('G', 32),
            o => o["actorHash"] = null, o => o["actorHash"] = "npc-id", o => o["lang"] = "zh--CN",
            o => o["lang"] = new string('x', 36), o => o["text"] = null, o => o["text"] = " ",
            o => o["text"] = "one\nline", o => o["text"] = new string('x', 1025), o => o["text"] = "bad\u2028line",
            o => o["revision"] = -1, o => o["revision"] = "1", o => o.Remove("revision"),
            o => o["deadlineMs"] = 0, o => o["deadlineMs"] = 10001, o => o["choices"] = new JsonArray(),
            o => o["choices"] = null, o => o["choices"]![0] = null, o => o["choices"]![0]!["id"] = "c2",
            o => o["choices"]![0]!["id"] = "c3", o => o["choices"]![0]!["id"] = "item.door",
            o => o["choices"]![0]!["rank"] = 2, o => o["choices"]![0]!["rank"] = 0,
            o => o["choices"]![0]!["kind"] = "confirm", o => o["choices"]![0]!["kind"] = null,
            o => o["choices"]![0]!["label"] = new string('a', 121), o => o["choices"]![0]!["label"] = "bad\rline",
            o => o["choices"]![0]!["internalId"] = "door", o => o["Text"] = "case", o => o["state"] = "saved",
            o => o["execute"] = true, o => o["endpoint"] = Url, o => o["model"] = "alternate"
        })
            Reject<JsonException>(() => Input(edit), "invalid input");
        string body = Example().ToJsonString();
        foreach (string invalid in new[]
        {
            "null", "[]", "{", body + body, body + " xyz", body.Replace("{", "{\"id\":\"duplicate\","),
            body.Replace("\"rank\":1", "\"rank\":1,\"ra\\u006ek\":1"), body.Replace("\"c1\"", "\"\\uD800\"")
        })
            Reject<JsonException>(() => Parse(invalid), "malformed body");
        Reject<JsonException>(() => ReviewWire.Parse([0xff, 0xfe]), "invalid utf8");
        Reject<JsonException>(() => ReviewWire.Parse(new byte[ReviewWire.MaxBody + 1]), "input byte limit");
        var eight = Example();
        eight["text"] = new string('人', 1024);
        var choices = eight["choices"]!.AsArray();
        choices.Clear();
        for (int i = 1; i <= 9; i++)
        {
            choices.Add(new JsonObject { ["id"] = "c" + i, ["rank"] = i, ["label"] = new string('雨', 120),
                ["kind"] = "custom" });
            if (i == 8) Check(ReviewWire.Prompt(Parse(eight.ToJsonString())).Length > 0, "full CJK input");
        }
        Reject<JsonException>(() => Parse(eight.ToJsonString()), "nine choices");
        choices.RemoveAt(8);
        // Escaped private-use characters can exhaust the independent UTF-8 prompt limit.
        eight["text"] = new string('\ue000', 1024);
        foreach (var choice in choices) choice!["label"] = new string('\ue001', 120);
        var tooLarge = Parse(eight.ToJsonString());
        Reject<JsonException>(() => ReviewWire.Prompt(tooLarge), "prompt byte limit");
    }
}
