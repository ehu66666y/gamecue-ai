using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.Extensions.Logging;
using HttpProtocols = Microsoft.AspNetCore.Server.Kestrel.Core.HttpProtocols;

namespace LSM.GameAI.Review;

internal static class ReviewServer
{
    internal static WebApplication Create(ReviewSettings settings, IReviewModel? model, bool ephemeralPort = false)
    {
        // Empty builder excludes appsettings, command-line URLs, hosting startup plugins and framework logs.
        var builder = WebApplication.CreateEmptyBuilder(new WebApplicationOptions());
        builder.Logging.ClearProviders();
        builder.WebHost.UseKestrelCore().ConfigureKestrel(options =>
        {
            options.AddServerHeader = false;
            options.Limits.MaxConcurrentConnections = 16;
            options.Limits.MaxRequestBodySize = ReviewWire.MaxBody;
            options.Limits.MaxRequestHeadersTotalSize = 8192;
            options.Limits.RequestHeadersTimeout = TimeSpan.FromSeconds(5);
            options.Limits.KeepAliveTimeout = TimeSpan.FromSeconds(10);
            options.Listen(IPAddress.Loopback, ephemeralPort ? 0 : settings.Port,
                listen => listen.Protocols = HttpProtocols.Http1);
        });
        var app = builder.Build();
        var broker = new ReviewBroker(settings, model, TimeProvider.System);
        app.Run(http => RespondAsync(http, settings, broker, app.Lifetime.ApplicationStopping));
        return app;
    }

    private static async Task RespondAsync(HttpContext http, ReviewSettings settings, ReviewBroker broker,
        CancellationToken stopping)
    {
        long started = TimeProvider.System.GetTimestamp();
        var request = http.Request;
        var response = http.Response;
        response.Headers.CacheControl = "no-store";
        response.Headers.XContentTypeOptions = "nosniff";
        if (request.Host.Value != $"127.0.0.1:{http.Connection.LocalPort}" || request.Headers.ContainsKey("Origin") ||
            request.Headers.Keys.Any(k => k.StartsWith("Sec-Fetch-", StringComparison.OrdinalIgnoreCase)))
        {
            response.StatusCode = 403;
            return;
        }
        if (request.Headers.Authorization.Count != 1 || !CryptographicOperations.FixedTimeEquals(
            settings.Authorization, Encoding.UTF8.GetBytes(request.Headers.Authorization.ToString())))
        {
            response.StatusCode = 401;
            return;
        }
        if (http.Features.Get<IHttpRequestFeature>()?.RawTarget != "/v1/review")
        {
            response.StatusCode = 404;
            return;
        }
        if (!HttpMethods.IsPost(request.Method))
        {
            response.StatusCode = 405;
            return;
        }
        if (request.Headers.ContainsKey("Content-Encoding") ||
            !MediaTypeHeaderValue.TryParse(request.ContentType, out var type) || !ReviewWire.JsonContentType(type))
        {
            response.StatusCode = 415;
            return;
        }
        if (request.ContentLength > ReviewWire.MaxBody)
        {
            // Kestrel cannot drain a body above its hard limit. Advertise the close before returning.
            response.Headers.Connection = "close";
            response.StatusCode = 413;
            return;
        }
        using var cancelled = CancellationTokenSource.CreateLinkedTokenSource(http.RequestAborted, stopping);
        try
        {
            ReviewRequest envelope;
            using (var read = CancellationTokenSource.CreateLinkedTokenSource(cancelled.Token))
            {
                read.CancelAfter(TimeSpan.FromSeconds(3));
                var body = await ReviewWire.ReadBoundedAsync(request.Body, ReviewWire.MaxBody, read.Token);
                envelope = ReviewWire.Parse(body.Span);
                if (settings.ContainsSecret(envelope.Id) || settings.ContainsSecret(envelope.ActorHash))
                    throw new JsonException(); // Never echo a configured credential as correlation data.
            }
            var advice = await broker.ReviewAsync(envelope, started, cancelled.Token);
            await response.WriteAsJsonAsync(advice, ReviewWire.Json, cancelled.Token);
        }
        catch (BadHttpRequestException error)
        {
            response.Headers.Connection = "close";
            response.StatusCode = error.StatusCode;
        }
        catch (JsonException) { response.StatusCode = 400; }
        catch (OperationCanceledException) when (!cancelled.IsCancellationRequested)
        {
            response.Headers.Connection = "close";
            response.StatusCode = 408;
        }
        catch (OperationCanceledException) { http.Abort(); }
        catch (IOException) { http.Abort(); }
    }
}
