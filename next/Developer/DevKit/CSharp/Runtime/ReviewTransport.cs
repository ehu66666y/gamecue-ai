using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public sealed class ReviewChoice
    {
        public string Id { get; }
        public string Label { get; }
        public string Kind { get; }
        public int Rank { get; }

        public ReviewChoice(string id, string label, string kind, int rank)
        {
            Id = id;
            Label = label;
            Kind = kind;
            Rank = rank;
        }
    }

    /// <summary>Public choices only. Keep actor data and the real ID mapping on the host.</summary>
    public sealed class ReviewRequest
    {
        public string Id { get; }
        public int Revision { get; }
        public string Text { get; }
        public string Lang { get; }
        public int DeadlineMs { get; }
        public IReadOnlyList<ReviewChoice> Choices { get; }

        public ReviewRequest(string id, int revision, string text, string lang, int deadlineMs,
            ReviewChoice[] choices)
        {
            if (choices == null) throw new ArgumentNullException(nameof(choices));
            if (choices.Length > 8) throw new ArgumentOutOfRangeException(nameof(choices));
            Id = id;
            Revision = revision;
            Text = text;
            Lang = lang;
            DeadlineMs = deadlineMs;
            Choices = Array.AsReadOnly((ReviewChoice[])choices.Clone());
        }

        internal ReviewReply Abstain(string reason) =>
            new ReviewReply(Id, Revision, "abstain", null, "local", reason);
    }

    /// <summary>Advice only. ChoiceId is null unless Decision is preview.</summary>
    public sealed class ReviewReply
    {
        public string Id { get; }
        public int Revision { get; }
        public string Decision { get; }
        public string ChoiceId { get; }
        public string Source { get; }
        public string Reason { get; }

        public ReviewReply(string id, int revision, string decision, string choiceId, string source, string reason)
        {
            Id = id;
            Revision = revision;
            Decision = decision;
            ChoiceId = choiceId;
            Source = source;
            Reason = reason;
        }
    }

    public interface IReviewTransport
    {
        Task<ReviewReply> ReviewAsync(ReviewRequest request, CancellationToken token);
    }

    /// <summary>
    /// Explicit opt-in for a native trusted host. Supply a fresh broker capability at runtime.
    /// No provider URL, model, cloud credential, retry, or executable action crosses this API.
    /// </summary>
    public sealed class LoopbackReviewClient : IReviewTransport, IDisposable
    {
        readonly HttpClient _http;
        readonly string _host;
        readonly CancellationTokenSource _shutdown = new CancellationTokenSource();
        string _token;

        public LoopbackReviewClient(int port, string token)
        {
            if (port < 1 || port > 65535) throw new ArgumentOutOfRangeException(nameof(port));
            if (!ReviewProtocol.ValidToken(token)) throw new ArgumentException("Invalid capability.", nameof(token));
            _host = "127.0.0.1:" + port.ToString(CultureInfo.InvariantCulture);
            _http = new HttpClient(Handler())
            {
                Timeout = Timeout.InfiniteTimeSpan,
                MaxResponseContentBufferSize = ReviewProtocol.MaxReplyBytes
            };
            _token = token;
        }

        static HttpClientHandler Handler()
        {
#if UNITY_WEBGL && !UNITY_EDITOR
            throw new PlatformNotSupportedException("Review requires a native trusted host.");
#else
            return new HttpClientHandler
            {
                UseProxy = false,
                AllowAutoRedirect = false,
                UseCookies = false,
                AutomaticDecompression = DecompressionMethods.None,
                MaxResponseHeadersLength = 8
            };
#endif
        }

        public async Task<ReviewReply> ReviewAsync(ReviewRequest request, CancellationToken token = default)
        {
            var clock = Stopwatch.StartNew();
            token.ThrowIfCancellationRequested();
            if (request == null) throw new ArgumentNullException(nameof(request));
            var capability = Volatile.Read(ref _token);
            if (capability == null) return request.Abstain("unavailable");
            byte[] body = ReviewProtocol.Encode(request);
            if (body == null) return request.Abstain("invalid");
            int left = request.DeadlineMs - (int)clock.ElapsedMilliseconds;
            if (left <= 0) return request.Abstain("timeout");

            ReviewReply answer;
            try
            {
                using var expiry = CancellationTokenSource.CreateLinkedTokenSource(token, _shutdown.Token);
                expiry.CancelAfter(left);
                answer = await PostAsync(request, body, capability, expiry.Token).ConfigureAwait(false);
                if (expiry.IsCancellationRequested) answer = request.Abstain("timeout");
            }
            catch (OperationCanceledException) { answer = request.Abstain("timeout"); }
            catch (Exception error) when (error is HttpRequestException || error is System.IO.IOException ||
                error is ObjectDisposedException || error is System.Net.Sockets.SocketException ||
                error is FormatException || error is WebException)
            {
                // Neither exception details nor server diagnostics belong in the game or logs.
                answer = request.Abstain("unavailable");
            }
            token.ThrowIfCancellationRequested();
            if (Volatile.Read(ref _token) == null) return request.Abstain("unavailable");
            return clock.ElapsedMilliseconds >= request.DeadlineMs ? request.Abstain("timeout") : answer;
        }

        async Task<ReviewReply> PostAsync(ReviewRequest request, byte[] body, string capability, CancellationToken token)
        {
            using var post = new HttpRequestMessage(HttpMethod.Post, "http://" + _host + "/v1/review")
            {
                Content = new ByteArrayContent(body)
            };
            post.Headers.Host = _host; // Also include the port when it is 80.
            post.Headers.Authorization = new AuthenticationHeaderValue("Bearer", capability);
            post.Headers.ConnectionClose = true;
            post.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json") { CharSet = "utf-8" };
            using var response = await _http.SendAsync(post, HttpCompletionOption.ResponseHeadersRead, token)
                .ConfigureAwait(false);
            if (response.StatusCode != HttpStatusCode.OK) return request.Abstain("unavailable");
            if (response.Content == null || !ReviewProtocol.JsonHeaders(response.Content.Headers))
                return request.Abstain("invalid");
            // Some Mono streams do not interrupt an in-progress read on token cancellation alone.
            using var abort = token.Register(response.Dispose);
            using var stream = await response.Content.ReadAsStreamAsync().ConfigureAwait(false);
            byte[] buffer = new byte[ReviewProtocol.MaxReplyBytes + 1];
            int length = 0;
            while (length < buffer.Length)
            {
                int read = await stream.ReadAsync(buffer, length, buffer.Length - length, token).ConfigureAwait(false);
                if (read == 0) break;
                length += read;
            }
            if (length >= buffer.Length || (response.Content.Headers.ContentLength is long n && n != length))
                return request.Abstain("invalid");
            return ReviewProtocol.Decode(request, buffer, length) ?? request.Abstain("invalid");
        }

        public void Dispose()
        {
            if (Interlocked.Exchange(ref _token, null) == null) return;
            _shutdown.Cancel();
            _http.Dispose();
            _shutdown.Dispose();
        }
    }
}
