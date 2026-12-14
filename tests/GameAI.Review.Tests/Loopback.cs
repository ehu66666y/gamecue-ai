using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using LSM.GameAI.Review;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Logging;

internal static partial class ReviewCases
{
    private static async Task LoopbackAsync()
    {
        int calls = 0, redirected = 0, disclosed = 0;
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var aborted = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var partial = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var closed = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var builder = WebApplication.CreateEmptyBuilder(new WebApplicationOptions());
        builder.Logging.ClearProviders();
        builder.WebHost.UseKestrelCore().ConfigureKestrel(s => s.Listen(IPAddress.Loopback, 0));
        await using var fake = builder.Build();
        fake.Run(async http =>
        {
            if (http.Request.Path == "/unexpected")
            {
                Interlocked.Increment(ref redirected);
                return;
            }
            Interlocked.Increment(ref calls);
            var body = await JsonNode.ParseAsync(http.Request.Body, cancellationToken: http.RequestAborted);
            var prompt = JsonNode.Parse((string)body!["messages"]![1]!["content"]!)!;
            if (http.Request.Headers.ContainsKey("Authorization") ||
                http.Request.Headers.ContainsKey("Cookie") || http.Request.Headers.ContainsKey("traceparent") ||
                prompt.AsObject().Count != 3 || body.ToJsonString().Contains(Token) || body.ToJsonString().Contains(FakeKey))
                Interlocked.Increment(ref disclosed);
            string? text = (string?)prompt["text"];
            if (text == "redirect")
            {
                http.Response.StatusCode = 307;
                http.Response.Headers.Location = "/unexpected";
                return;
            }
            if (text is "stall" or "disconnect")
            {
                if (text == "disconnect") entered.TrySetResult();
                try { await Task.Delay(Timeout.InfiniteTimeSpan, http.RequestAborted); }
                catch (OperationCanceledException) { if (text == "disconnect") aborted.TrySetResult(); }
                return;
            }
            http.Response.ContentType = "application/json";
            if (text == "partial response")
            {
                await http.Response.WriteAsync("{");
                await http.Response.Body.FlushAsync();
                partial.TrySetResult();
                try { await Task.Delay(Timeout.InfiniteTimeSpan, http.RequestAborted); }
                catch (OperationCanceledException) { closed.TrySetResult(); }
                return;
            }
            if (text == "overflow")
            {
                await http.Response.WriteAsync(new string(' ', 1024));
                await http.Response.Body.FlushAsync();
                await http.Response.WriteAsync(new string(' ', ChatReviewModel.MaxProviderBody) + Envelope(Preview));
                return;
            }
            if (http.Request.Path == "/api/chat")
            {
                if ((int)body["options"]!["num_predict"]! != 256 || (bool)body["stream"]! ||
                    body["format"]!["properties"]!["choiceId"] == null)
                    throw new Exception("Bad Ollama schema");
                await http.Response.WriteAsJsonAsync(new
                {
                    done = true, done_reason = text == "short" ? "length" : "stop",
                    message = new { role = "assistant", content = Clarify }
                });
                return;
            }
            http.Response.Headers.SetCookie = "fake=discard";
            await http.Response.WriteAsync(text switch
            {
                "malformed" => "not JSON",
                "injection" => Envelope("""{"decision":"preview","choiceId":"c1","confirm":true}"""),
                "wrong id" => Envelope("""{"decision":"preview","choiceId":"c8"}"""),
                _ => Envelope(Preview)
            });
        });
        await fake.StartAsync();
        string upstream = fake.Urls.Single();
        Check(upstream.StartsWith("http://127.0.0.1:", StringComparison.Ordinal), "local fake only");

        ReviewSettings ForPath(string path) => Config(("PROVIDER", "lan"), ("ENDPOINT", upstream + path),
            ("API_KEY", null), ("PER_MINUTE", "30"), ("CONCURRENCY", "3"));
        var settings = ForPath("/v1/chat/completions");
        using var model = new ChatReviewModel(settings);
        await using var server = ReviewServer.Create(settings, model, ephemeralPort: true);
        await server.StartAsync();
        using var http = new HttpClient(ChatReviewModel.Transport(4))
        {
            BaseAddress = new Uri(server.Urls.Single()), Timeout = TimeSpan.FromSeconds(5)
        };
        Check(http.BaseAddress.Host == "127.0.0.1", "review on loopback only");
        async Task<(int Status, string Body)> Send(string body, Action<HttpRequestMessage>? edit = null,
            CancellationToken token = default)
        {
            using var post = new HttpRequestMessage(HttpMethod.Post, "/v1/review")
            {
                Content = new StringContent(body, Encoding.UTF8, "application/json")
            };
            post.Headers.Authorization = new AuthenticationHeaderValue("Bearer", Token);
            edit?.Invoke(post);
            using var result = await http.SendAsync(post, token);
            Check(result.Headers.CacheControl?.NoStore == true &&
                !result.Headers.Contains("Access-Control-Allow-Origin"), "no cache or CORS");
            return ((int)result.StatusCode, await result.Content.ReadAsStringAsync(token));
        }
        string original = Example().ToJsonString();
        foreach (var (edit, expected) in new (Action<HttpRequestMessage>, int)[]
        {
            (m => m.Headers.Authorization = null, 401),
            (m => m.Headers.Authorization = new AuthenticationHeaderValue("Bearer", "wrong"), 401),
            (m => m.Headers.Host = "localhost", 403),
            (m => m.Headers.Add("Origin", "https://example.invalid"), 403),
            (m => m.Headers.Add("Sec-Fetch-Site", "same-origin"), 403),
            (m => m.Method = HttpMethod.Options, 405),
            (m => m.Method = HttpMethod.Get, 405),
            (m => m.RequestUri = new Uri("/v1/review?key=unexpected", UriKind.Relative), 404),
            (m => m.RequestUri = new Uri("/v1/confirm", UriKind.Relative), 404),
            (m => m.Content!.Headers.ContentType = new MediaTypeHeaderValue("text/plain"), 415),
            (m => m.Content!.Headers.ContentType!.CharSet = "utf-16", 415),
            (m => m.Content!.Headers.ContentEncoding.Add("gzip"), 415)
        })
            Check((await Send(original, edit)).Status == expected, "guard " + expected);
        Check((await Send(original + original)).Status == 400, "extra input");
        Check((await Send(original.Replace(new string('d', 64), Token))).Status == 400, "no capability echo");
        Check((await Send(new string(' ', ReviewWire.MaxBody + 1))).Status == 413, "oversize body");
        Check(calls == 0, "no invalid dispatch");
        async Task<JsonObject> Decision(string body, CancellationToken token = default)
        {
            var (status, raw) = await Send(body, token: token);
            Check(status == 200 && !raw.Contains(Player) && !raw.Contains(Token) && !raw.Contains(FakeKey),
                "bounded successful response");
            Check(raw.Length <= 512 && raw.All(char.IsAscii), "portable client response limit");
            return JsonNode.Parse(raw)!.AsObject();
        }
        static string Turn(string text, int deadline = 3000)
        {
            var obj = Example();
            obj["text"] = text;
            obj["deadlineMs"] = deadline;
            return obj.ToJsonString();
        }
        var valid = await Decision(original);
        Check((string?)valid["decision"] == "preview" && (string?)valid["choiceId"] == "c2" &&
            (string?)valid["source"] == "lan" && valid.Count == 7, "actual review");
        Check((string?)(await Decision(original))["reason"] == "replay" && calls == 1, "wire replay");
        var clientInput = Example();
        clientInput.Remove("actorHash");
        var native = await Decision(clientInput.ToJsonString());
        Check(native.Count == 6 && native.Select(p => p.Key).ToHashSet().SetEquals(
            ["id", "revision", "decision", "choiceId", "source", "reason"]) &&
            (string?)native["decision"] == "preview" && (string?)native["choiceId"] == "c2",
            "exact flat Unity and Godot preview");
        var withheld = await Decision(Turn("cancel"));
        Check((string?)withheld["reason"] == "invalid" && calls == 2, "withdrawal blocked before provider");
        foreach (var (text, reason) in new[]
        {
            ("malformed", "invalid"), ("wrong id", "invalid"), ("injection", "invalid"),
            ("overflow", "invalid"), ("redirect", "unavailable"), ("stall", "timeout")
        })
        {
            var result = await Decision(Turn(text, text == "stall" ? 500 : 3000));
            Check((string?)result["decision"] == "abstain" && (string?)result["reason"] == reason &&
                (string?)result["source"] == "local" && !result.ContainsKey("choiceId"), "loopback " + text);
        }
        using var abort = new CancellationTokenSource();
        var pending = Decision(Turn("disconnect"), abort.Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(2));
        abort.Cancel();
        try { await pending; throw new Exception("Cancelled HTTP request returned advice."); }
        catch (OperationCanceledException) { }
        await aborted.Task.WaitAsync(TimeSpan.FromSeconds(2));
        using var disconnect = new CancellationTokenSource();
        var streaming = Decision(Turn("partial response"), disconnect.Token);
        await partial.Task.WaitAsync(TimeSpan.FromSeconds(2));
        disconnect.Cancel();
        try { await streaming; throw new Exception("Cancelled response returned advice."); }
        catch (OperationCanceledException) { }
        await closed.Task.WaitAsync(TimeSpan.FromSeconds(2));
        Check(redirected == 0 && calls == 10, "no redirects or retries");
        var ollama = ForPath("/api/chat");
        using var adapter = new ChatReviewModel(ollama);
        var broker = new ReviewBroker(ollama, adapter, TimeProvider.System);
        Check(await Review(broker) is { Source: "lan", Decision: "clarify", ChoiceId: null }, "Ollama loopback");
        Fallback(await Review(broker, Input(o => o["text"] = "short")), "invalid", "truncated Ollama");
        Check(disclosed == 0, "no forwarding of session data, auth, cookies or traces");
        await server.StopAsync();
        await fake.StopAsync();
    }
}
