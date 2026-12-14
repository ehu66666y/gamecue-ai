using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;

namespace LSM.GameAI.Review;

internal sealed class ChatReviewModel : IReviewModel
{
    internal const int MaxProviderBody = 16 * 1024;
    // Provider JSON schema is nested more deeply than either untrusted input envelope.
    private static readonly JsonSerializerOptions Outbound = new(ReviewWire.Json) { MaxDepth = 12 };
    private readonly ReviewSettings _settings;
    private readonly HttpClient _client;

    internal static SocketsHttpHandler Transport(int concurrency) => new()
    {
        UseCookies = false,
        UseProxy = false,
        AllowAutoRedirect = false,
        AutomaticDecompression = DecompressionMethods.None,
        ActivityHeadersPropagator = null,
        MaxResponseHeadersLength = 16,
        MaxConnectionsPerServer = concurrency,
        MaxResponseDrainSize = 0,
        PooledConnectionLifetime = TimeSpan.FromMinutes(2)
    };

    internal ChatReviewModel(ReviewSettings settings, HttpMessageHandler? handler = null)
    {
        if (settings.Provider is not (ReviewProvider.Cloud or ReviewProvider.Lan))
            throw new InvalidOperationException();
        _settings = settings;
        _client = new HttpClient(handler ?? Transport(settings.Concurrency))
        {
            Timeout = Timeout.InfiniteTimeSpan // The broker owns one end-to-end deadline.
        };
    }

    private byte[] Payload(string system, string user, IReadOnlyList<string> ids)
    {
        var messages = new[]
        {
            new { role = "system", content = system },
            new { role = "user", content = user }
        };
        var schema = new
        {
            type = "object",
            additionalProperties = false,
            required = new[] { "decision", "choiceId" },
            properties = new
            {
                decision = new { type = "string", @enum = new[] { "preview", "clarify", "abstain" } },
                choiceId = new { type = new[] { "string", "null" }, @enum = ids.Cast<string?>().Append(null).ToArray() }
            }
        };
        const int tokens = 256;
        object payload = _settings.Protocol switch
        {
            ChatProtocol.Schema => new
            {
                _settings.Model, messages, stream = false, max_completion_tokens = tokens,
                response_format = new
                {
                    type = "json_schema",
                    json_schema = new { name = "gamecue_review", strict = true, schema }
                }
            },
            ChatProtocol.JsonObject => new
            {
                _settings.Model, messages, stream = false, max_tokens = tokens,
                response_format = new { type = "json_object" }
            },
            ChatProtocol.Ollama => new
            {
                _settings.Model, messages, stream = false, think = false, format = schema,
                options = new { num_predict = tokens, temperature = 0 }
            },
            _ => throw new InvalidOperationException()
        };
        var body = JsonSerializer.SerializeToUtf8Bytes(payload, Outbound);
        if (body.Length > MaxProviderBody) throw new JsonException();
        return body;
    }

    public async Task<string> GenerateAsync(string system, string user, IReadOnlyList<string> choiceIds,
        CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        using var request = new HttpRequestMessage(HttpMethod.Post, _settings.Endpoint)
        {
            Content = new ByteArrayContent(Payload(system, user, choiceIds))
        };
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        if (_settings.Key != null)
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _settings.Key);

        cancellationToken.ThrowIfCancellationRequested();
        using var response = await _client.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancellationToken);
        if (response.StatusCode != HttpStatusCode.OK) throw new HttpRequestException();
        var headers = response.Content.Headers;
        if (headers.ContentLength > MaxProviderBody || headers.Contains("Content-Encoding") ||
            !headers.NonValidated.TryGetValues("Content-Type", out var types) || types.Count != 1 ||
            !ReviewWire.JsonContentType(headers.ContentType)) throw new JsonException();
        await using var stream = await response.Content.ReadAsStreamAsync(cancellationToken);
        var bytes = await ReviewWire.ReadBoundedAsync(stream, MaxProviderBody, cancellationToken);
        return Content(bytes, _settings.Protocol, _settings.Provider == ReviewProvider.Lan);
    }

    private static string Content(ReadOnlyMemory<byte> bytes, ChatProtocol protocol, bool privateServer)
    {
        using var document = JsonDocument.Parse(bytes, new JsonDocumentOptions
        {
            AllowDuplicateProperties = false, MaxDepth = 12
        });
        var root = document.RootElement;
        JsonElement message;
        if (protocol == ChatProtocol.Ollama)
        {
            Only(root, "model", "created_at", "message", "done", "done_reason", "total_duration", "load_duration",
                "prompt_eval_count", "prompt_eval_duration", "eval_count", "eval_duration");
            if (Required(root, "done").ValueKind != JsonValueKind.True ||
                Text(root, "done_reason") != "stop") throw new JsonException();
            message = Required(root, "message");
        }
        else
        {
            Only(root, "id", "object", "created", "model", "choices", "usage", "system_fingerprint",
                "service_tier", "prompt_filter_results", "timings");
            if (root.TryGetProperty("timings", out var timings))
            {
                if (!privateServer) throw new JsonException();
                ValidateLlamaTimings(timings);
            }
            var choices = Required(root, "choices");
            if (choices.ValueKind != JsonValueKind.Array || choices.GetArrayLength() != 1)
                throw new JsonException();
            var choice = choices[0];
            Only(choice, "index", "message", "finish_reason", "logprobs", "content_filter_results");
            if (Text(choice, "finish_reason") != "stop" ||
                (choice.TryGetProperty("index", out var index) &&
                (index.ValueKind != JsonValueKind.Number || !index.TryGetInt32(out int i) || i != 0)))
                throw new JsonException();
            message = Required(choice, "message");
        }

        Only(message, "role", "content", "refusal", "tool_calls", "function_call", "annotations", "thinking");
        if (Text(message, "role") != "assistant") throw new JsonException();
        foreach (var field in message.EnumerateObject())
        {
            if (field.Name is "role" or "content" || field.Value.ValueKind == JsonValueKind.Null) continue;
            if (field.Name == "thinking" && field.Value.ValueKind == JsonValueKind.String && field.Value.GetString() == "") continue;
            if (field.Name is "annotations" or "tool_calls" && field.Value.ValueKind == JsonValueKind.Array &&
                field.Value.GetArrayLength() == 0) continue;
            throw new JsonException();
        }
        return Text(message, "content");
    }

    // llama.cpp b13171 adds numeric counters beside the standard choices.
    // They are never sent back to the game or used to select an action.
    private static void ValidateLlamaTimings(JsonElement timings)
    {
        Only(timings, "cache_n", "prompt_n", "predicted_n", "prompt_ms", "prompt_per_token_ms",
            "prompt_per_second", "predicted_ms", "predicted_per_token_ms", "predicted_per_second");
        foreach (var name in new[] { "cache_n", "prompt_n", "predicted_n" })
        {
            var count = Required(timings, name);
            if (count.ValueKind != JsonValueKind.Number || !count.TryGetInt32(out var n) || n < 0)
                throw new JsonException();
        }
        foreach (var field in timings.EnumerateObject())
        {
            if (field.Value.ValueKind != JsonValueKind.Number || !field.Value.TryGetDouble(out var value)
                || !double.IsFinite(value) || value < 0)
                throw new JsonException();
        }
    }

    private static void Only(JsonElement owner, params string[] allowed)
    {
        if (owner.ValueKind != JsonValueKind.Object || owner.EnumerateObject().Any(p => !allowed.Contains(p.Name)))
            throw new JsonException();
    }

    private static JsonElement Required(JsonElement owner, string name) =>
        owner.TryGetProperty(name, out var value) ? value : throw new JsonException();

    private static string Text(JsonElement owner, string name)
    {
        var value = Required(owner, name);
        return value.ValueKind == JsonValueKind.String ? value.GetString()! : throw new JsonException();
    }

    public void Dispose() => _client.Dispose();
}
