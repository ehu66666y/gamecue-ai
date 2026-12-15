using System;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// One game-thread undo slot for one actor and ledger. The game explicitly
    /// records reversible integer changes inside its verified effect callback.
    /// Keep this port and its callbacks private to the game.
    /// </summary>
    public sealed class UndoPort
    {
        /// <summary>Display these values. Confirm requires this exact reviewed instance.</summary>
        static readonly string[] Reviews =
        {
            "撤销", "撤回", "撤销上一步", "撤回上一步",
            "撤销刚才的调整", "撤销上次调整", "撤销刚才那次调整", "撤销刚才这一步",
            "把刚才那步撤了", "撤掉上一步", "退回上一步", "还原上一步",
            "undo", "undo that", "undo it", "undo the last change",
            "undo last change", "undo my last change", "revert the last change", "revert that change",
            "undo that last step", "undo that please", "please undo that", "please undo",
            "请撤销", "帮我撤销上一步", "请撤销上一步"
        };

        /// <summary>Optional text shortcut to the review UI. Never an authorization.
        /// Use only when the last verified change still has an unspent review offer.</summary>
        public static bool RequestsReview(string words)
        {
            if (string.IsNullOrEmpty(words) || words.Length > 80) return false;
            foreach (char c in words) if (c < 32) return false;
            string key = words.Trim(' ').TrimEnd('.', '。', '!', '！').TrimEnd(' ').ToLowerInvariant();
            return Array.IndexOf(Reviews,key) >= 0;
        }

        public sealed class Change
        {
            public string Actor { get; }
            public string Verb { get; }
            public string TargetId { get; }
            public long Epoch { get; }
            public long Generation { get; }
            public long Revision { get; }
            public long Before { get; }
            public long After { get; }
            public long Expires { get; }

            internal Change(Interaction action, long before, long after, long revision, long expires)
            {
                Actor = action.Actor;
                Verb = action.Verb;
                TargetId = action.Target.Id;
                Epoch = action.Epoch;
                Generation = action.Target.Generation;
                Revision = revision;
                Before = before;
                After = after;
                Expires = expires;
            }
        }

        readonly InteractionSession world;
        readonly string actor;
        readonly Func<CommandPort.View, long, bool> settle;
        readonly Func<Change, bool> allowed;
        readonly Func<Change, Func<bool>, bool> restore;
        readonly int window;
        CommandPort.View source;
        Interaction proof;
        Change change;
        long last;
        bool busy, reviewed;

        /// <param name="settle">Bind the actual CommandPort.Settle or DialoguePort.Settle method.</param>
        /// <param name="allowed">Fresh permission and exact generation, revision and after-value match.</param>
        /// <param name="restore">Recheck the same conditions and call the one-use guard immediately
        /// before the atomic write. Advance the revision and return true only after readback.</param>
        public UndoPort(InteractionSession world, string actor, Func<CommandPort.View,long,bool> settle,
            Func<Change,bool> allowed, Func<Change,Func<bool>,bool> restore, int window = 180)
        {
            if (window < 1 || window > 36000) throw new ArgumentOutOfRangeException(nameof(window));
            Rules.Identifier(actor, 64, nameof(actor));
            this.world = world ?? throw new ArgumentNullException(nameof(world));
            this.actor = actor;
            this.settle = settle ?? throw new ArgumentNullException(nameof(settle));
            this.allowed = allowed ?? throw new ArgumentNullException(nameof(allowed));
            this.restore = restore ?? throw new ArgumentNullException(nameof(restore));
            this.window = window;
        }

        /// <summary>At input onset, takeover, disable or unload. Never writes game state.</summary>
        public void Invalidate()
        {
            source = null;
            proof = null;
            change = null;
            reviewed = false;
        }

        /// <summary>Use in place of the original settlement. Its result still describes the forward effect.</summary>
        public bool Settle(CommandPort.View displayed, long tick)
        {
            if (busy) { Invalidate(); return false; }
            Invalidate();
            busy = true;
            source = displayed;
            last = tick;
            bool keep = false;
            try
            {
                bool ok = settle(displayed, tick);
                keep = ok && proof != null && proof.State == "succeeded" && proof.Reason == "verified" &&
                    proof.FinishedAt == tick && proof.Epoch == world.Epoch && world.Now == tick;
                return ok;
            }
            finally
            {
                source = null;
                proof = null;
                if (!keep) Invalidate();
                busy = false;
            }
        }

        /// <summary>Stage once inside the real apply-and-verify callback, after successful readback.</summary>
        public bool Record(InteractionSession owner, Interaction action, long before, long after, long revision)
        {
            if (source == null || proof != null || owner != world || action == null || action.State != "running" ||
                action.Actor != actor || action.Epoch != world.Epoch || action.Verb != source.Verb ||
                action.Target?.Id != source.TargetId || last != world.Now || last > long.MaxValue - window ||
                revision < 1 || revision == long.MaxValue || before == after)
            {
                Invalidate();
                return false;
            }
            proof = action;
            change = new Change(action, before, after, revision, last + window);
            return true;
        }

        bool Live(Change item, long tick) => item != null && change == item && world.Epoch == item.Epoch &&
            tick >= last && tick >= world.Now && tick < item.Expires;

        /// <summary>Open a separate review. Reopening cannot extend the deadline.</summary>
        public Change Review(long tick)
        {
            if (busy || !Live(change, tick)) { Invalidate(); return null; }
            busy = true;
            reviewed = false;
            var item = change;
            last = tick;
            try
            {
                reviewed = allowed(item) && Live(item, tick);
                return reviewed ? item : null;
            }
            finally
            {
                if (!reviewed) Invalidate();
                busy = false;
            }
        }

        /// <summary>One explicit button press. A real attempt consumes the review even on failure.</summary>
        public bool Confirm(Change displayed, long tick)
        {
            if (busy) { Invalidate(); return false; }
            if (!reviewed || change != displayed) return false;
            if (!Live(displayed, tick)) { Invalidate(); return false; }
            busy = true;
            reviewed = false;
            Interaction claim = null;
            try
            {
                // Share target exclusion with normal commands. Hold no claim while the UI is open.
                var item = new ObservedItem(displayed.TargetId, displayed.Generation, "undo",
                    new[] { "undo" }, Array.Empty<string>());
                try { claim = world.Observe(actor, tick, new[] { item }, (int)(displayed.Expires - tick)); }
                catch (ArgumentException) { return false; } // Actor already has pending work.
                catch (InvalidOperationException) { return false; } // Nested ledger callback.
                string Check(Interaction _) => Live(displayed, tick) && allowed(displayed) &&
                    Live(displayed, tick) ? "" : "unavailable";
                bool issued = false;
                bool CanWrite()
                {
                    if (issued || claim.State != "running" || !Live(displayed, tick)) return false;
                    issued = true;
                    return true;
                }
                return world.Propose(claim, "undo", new[] { displayed.TargetId }) &&
                    world.Confirm(claim, Check) && world.Settle(claim, Check,
                        _ => restore(displayed, CanWrite) && issued && Live(displayed, tick));
            }
            finally
            {
                if (claim != null) world.Cancel(claim);
                Invalidate();
                busy = false;
            }
        }
    }
}
