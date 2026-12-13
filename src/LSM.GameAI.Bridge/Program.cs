using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using LSM.GameAI;
using LSM.GameAI.Local;
using HttpProtocols = Microsoft.AspNetCore.Server.Kestrel.Core.HttpProtocols;

if (args is ["--help"] or ["-h"])
{
    Console.WriteLine("GameAI.Bridge [--port 19771] [--tier auto|offline|intent|generate] [--profile pocket|standard|authoring] " +
                      "[--model NAME [--upstream-port 8080]] [--embed-model NAME [--embed-port 8081]] " +
                      "[--media-port PORT] [--media-timeout-ms 30000]");
    return 0;
}

try
{
    var settings = CommandLine.Parse(args, bridge: true);
    using var model = settings.OpenModel();
    using var embedder = settings.OpenEmbedder();
    var client = new GameAIClient(model, settings.Profile, embedder == null ? null : new IntentMatcher(embedder), settings.Tier);
    using var adapter = settings.OpenMedia();
    var media = new MediaClient(adapter, adapter, settings.MediaTimeoutMs, settings.Tier);
    string mode = model == null && embedder == null && adapter == null ? "offline" : "local";
    var json = GameJson.CreateOptions();
    var token = Environment.GetEnvironmentVariable("GAMEAI_TOKEN");
    if (token != null && (token.Length < 16 || token.Length > 256 || token.Any(c => c < 33 || c > 126)))
        throw new ArgumentException("GAMEAI_TOKEN must be 16 to 256 printable ASCII characters without spaces.");
    var requiredAuth = token == null ? null : Encoding.ASCII.GetBytes("Bearer " + token);
    var host = $"127.0.0.1:{settings.Port}";

    var builder = WebApplication.CreateSlimBuilder(Array.Empty<string>());
    // Never import listening endpoints from appsettings, command line or ASPNETCORE_URLS.
    builder.Configuration.Sources.Clear();
    builder.Logging.ClearProviders();
    builder.WebHost.ConfigureKestrel(server =>
    {
        server.AddServerHeader = false;
        server.Limits.MaxRequestBodySize = 32 * 1024;
        server.Limits.MaxRequestHeadersTotalSize = 8192;
        server.Limits.MaxConcurrentConnections = 32;
        server.Limits.RequestHeadersTimeout = TimeSpan.FromSeconds(5);
        server.Listen(IPAddress.Loopback, settings.Port, x => x.Protocols = HttpProtocols.Http1);
    });

    await using var app = builder.Build();
    app.Use(async (context, next) =>
    {
        var request = context.Request;
        context.Response.Headers.CacheControl = "no-store";
        if (request.Host.Value != host || request.Headers.ContainsKey("Origin") ||
            request.Headers.ContainsKey("Sec-Fetch-Site"))
        {
            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            return;
        }
        if (requiredAuth != null && !CryptographicOperations.FixedTimeEquals(requiredAuth,
                Encoding.UTF8.GetBytes(request.Headers.Authorization.ToString())))
        {
            context.Response.StatusCode = StatusCodes.Status401Unauthorized;
            return;
        }
        await next(context);
    });

    app.MapGet("/v1/health", () => Results.Json(new
    {
        version = 1,
        mode,
        tier = client.Tier.ToString().ToLowerInvariant(),
        profile = settings.ProfileName,
        chatConfigured = model != null,
        embeddingConfigured = embedder != null,
        mediaConfigured = adapter != null,
        upstreamChecked = false
    }, json));

    MapRequest<GameCue, GameReply>("/v1/run", client.RunWithTierAsync);
    MapRequest<ControlRequest, ControlReply>("/v1/control", client.DecideAsync);
    MapRequest<SearchRequest, SearchReply>("/v1/search", client.SearchAsync);
    MapRequest<MediaRequest, MediaReply>("/v1/media", media.GenerateAsync);

    void MapRequest<TRequest, TReply>(string path, Func<TRequest, DeploymentTier, CancellationToken, Task<TReply>> run)
        where TRequest : class
    {
        Func<HttpContext, Task<IResult>> endpoint = http => Respond(http, run);
        app.MapPost(path, endpoint);
    }

    async Task<IResult> Respond<TRequest, TReply>(HttpContext http,
        Func<TRequest, DeploymentTier, CancellationToken, Task<TReply>> run) where TRequest : class
    {
        if (!http.Request.HasJsonContentType())
            return Results.StatusCode(StatusCodes.Status415UnsupportedMediaType);
        try
        {
            var cue = await JsonSerializer.DeserializeAsync<TRequest>(
                http.Request.Body, json, http.RequestAborted);
            if (cue == null) return Results.BadRequest(new { error = "Missing request." });
            var cap = http.Request.Headers.TryGetValue("X-GameCue-Tier", out var requested)
                ? CommandLine.ParseTier(requested.ToString()) : DeploymentTier.Auto;
            var reply = await run(cue, cap, http.RequestAborted);
            return Results.Json(reply, json);
        }
        catch (BadHttpRequestException error) { return Results.StatusCode(error.StatusCode); }
        catch (JsonException) { return Results.BadRequest(new { error = "Invalid request JSON." }); }
        catch (ArgumentException error) { return Results.BadRequest(new { error = error.Message }); }
        catch (OperationCanceledException) when (http.RequestAborted.IsCancellationRequested)
        {
            return Results.Empty;
        }
    }

    await app.StartAsync();
    Console.WriteLine($"GameCue AI v1 | http://{host} | {settings.ProfileName} | " +
        mode + (requiredAuth == null ? "" : " | token required"));
    await app.WaitForShutdownAsync();
    return 0;
}
catch (Exception error) when (error is ArgumentException or IOException or InvalidOperationException)
{
    Console.Error.WriteLine(error.Message);
    return 2;
}
