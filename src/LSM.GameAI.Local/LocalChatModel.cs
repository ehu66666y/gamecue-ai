using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;

namespace LSM.GameAI.Local;

internal sealed class LoopbackEndpoint : IDisposable
{
    private readonly HttpClient _http;
    internal string? Model { get; }

    internal LoopbackEndpoint(int port, int maxBytes) : this(null, port, maxBytes, false) { }

    internal LoopbackEndpoint(string model, int port, int maxBytes) : this(model, port, maxBytes, true) { }

    private LoopbackEndpoint(string? model, int port, int maxBytes, bool requireModel)
    {
        if (requireModel && (string.IsNullOrWhiteSpace(model) || model.Length > 160 ||
            model.Any(char.IsControl) || model.EndsWith(":cloud", StringComparison.OrdinalIgnoreCase)
            || model.EndsWith("-cloud", StringComparison.OrdinalIgnoreCase)))
            throw new ArgumentException("A local model name is required.", nameof(model));
        Model = model;
        if (port is < 1 or > 65535) throw new ArgumentOutOfRangeException(nameof(port));
        _http = new HttpClient(new SocketsHttpHandler
        {
            UseProxy = false,
            UseCookies = false,
            AllowAutoRedirect = false,
            AutomaticDecompression = DecompressionMethods.None,
            MaxResponseHeadersLength = 16,
            PooledConnectionLifetime = TimeSpan.FromMinutes(5),
        })
        {
            BaseAddress = new Uri($"http://127.0.0.1:{port}/v1/"),
            Timeout = TimeSpan.FromMinutes(2),
            MaxResponseContentBufferSize = maxBytes
        };
    }

    internal async Task<JsonDocument> SendAsync<T>(string path, T body, CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, path)
        {
            Content = new ByteArrayContent(JsonSerializer.SerializeToUtf8Bytes(body))
        };
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseContentRead,
            cancellationToken).ConfigureAwait(false);
        response.EnsureSuccessStatusCode();
        var bytes = await response.Content.ReadAsByteArrayAsync(cancellationToken).ConfigureAwait(false);
        return JsonDocument.Parse(bytes, new JsonDocumentOptions
        {
            MaxDepth = 16, AllowDuplicateProperties = false
        });
    }

    public void Dispose() => _http.Dispose();
}

/// <summary>OpenAI-compatible Chat Completions on a fixed IPv4 loopback address.</summary>
public sealed class LocalChatModel : IGameModel, IDisposable
{
    private readonly LoopbackEndpoint _endpoint;

    public LocalChatModel(string model, int port = 8080)
        => _endpoint = new LoopbackEndpoint(model, port, 64 * 1024);

    public async Task<string> GenerateAsync(ModelPrompt prompt, CancellationToken cancellationToken)
    {
        var body = new
        {
            model = _endpoint.Model,
            messages = new[]
            {
                new { role = "system", content = prompt.System },
                new { role = "user", content = prompt.User }
            },
            max_tokens = prompt.MaxTokens,
            temperature = prompt.Temperature,
            stream = false
        };
        using var doc = await _endpoint.SendAsync("chat/completions", body, cancellationToken)
            .ConfigureAwait(false);
        var choice = doc.RootElement.GetProperty("choices")[0];
        if (choice.TryGetProperty("finish_reason", out var reason) && reason.GetString() != "stop")
            return "";
        var message = choice.GetProperty("message");
        if (message.TryGetProperty("role", out var role) && role.GetString() != "assistant") return "";
        if (message.TryGetProperty("tool_calls", out var tools) &&
            tools.ValueKind != JsonValueKind.Null && tools.GetArrayLength() != 0) return "";
        return message.GetProperty("content").GetString() ?? "";
    }

    public void Dispose() => _endpoint.Dispose();
}
