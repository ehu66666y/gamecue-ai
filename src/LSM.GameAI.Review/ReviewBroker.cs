using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace LSM.GameAI.Review;

internal interface IReviewModel : IDisposable
{
    Task<string> GenerateAsync(string system, string user, IReadOnlyList<string> choiceIds,
        CancellationToken cancellationToken);
}

internal sealed class ReviewBroker(ReviewSettings settings, IReviewModel? model, TimeProvider clock)
{
    private readonly object _gate = new();
    private readonly HashSet<string> _attempts = new(StringComparer.Ordinal);
    private readonly Queue<long> _minute = new();
    private readonly Queue<(long Started, string Fingerprint)> _recent = new();
    private readonly byte[] _salt = RandomNumberGenerator.GetBytes(32);
    private int _inFlight;

    internal static string SystemMessage { get; } = LoadInstructions();

    private static string LoadInstructions()
    {
        using var input = typeof(ReviewBroker).Assembly.GetManifestResourceStream("GameCue.Reviewer")
            ?? throw new InvalidOperationException();
        using var reader = new StreamReader(input, Encoding.UTF8);
        return reader.ReadToEnd();
    }

    // Reserve before dispatch, retain the ID for the entire bounded process budget, and never refund
    // errors or cancellations. No queue, retries, or cross-player cache of decisions.
    private string? Reserve(ReviewRequest request, string prompt)
    {
        string? fingerprint = request.ActorHash == null ? null : Convert.ToHexString(
            HMACSHA256.HashData(_salt, Encoding.UTF8.GetBytes($"{request.ActorHash}/{request.Revision}/{prompt}")));
        lock (_gate)
        {
            long now = clock.GetTimestamp();
            while (_minute.TryPeek(out long time) && clock.GetElapsedTime(time, now) >= TimeSpan.FromMinutes(1))
                _minute.Dequeue();
            while (_recent.TryPeek(out var item) && clock.GetElapsedTime(item.Started, now) >= TimeSpan.FromSeconds(2))
                _recent.Dequeue();
            if (_attempts.Contains(request.Id) ||
                (fingerprint != null && _recent.Any(item => item.Fingerprint == fingerprint)))
                return "replay";
            if (_attempts.Count >= settings.MaxCalls || _minute.Count >= settings.PerMinute ||
                _inFlight >= settings.Concurrency) return "limit";
            _attempts.Add(request.Id);
            _minute.Enqueue(now);
            if (fingerprint != null) _recent.Enqueue((now, fingerprint));
            _inFlight++;
            return null;
        }
    }

    internal async Task<ReviewReply> ReviewAsync(ReviewRequest request, long started, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (settings.Provider == ReviewProvider.Disabled || model == null) return request.Fallback("disabled");
        var budget = TimeSpan.FromMilliseconds(Math.Min(request.DeadlineMs, settings.BudgetMs));
        if (settings.ContainsSecret(request.Text) || settings.ContainsSecret(request.Lang) ||
            request.Choices.Any(choice => settings.ContainsSecret(choice.Label)))
            return request.Fallback("invalid");
        // Do not disclose recognizable control attempts or withdrawals to another process.
        // The CPU adapter applies the same veto directly, before calling its decoder.
        if (settings.Provider is ReviewProvider.Cloud or ReviewProvider.Lan &&
            (ReviewPolicy.Withhold(request.Text) || request.Choices.Any(c => ReviewPolicy.ControlLabel(c.Label))))
            return request.Fallback("invalid");
        string prompt;
        try { prompt = ReviewWire.Prompt(request); }
        catch (JsonException) { return request.Fallback("invalid"); }
        var remaining = budget - clock.GetElapsedTime(started);
        cancellationToken.ThrowIfCancellationRequested();
        if (remaining <= TimeSpan.Zero) return request.Fallback("timeout");

        using var expiry = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        expiry.CancelAfter(remaining);
        string? rejected = Reserve(request, prompt);
        if (rejected != null) return request.Fallback(rejected);
        try
        {
            // A slow native backend may return after cancellation. Stop waiting, keep its slot occupied
            // until the actual operation finishes, and discard all results beyond the deadline.
            var reply = await RunReservedAsync(request, prompt, expiry.Token).WaitAsync(expiry.Token);
            cancellationToken.ThrowIfCancellationRequested();
            return expiry.IsCancellationRequested || clock.GetElapsedTime(started) >= budget
                ? request.Fallback("timeout") : reply;
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return request.Fallback("timeout");
        }
    }

    private async Task<ReviewReply> RunReservedAsync(ReviewRequest request, string prompt, CancellationToken cancellationToken)
    {
        try
        {
            cancellationToken.ThrowIfCancellationRequested();
            var answer = await model!.GenerateAsync(SystemMessage, prompt,
                request.Choices.Select(c => c.Id).ToArray(), cancellationToken);
            cancellationToken.ThrowIfCancellationRequested();
            var source = settings.Provider switch
            {
                ReviewProvider.Cloud => "remote",
                ReviewProvider.Lan => "lan",
                ReviewProvider.Gguf => "gguf",
                _ => throw new InvalidOperationException()
            };
            return ReviewWire.ValidateAnswer(request, answer, source);
        }
        catch (OperationCanceledException) { return request.Fallback("timeout"); }
        catch (JsonException) { return request.Fallback("invalid"); }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            // Never send upstream diagnostics, prompts, native paths or credentials to the game or log.
            return request.Fallback("unavailable");
        }
        finally
        {
            lock (_gate) _inFlight--;
        }
    }
}
