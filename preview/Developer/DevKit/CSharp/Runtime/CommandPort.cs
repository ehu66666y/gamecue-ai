using System;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// Game-thread adapter for one actor. Owns its configured reader exclusively.
    /// Call Stop on takeover, input edits, loss of control and unload.
    /// Use a shared world ledger and one monotonic tick source for all actors.
    /// </summary>
    public sealed class CommandPort
    {
        /// <summary>Display data only. Keep this exact instance for both button presses.</summary>
        public sealed class View
        {
            public string Route { get; }
            public string Reason { get; }
            public string Verb { get; }
            public string TargetId { get; }

            internal View(SpeechReader.Result reply, string fallbackReason = "unavailable")
            {
                Route = reply?.Route ?? "stale";
                Reason = reply?.Reason ?? fallbackReason;
                Verb = reply?.Verb ?? "";
                TargetId = reply?.TargetId ?? "";
            }
        }

        readonly SpeechReader reader;
        readonly Func<TurnContext> observe;
        readonly Func<Interaction, string> check;
        readonly Func<Interaction, bool> applyAndVerify;
        SpeechReader.Result receipt;
        bool busy, stopped;

        /// <summary>Only a live preview or running reservation has a pending view.</summary>
        public View Pending { get; private set; }
        public bool Running { get; private set; }

        /// <param name="reader">An already configured reader for this actor only.</param>
        /// <param name="observe">Build a new permitted frame. Return null if unavailable.</param>
        /// <param name="check">Read live authority. Return "" to allow or a reason ID to deny.</param>
        /// <param name="applyAndVerify">Synchronous host transaction. True only on verified success.</param>
        public CommandPort(SpeechReader reader, Func<TurnContext> observe,
            Func<Interaction, string> check, Func<Interaction, bool> applyAndVerify)
        {
            this.reader = reader ?? throw new ArgumentNullException(nameof(reader));
            this.observe = observe ?? throw new ArgumentNullException(nameof(observe));
            this.check = check ?? throw new ArgumentNullException(nameof(check));
            this.applyAndVerify = applyAndVerify ?? throw new ArgumentNullException(nameof(applyAndVerify));
            Stop();
        }

        public void Stop()
        {
            stopped = true;
            Running = false;
            receipt = null;
            Pending = null;
            reader.Invalidate();
        }

        /// <summary>Every input revokes older work, even when observation fails.</summary>
        public View Ask(string text, long tick, string offeredVerb = "") =>
            Reply(text,tick,offeredVerb,"");

        internal View Reply(string text, long tick, string offeredVerb, string subject)
        {
            Stop();
            if (busy) return new View(null);
            // Reject the whole line. A clipped prefix could omit a withdrawal.
            if (text != null && text.Length > 256) return new View(null, "too_long");
            busy = true;
            stopped = false;
            try
            {
                var frame = observe();
                if (stopped || frame == null) return new View(null);
                var reply = reader.Answer(text ?? "", frame, tick, offeredVerb ?? "",subject);
                if (reply.Route != "preview") return new View(reply);
                if (!reply.CanConfirm || string.IsNullOrEmpty(reply.Token)) return new View(null);
                receipt = reply;
                return Pending = new View(reply);
            }
            finally
            {
                busy = false;
                if (Pending == null) Stop();
            }
        }

        /// <summary>Reserve the target only. No game effect.</summary>
        public bool Confirm(View displayed, long tick) => Advance(displayed, tick, false);

        /// <summary>Make one attempt. Never retry an unverified effect automatically.</summary>
        public bool Settle(View displayed, long tick) => Advance(displayed, tick, true);

        bool Advance(View displayed, long tick, bool settle)
        {
            if (busy) { Stop(); return false; }
            if (displayed == null || displayed != Pending || Running != settle) return false;
            busy = true;
            bool keep = false;
            try
            {
                var frame = observe();
                if (stopped || frame == null) return false;
                if (settle)
                    return reader.Settle(receipt, frame, tick, check, applyAndVerify) && !stopped;
                if (!reader.Confirm(receipt, frame, tick, check) || stopped) return false;
                Running = keep = true;
                return true;
            }
            finally
            {
                busy = false;
                if (!keep) Stop();
            }
        }
    }
}
