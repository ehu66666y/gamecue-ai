using System;
using System.Collections.Generic;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// Exclusive owner of one actor's ReferencePort. Construct and call on the game
    /// thread. The transport runs on a worker. A reply can only mark a displayed row.
    /// </summary>
    public sealed class ReferenceAdvice
    {
        readonly Thread owner = Thread.CurrentThread;
        readonly ReferencePort port;
        readonly SpeechReader reader;
        readonly Func<ReferenceFrame> observe;
        readonly bool enabled;
        ReferenceFrame sample, bound;
        ReferencePort.View question;
        ReviewJob job;
        Task<ReviewReply> dispatch;
        long epoch, now = -1;
        int serial;
        bool issued, busy, interrupted;

        public ReferenceAdvice(SpeechReader reader, Func<ReferenceFrame> observe,
            Func<Interaction, string> check, Func<Interaction, bool> applyAndVerify,
            bool enableAdvice = false)
        {
            this.reader = reader ?? throw new ArgumentNullException(nameof(reader));
            this.observe = observe ?? throw new ArgumentNullException(nameof(observe));
            enabled = enableAdvice;
            // Capture the exact sample read by the port, including a chained question
            // after Select. Never construct a separate, guessed binding from options.
            port = new ReferencePort(reader, () => sample = this.observe(), check, applyAndVerify);
        }

        bool OnThread => Thread.CurrentThread == owner;
        public ReferencePort.View Pending => OnThread ? port.Pending : null;
        public bool Running => OnThread && port.Running;
        public bool AwaitingReview => OnThread && job != null;

        void Retire()
        {
            var old = job;
            job = null;
            dispatch = null;
            old?.Retire();
        }

        void Clear()
        {
            question = null;
            sample = bound = null;
            issued = false;
            Retire();
        }

        /// <summary>Call immediately on edits, takeover, unload or withdrawal.</summary>
        public void Stop()
        {
            if (!OnThread) throw new InvalidOperationException("Stop requires the game thread.");
            bool nested = busy;
            busy = interrupted = true;
            try
            {
                port.Stop();
                Clear();
            }
            finally { busy = nested; }
        }

        bool Enter()
        {
            if (!OnThread) return false;
            if (busy) { Stop(); return false; }
            busy = true;
            interrupted = false;
            return true;
        }

        bool Advance(long tick)
        {
            if (tick < 0 || tick < now || tick < reader.CurrentTick) { Stop(); return false; }
            now = tick;
            return true;
        }

        static ReferencePort.View Stale() => new ReferencePort.View("stale", "interrupted");

        ReferencePort.View Keep(ReferencePort.View shown)
        {
            if (interrupted) return Stale();
            if (enabled && shown == port.Pending && shown.Route == "clarify" &&
                (shown.Reason == "which_reference" || shown.Reason == "which_object") &&
                shown.Options.Count >= 2 && shown.Options.Count <= 8)
            {
                question = shown;
                bound = sample;
            }
            sample = null;
            return shown;
        }

        public ReferencePort.View Ask(string text, long tick, string offeredVerb = "")
        {
            if (!Enter()) return Stale();
            try
            {
                port.Stop();
                Clear();
                if (interrupted || !Advance(tick)) return Stale();
                epoch = reader.CurrentEpoch;
                return Keep(port.Ask(text, tick, offeredVerb));
            }
            finally { busy = false; }
        }

        /// <summary>Only a deliberate player choice on the original question belongs here.</summary>
        public ReferencePort.View Select(ReferencePort.View displayed, string id, long tick)
        {
            if (!Enter()) return Stale();
            try
            {
                if (displayed == null || displayed != port.Pending || displayed.Route != "clarify")
                    return new ReferencePort.View("stale", "old_question");
                Clear();
                if (interrupted || !Advance(tick)) return Stale();
                return Keep(port.Select(displayed, id, tick));
            }
            finally { busy = false; }
        }

        public bool Confirm(ReferencePort.View displayed, long tick) => Step(displayed, tick, false);
        public bool Settle(ReferencePort.View displayed, long tick) => Step(displayed, tick, true);

        bool Step(ReferencePort.View displayed, long tick, bool settle)
        {
            if (!Enter()) return false;
            try
            {
                if (displayed == null || displayed != port.Pending || displayed.Route != "preview" ||
                    port.Running != settle || !Advance(tick)) return false;
                return settle ? port.Settle(displayed, tick) : port.Confirm(displayed, tick);
            }
            finally { sample = null; busy = false; }
        }

        // Re-read the host's observation before release, dispatch and display. The
        // frame also covers visibility, actor, revision, generations and positions.
        bool Live(long tick)
        {
            if (interrupted || question == null || port.Pending != question || !Advance(tick)) return false;
            ReferenceFrame current = null;
            if (reader.CurrentEpoch == epoch && bound != null && bound.Fresh(tick))
            {
                try { current = observe(); }
                catch (Exception) { /* An unreadable observation cannot establish currency. */ }
            }
            if (!interrupted && question != null && port.Pending == question &&
                reader.CurrentEpoch == epoch && reader.CurrentTick <= tick &&
                bound != null && bound.Matches(current)) return true;
            Stop();
            return false;
        }

        static string Fold(string text) => text.Normalize(NormalizationForm.FormKC).Trim();

        /// <summary>
        /// Give explicit, sanitized public text and a public-label allow-list. Return
        /// null for any private option. The callback is asked only about offered IDs.
        /// No raw utterance, local label, target mapping or scene data is copied.
        /// </summary>
        public ReviewRequest BeginReview(ReferencePort.View displayed, long tick, string publicText,
            string lang, Func<string, string> publicLabelForId, int deadlineMs = 1000)
        {
            if (!OnThread || busy || !enabled || issued || displayed == null || displayed != question ||
                publicLabelForId == null || string.IsNullOrWhiteSpace(publicText) || publicText.Length > 1024 ||
                deadlineMs < 1 || deadlineMs > 10000) return null;
            Enter();
            try
            {
                if (!Live(tick)) return null;
                var blocked = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { Fold(bound.Context.Actor) };
                foreach (var item in bound.Context.Items) blocked.Add(Fold(item.Id));
                var choices = new ReviewChoice[displayed.Options.Count];
                try
                {
                    if (blocked.Contains(Fold(publicText))) return null;
                    for (int i = 0; i < choices.Length; i++)
                    {
                        string label = publicLabelForId(displayed.Options[i]);
                        if (interrupted || string.IsNullOrWhiteSpace(label) || label.Length > 120) return null;
                        string key = Fold(label);
                        if (key.Length == 0 || !blocked.Add(key)) return null;
                        choices[i] = new ReviewChoice("c" + (char)('1' + i), label, "custom", i + 1);
                    }
                }
                catch (Exception) { return null; } // No fallback to a local name or raw text.
                int next = serial == int.MaxValue ? 1 : serial + 1;
                var request = new ReviewRequest(Guid.NewGuid().ToString("N"), next,
                    publicText, lang, deadlineMs, choices);
                if (ReviewProtocol.Encode(request) == null || !Live(tick)) return null;
                serial = next;
                issued = true;
                job = new ReviewJob(request);
                return request;
            }
            finally { busy = false; }
        }

        /// <summary>Use an explicitly supplied, trusted transport. Start once on the game thread.</summary>
        public Task<ReviewReply> QueryAsync(ReviewRequest request, IReviewTransport client, long tick) =>
            Start(request, tick, client, null, 0, false);

        /// <summary>Use local votes first. A valid unresolved panel may use the optional client.</summary>
        public Task<ReviewReply> DecideAsync(ReviewRequest request, ReviewVote[] votes, long tick,
            IReviewTransport client = null, int quorum = 2) => Start(request, tick, client, votes, quorum, true);

        Task<ReviewReply> Start(ReviewRequest request, long tick, IReviewTransport client,
            ReviewVote[] votes, int quorum, bool panel)
        {
            if (!OnThread || busy || job == null || request != job.Request || dispatch != null)
                return Task.FromResult<ReviewReply>(null);
            Enter();
            try
            {
                if (!Live(tick)) return Task.FromResult<ReviewReply>(null);
                if (job.Expired) { Retire(); return Task.FromResult<ReviewReply>(null); }
                var plan = panel ? ReviewPlan.Combine(request, votes, quorum) : null;
                if (panel && plan == null) { Retire(); return Task.FromResult<ReviewReply>(null); }
                return dispatch = panel ? job.DecideAsync(plan, client) : job.QueryAsync(client);
            }
            finally { busy = false; }
        }

        /// <summary>Poll on the game thread while the question is visible, even after Finish.
        /// True retires a review or an invalid question. Clear the menu only when Pending
        /// has changed. A review timeout alone leaves the current manual choices intact.</summary>
        public bool Expire(long tick)
        {
            if (!OnThread || busy || question == null) return false;
            Enter();
            try
            {
                if (!Live(tick)) return true;
                if (job == null || !job.Expired) return false;
                Retire();
                return true;
            }
            finally { busy = false; }
        }

        /// <summary>
        /// Call on the game thread with the exact returned request and reply. The
        /// result is a zero-based row on the original question, or -1 for no hint.
        /// This never calls Select, Confirm, Settle, a guard or a game effect.
        /// </summary>
        public int Finish(ReviewRequest request, ReviewReply reply, long tick)
        {
            // A forged, premature, duplicate or late completion cannot retire a real dispatch.
            if (!OnThread || busy || job == null || request != job.Request || reply == null ||
                dispatch == null || dispatch.Status != TaskStatus.RanToCompletion ||
                !ReferenceEquals(reply, dispatch.Result)) return -1;
            Enter();
            try
            {
                var completed = job;
                Retire();
                if (!Live(tick) || completed.Expired || reply.Id != request.Id ||
                    reply.Revision != request.Revision || reply.Decision != "preview" || reply.Reason != "ok")
                    return -1;
                if (reply.Source == "ensemble")
                {
                    if (!completed.Agreed(reply)) return -1;
                }
                else if (reply.Source != "gguf" && reply.Source != "lan" && reply.Source != "remote") return -1;
                for (int i = 0; i < request.Choices.Count; i++)
                    if (request.Choices[i].Id == reply.ChoiceId) return i;
                return -1;
            }
            finally { busy = false; }
        }
    }
}
