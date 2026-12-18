using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI
{
    /// <summary>
    /// One command stream per actor, used on the game thread. Share the world's
    /// interaction session across actors. Supply only visible, permitted items.
    /// Every input retires the previous command, including work in progress.
    /// </summary>
    public sealed class LiveCommands
    {
        readonly InteractionSession ledger;
        readonly CommandLanguage language;
        readonly HashSet<string> declared;
        readonly int ttl;
        Interaction receipt;
        TurnContext snapshot;
        long sequence;
        bool inCallback, revoked;

        /// <summary>The latest result, or null after Invalidate. Capture the actual preview at press time.</summary>
        internal long CurrentEpoch => ledger.Epoch;
        internal long CurrentTick => ledger.Now;
        public ScopedTurn Current { get; private set; }

        /// <summary>Freeze the verb vocabulary and set a deadline in simulation ticks, including execution.</summary>
        public LiveCommands(InteractionSession session, IDictionary<string, string[]> verbs,
            string[] addresses = null, int ttl = 300)
            : this(session, verbs, false, addresses, ttl) { }

        /// <summary>Enable strictReference to avoid silently substituting a different visible item.</summary>
        public LiveCommands(InteractionSession session, IDictionary<string, string[]> verbs, bool strictReference,
            string[] addresses = null, int ttl = 300)
        {
            ledger = session ?? throw new ArgumentNullException(nameof(session));
            if (verbs == null) throw new ArgumentNullException(nameof(verbs));
            if (ttl < 1 || ttl > 36000) throw new ArgumentOutOfRangeException(nameof(ttl));
            var schema = verbs.ToDictionary(pair => pair.Key, pair => pair.Value?.ToArray(), StringComparer.Ordinal);
            language = new CommandLanguage(schema, strictReference, addresses?.ToArray());
            declared = new HashSet<string>(schema.Keys, StringComparer.Ordinal);
            this.ttl = ttl;
        }

        /// <summary>Call on manual takeover, unload or disable. This never applies an effect.</summary>
        public void Invalidate()
        {
            if (inCallback) { revoked = true; return; }
            if (Current != null) Current.CanConfirm = false;
            if (receipt != null) ledger.Cancel(receipt);
            receipt = null;
            snapshot = null;
            Current = null;
        }

        ScopedTurn Reply(string route, string reason) => Current = new ScopedTurn
        {
            Ticket = ++sequence, Route = route, Reason = reason ?? "",
            CanConfirm = route == "preview", Token = receipt?.Token ?? "",
            Verb = receipt?.Verb ?? "", TargetId = receipt?.Target?.Id ?? ""
        };

        bool Advance(long tick)
        {
            try { ledger.Advance(tick); return true; }
            catch (InvalidOperationException) { return false; } // Clock rollback or a nested ledger callback.
        }

        /// <summary>
        /// Resolve one line against the live room. Only a preview can be confirmed.
        /// An offered verb supplies context for a reply to a host question.
        /// </summary>
        public ScopedTurn Ask(string input, TurnContext context, long tick, string offeredVerb = "") =>
            Read(input, context, tick, offeredVerb, null);

        internal ScopedTurn Read(string input, TurnContext context, long tick, string offeredVerb,
            Dictionary<string, string> scope)
        {
            if (inCallback)
            {
                revoked = true;
                return new ScopedTurn { Route = "stale", Reason = "reentrant" };
            }
            Invalidate();
            if (context == null) return Reply("stale", "invalid_context");
            if (tick < 0 || tick > long.MaxValue - ttl || !Advance(tick))
                return Reply("stale", "invalid_tick");
            var choice = language.Resolve(input, context, offeredVerb, scope);
            if (choice.Route != "preview")
                return Reply(choice.Route, choice.Reason);

            if (offeredVerb != "" && !declared.Contains(offeredVerb))
                return Reply("clarify", "unavailable");
            return IssueCore(context, tick, choice.Verb, choice.TargetId, choice.Reason);
        }

        internal ScopedTurn Pause(string route, string reason)
        {
            Invalidate();
            return Reply(route, reason);
        }

        internal ScopedTurn Issue(TurnContext context, long tick, string verb, string id, string reason)
        {
            if (receipt != null || inCallback || tick < 0 || tick > long.MaxValue - ttl || !Advance(tick))
                return Pause("stale", "invalid_tick");
            return IssueCore(context, tick, verb, id, reason);
        }

        ScopedTurn IssueCore(TurnContext context, long tick, string verb, string id, string reason)
        {
            // TurnContext guarantees unique IDs. The language can suggest one,
            // but only the room and this stream's schema can authorize the pair.
            var target = context.Items.FirstOrDefault(item => item.Id == id);
            if (!declared.Contains(verb) || target == null || !target.Verbs.Contains(verb))
                return Reply("clarify", "unavailable");

            try { receipt = ledger.Observe(context.Actor, tick, context.Items.ToArray(), ttl); }
            catch (ArgumentException) { return Reply("blocked", "busy"); }
            if (!ledger.Propose(receipt, verb, new[] { target.Id }))
            {
                Invalidate();
                return Reply("clarify", "unavailable");
            }
            snapshot = context;
            return Reply("preview", reason);
        }

        /// <summary>
        /// Start only the displayed ticket after a deliberate player confirmation.
        /// The synchronous host check returns an empty string to allow, or a reason ID to refuse.
        /// </summary>
        public bool Confirm(ScopedTurn ticket, TurnContext context, long tick, Func<Interaction, string> check)
            => Transition(ticket, context, tick, check, null, false);

        /// <summary>
        /// Recheck the same ticket against a fresh observation. The effect must synchronously
        /// apply and verify the game change once. Neither callback may re-enter the stream.
        /// </summary>
        public bool Settle(ScopedTurn ticket, TurnContext context, long tick, Func<Interaction, string> check,
            Func<Interaction, bool> effect) => Transition(ticket, context, tick, check, effect, true);

        bool Transition(ScopedTurn ticket, TurnContext context, long tick, Func<Interaction, string> check,
            Func<Interaction, bool> effect, bool settle)
        {
            string required = settle ? "running" : "preview";
            if (inCallback || receipt == null || ticket != Current || ticket.Route != required ||
                (!settle && !ticket.CanConfirm)) return false;
            ticket.CanConfirm = false;
            if (receipt.State != required || !snapshot.Matches(context) || tick < receipt.Tick ||
                !Advance(tick) || receipt.State != required)
            {
                ticket.Route = "stale";
                ticket.Reason = receipt.Reason ?? "context_changed";
                ledger.Cancel(receipt);
                receipt = null;
                snapshot = null;
                return false;
            }
            string Guard(Interaction action)
            {
                var result = check?.Invoke(action);
                return revoked ? "cancelled" : result;
            }

            inCallback = true;
            revoked = false;
            try
            {
                return settle ? ledger.Settle(receipt, Guard, effect) : ledger.Confirm(receipt, Guard);
            }
            finally
            {
                inCallback = false;
                ticket.Route = receipt.State;
                ticket.Reason = receipt.Reason ?? receipt.State;
                if (revoked) Invalidate();
                else if (receipt.State != "running")
                {
                    receipt = null;
                    snapshot = null;
                }
            }
        }
    }
}
