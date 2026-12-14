using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    /// <summary>One currently visible candidate, in local rank order. Only PublicLabel leaves the host.</summary>
    public sealed class ReviewOption
    {
        public string TargetId { get; }
        public string PublicLabel { get; }
        public ReviewOption(string targetId, string publicLabel)
        {
            TargetId = targetId;
            PublicLabel = publicLabel;
        }
    }

    /// <summary>An immutable wire request with one optional off-thread dispatch. Never has an execution token.</summary>
    public sealed class ReviewJob
    {
        readonly CancellationTokenSource revoked = new CancellationTokenSource();
        readonly Stopwatch age = Stopwatch.StartNew();
        int sent;
        volatile bool timedOut;
        ReviewReply consensus;
        internal bool Agreed(ReviewReply reply) => reply != null && ReferenceEquals(reply, consensus);
        public ReviewRequest Request { get; }
        public CancellationToken Cancellation { get; }
        internal bool Expired => timedOut || age.ElapsedMilliseconds >= Request.DeadlineMs;
        internal ReviewJob(ReviewRequest request)
        {
            Request = request;
            Cancellation = revoked.Token;
        }

        internal void Retire()
        {
            // A provider's cancellation callback cannot keep the previous selection alive.
            try { revoked.Cancel(); }
            catch (AggregateException) { }
            finally { revoked.Dispose(); }
        }

        /// <summary>
        /// Dispatch at most once. A custom transport must accept calls from a worker.
        /// Cancellation bounds the wait even if the provider ignores its token.
        /// Return to the game's main thread before resampling and calling Finish.
        /// </summary>
        public Task<ReviewReply> QueryAsync(IReviewTransport transport) => Decide(null, transport);

        /// <summary>Use local agreement immediately. Only a valid disputed plan may reach the optional transport.</summary>
        public Task<ReviewReply> DecideAsync(ReviewPlan plan, IReviewTransport transport = null)
        {
            if (plan == null || plan.Original != Request)
                return Task.FromResult(Request.Abstain("invalid"));
            return Decide(plan, transport);
        }

        async Task<ReviewReply> Decide(ReviewPlan plan, IReviewTransport transport)
        {
            if (Cancellation.IsCancellationRequested) return Request.Abstain("cancelled");
            if (Interlocked.Exchange(ref sent, 1) != 0) return Request.Abstain("replay");
            if (Expired) return Request.Abstain("timeout");
            if (plan?.Next == "preview")
            {
                consensus = new ReviewReply(Request.Id, Request.Revision, "preview", plan.ChoiceId, "ensemble", "ok");
                return consensus;
            }
            if (transport == null) return Request.Abstain("unavailable");
            using (var budget = CancellationTokenSource.CreateLinkedTokenSource(Cancellation))
            {
                var token = budget.Token;
                async Task<ReviewReply> Send()
                {
                    if (token.IsCancellationRequested || Expired) return Request.Abstain("timeout");
                    try
                    {
                        return await transport.ReviewAsync(plan?.Request ?? Request, token).ConfigureAwait(false)
                            ?? Request.Abstain("invalid");
                    }
                    catch (Exception) { return Request.Abstain("unavailable"); }
                }
                int remaining = Math.Max(1, Request.DeadlineMs - (int)age.ElapsedMilliseconds);
                var timeout = Task.Delay(remaining, token);
                var send = Task.Run(Send);
                var first = await Task.WhenAny(send, timeout).ConfigureAwait(false);
                // A timer and Stopwatch can cross a millisecond boundary in either order.
                // A provider can also time out sooner. Publish that terminal state before
                // invoking cancellation callbacks or returning control to a paused host.
                var reply = first == send ? await send.ConfigureAwait(false) : null;
                if (reply == null || (reply.Id == Request.Id && reply.Revision == Request.Revision &&
                    reply.Source == "local" && reply.Decision == "abstain" && reply.ChoiceId == null &&
                    reply.Reason == "timeout")) timedOut = true;
                try { budget.Cancel(); }
                catch (AggregateException) { }
                if (Cancellation.IsCancellationRequested) return Request.Abstain("cancelled");
                if (Expired) return Request.Abstain("timeout");
                return reply;
            }
        }
    }

    /// <summary>
    /// One actor, one perception source, one command stream. All coordinator methods are
    /// game-thread only. Ask never contacts a provider. The host explicitly supplies
    /// releasable text and labels, selects a transport, resamples and presents a preview.
    /// </summary>
    public sealed class ReviewCoordinator
    {
        readonly LiveCommands stream;
        readonly InteractionSession ledger;
        readonly Perception senses;
        readonly int ttl;
        readonly bool enabled;
        readonly Dictionary<string, string> scope = new Dictionary<string, string>(StringComparer.Ordinal);
        TurnContext snapshot;
        long epoch, sequence, expires;
        int requestRevision;
        bool changing, interrupted;
        ReviewJob pending;
        string[] targets;
        string action;

        public ReviewCoordinator(InteractionSession world, Perception perception, IDictionary<string, string[]> verbs,
            bool enableReview = false, string[] addresses = null, int ttl = 300)
        {
            ledger = world ?? throw new ArgumentNullException(nameof(world));
            senses = perception ?? throw new ArgumentNullException(nameof(perception));
            stream = new LiveCommands(world, verbs, true, addresses, ttl);
            enabled = enableReview;
            this.ttl = ttl;
        }

        public ScopedTurn Current => stream.Current;
        public bool AwaitingReview => pending != null;
        /// <summary>Private IDs for host-side ranking. Do not include these in the labels.</summary>
        public string[] CandidateIds => scope.Keys.OrderBy(x => x, StringComparer.Ordinal).ToArray();

        bool Live(PerceptionFrame frame) =>
            frame?.Valid == true && frame.Epoch == ledger.Epoch && frame.Tick >= ledger.Now &&
            senses.IsCurrent(frame, frame.Actor, frame.Epoch, frame.Revision, frame.Tick, frame.Sequence);

        static TurnContext Room(PerceptionFrame frame, IReadOnlyDictionary<string, float> playerDistances,
            IReadOnlyDictionary<string, float> horizontal)
        {
            try { return new TurnContext(frame.Actor, frame.Revision, frame.Items, playerDistances, horizontal); }
            catch (ArgumentException) { return null; }
        }

        void Retire()
        {
            var old = pending;
            pending = null;
            targets = null;
            action = null;
            scope.Clear();
            old?.Retire();
        }

        /// <summary>Call synchronously on manual input, disable, load, permission change or scene exit.</summary>
        public void Invalidate()
        {
            stream.Invalidate();
            if (changing) { interrupted = true; return; }
            changing = true;
            try { snapshot = null; Retire(); }
            finally { changing = false; }
        }

        public ScopedTurn Ask(string input, PerceptionFrame frame, string offeredVerb = "",
            IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
        {
            if (changing)
            {
                Invalidate();
                return new ScopedTurn { Route = "stale", Reason = "reentrant" };
            }
            Invalidate();
            if (!Live(frame) || frame.Tick > long.MaxValue - ttl)
                return stream.Pause("stale", "invalid_frame");
            snapshot = Room(frame, playerDistances, horizontal);
            if (snapshot == null) return stream.Pause("stale", "invalid_context");
            epoch = frame.Epoch;
            sequence = frame.Sequence;
            expires = frame.Tick + ttl;
            var result = stream.Read(input, snapshot, frame.Tick, offeredVerb, enabled ? scope : null);
            if (!Reviewable(result, true) || scope.Count > 8) scope.Clear();
            return result;
        }

        static bool Reviewable(ScopedTurn ticket, bool verifyPreview) =>
            (ticket?.Route == "clarify" && (ticket.Reason == "ambiguous" || ticket.Reason == "no_target")) ||
            (verifyPreview && ticket?.Route == "preview" && ticket.CanConfirm);

        bool Fits(PerceptionFrame frame, bool fresh) =>
            snapshot != null && Live(frame) && frame.Epoch == epoch && frame.Revision == snapshot.Revision &&
            frame.Actor == snapshot.Actor && frame.Tick < expires && (fresh ? frame.Sequence > sequence : frame.Sequence == sequence);

        /// <summary>
        /// Opt in on this exact displayed turn. Give all eligible candidates once in rank order.
        /// A preview recheck is an explicit veto point and retires the old ticket before issuing any work.
        /// Returns null if there is no safe request. Re-read Current before enabling a button.
        /// </summary>
        public ReviewJob BeginReview(ScopedTurn ticket, PerceptionFrame frame, string publicText, string lang,
            ReviewOption[] ranked, int deadlineMs = 1000, bool verifyPreview = false)
        {
            if (changing || !enabled || pending != null || ticket != Current || !Reviewable(ticket, verifyPreview))
                return null;
            bool valid = Fits(frame, false);
            stream.Pause(valid ? "clarify" : "stale", valid ? "invalid_review" : "context_changed");
            if (!valid || scope.Count == 0 || ranked == null || ranked.Length != scope.Count) return null;
            var choices = new ReviewChoice[ranked.Length];
            var bindings = new string[ranked.Length];
            var seen = new HashSet<string>(StringComparer.Ordinal);
            var labels = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            for (int i = 0; i < ranked.Length; i++)
            {
                var item = ranked[i];
                if (item?.TargetId == null || !seen.Add(item.TargetId) ||
                    !scope.TryGetValue(item.TargetId, out string verb) ||
                    string.IsNullOrWhiteSpace(item.PublicLabel) || !labels.Add(item.PublicLabel.Trim())) return null;
                if (i == 0) action = verb;
                else if (action != verb) return null;
                bindings[i] = item.TargetId;
                choices[i] = new ReviewChoice("c" + (i + 1).ToString(CultureInfo.InvariantCulture),
                    item.PublicLabel, ReviewProtocol.Kind(verb) ? verb : "custom", i + 1);
            }
            if (requestRevision == int.MaxValue) requestRevision = 0;
            var request = new ReviewRequest(Guid.NewGuid().ToString("N"), ++requestRevision, publicText, lang,
                deadlineMs, choices);
            if (ReviewProtocol.Encode(request) == null) return null;
            targets = bindings;
            stream.Pause("review", "pending");
            return pending = new ReviewJob(request);
        }

        static string FallbackReason(ReviewRequest request, ReviewReply reply)
        {
            if (reply == null || reply.Id != request.Id || reply.Revision != request.Revision)
                return "invalid_review";
            if (reply.Source == "local")
            {
                if (reply.Decision == "abstain" && reply.ChoiceId == null)
                    switch (reply.Reason)
                    {
                        case "timeout": case "limit": case "cancelled": case "unavailable":
                        case "disabled": case "replay": case "invalid": return reply.Reason;
                    }
                return "invalid_review";
            }
            if (reply.Reason != "ok" || !(reply.Source == "gguf" || reply.Source == "lan" || reply.Source == "remote"))
                return "invalid_review";
            if (reply.Decision == "preview" && request.Choices.Any(c => c.Id == reply.ChoiceId)) return "";
            if (reply.ChoiceId != null) return "invalid_review";
            if (reply.Decision == "clarify" || reply.Decision == "abstain") return reply.Decision;
            return "invalid_review";
        }

        /// <summary>
        /// Consume one answer against a newly sampled frame. A retired job returns null without
        /// touching the latest turn. An expired or malformed answer can never restore a ticket.
        /// </summary>
        public ScopedTurn Finish(ReviewJob job, ReviewReply reply, PerceptionFrame frame,
            IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
        {
            if (changing || job == null || job != pending) return null;
            changing = true;
            interrupted = false;
            try
            {
                var ids = targets;
                string verb = action;
                Retire();
                if (interrupted || !Fits(frame, true))
                    return stream.Pause("stale", "context_changed");
                if (job.Expired) return stream.Pause("clarify", "timeout");
                var context = Room(frame, playerDistances, horizontal);
                if (!snapshot.Matches(context)) return stream.Pause("stale", "context_changed");
                sequence = frame.Sequence;
                bool agreed = job.Agreed(reply);
                string fallback = agreed ? "" : FallbackReason(job.Request, reply);
                if (fallback != "") return stream.Pause("clarify", fallback);
                if (interrupted || !Live(frame)) return stream.Pause("stale", "context_changed");
                if (job.Expired) return stream.Pause("clarify", "timeout");
                return stream.Issue(context, frame.Tick, verb, ids[reply.ChoiceId[1] - '1'], agreed ? "consensus" : "reviewed");
            }
            finally { changing = false; }
        }

        /// <summary>Let a UI retire an abandoned job even if the provider never responds.</summary>
        public bool Expire(long tick)
        {
            if (changing || pending == null || (tick >= ledger.Now && tick < expires &&
                ledger.Epoch == epoch && !pending.Expired)) return false;
            Invalidate();
            stream.Pause("clarify", "timeout");
            return true;
        }

        public bool Confirm(ScopedTurn ticket, PerceptionFrame frame, Func<Interaction, string> guard,
            IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null) =>
            Step(ticket, frame, guard, null, false, playerDistances, horizontal);

        public bool Settle(ScopedTurn ticket, PerceptionFrame frame, Func<Interaction, string> guard,
            Func<Interaction, bool> effect, IReadOnlyDictionary<string, float> playerDistances = null,
            IReadOnlyDictionary<string, float> horizontal = null) =>
            Step(ticket, frame, guard, effect, true, playerDistances, horizontal);

        bool Step(ScopedTurn ticket, PerceptionFrame frame, Func<Interaction, string> guard,
            Func<Interaction, bool> effect, bool settling, IReadOnlyDictionary<string, float> playerDistances,
            IReadOnlyDictionary<string, float> horizontal)
        {
            if (changing || ticket == null || ticket != Current ||
                ticket.Route != (settling ? "running" : "preview")) return false;
            changing = true;
            try
            {
                scope.Clear();
                if (!Fits(frame, true))
                {
                    stream.Pause("stale", "context_changed");
                    return false;
                }
                var context = Room(frame, playerDistances, horizontal);
                sequence = frame.Sequence;
                string Check(Interaction command)
                {
                    string refusal = guard?.Invoke(command);
                    return Live(frame) ? refusal : "context_changed";
                }
                return settling ? stream.Settle(ticket, context, frame.Tick, Check, effect)
                    : stream.Confirm(ticket, context, frame.Tick, Check);
            }
            finally { changing = false; }
        }
    }
}
