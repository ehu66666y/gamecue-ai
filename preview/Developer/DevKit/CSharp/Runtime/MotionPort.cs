using System;
using System.Collections.Generic;

namespace LSM.GameAI.Cooperation
{
    /// <summary>Opt-in, game-thread movement for one actor. The host owns every write.</summary>
    public sealed class MotionPort
    {
        public enum Progress { Failed, Moved, Arrived }

        public interface IHost
        {
            TurnContext Observe();
            bool Allowed(Goal goal);
            // One synchronous increment. Call canWrite once, immediately before the write.
            Progress Move(Goal goal, Func<bool> canWrite);
            // Clear all AI movement and verify it stopped before returning.
            bool Halt();
            // Read back the final game state. Never apply a second effect here.
            bool Verify(Goal goal);
        }

        public sealed class Goal
        {
            public string Actor { get; }
            public string Verb => "walk";
            public string TargetId { get; }
            public long Generation { get; }
            public long Epoch { get; }

            internal Goal(string actor, ObservedItem item, long epoch)
            {
                Actor = actor;
                TargetId = item.Id;
                Generation = item.Generation;
                Epoch = epoch;
            }
        }

        /// <summary>Keep this exact local object from input through completion.</summary>
        public sealed class Request
        {
            internal Request() { }
            public CommandPort.View View { get; internal set; }
            public string Phase { get; internal set; } = "reading";
            public string Reason { get; internal set; } = "";
            public long StartedAt { get; internal set; } = -1;
            public int Steps { get; internal set; }
            public bool Halted { get; internal set; }
        }

        readonly IHost host;
        readonly InteractionSession world;
        readonly CommandPort port;
        readonly string actor;
        readonly int ttl;
        Request current;
        TurnContext snapshot;
        Goal goal;
        Interaction lease;
        long deadline, lastStep;
        bool busy, revoked, needsHalt;

        public bool Manual { get; private set; }
        public bool Faulted { get; private set; }

        public MotionPort(IHost host, SpeechHead model, InteractionSession world, string actor,
            string[] aliases, SpeechGlossary glossary = null, string[] addresses = null, int ttl = 300)
        {
            this.host = host ?? throw new ArgumentNullException(nameof(host));
            this.world = world ?? throw new ArgumentNullException(nameof(world));
            this.actor = actor ?? throw new ArgumentNullException(nameof(actor));
            this.ttl = ttl;
            var verbs = new Dictionary<string, string[]> { { "walk", aliases } };
            var reader = new SpeechReader(model, world, verbs, addresses, ttl);
            if (glossary != null) reader.SetGlossary(glossary);
            port = new CommandPort(reader, Observe, Guard, Verify);
        }

        TurnContext Observe()
        {
            var frame = host.Observe();
            if (current == null || frame == null || frame.Actor != actor) return null;
            if (current.Phase == "reading") snapshot = frame;
            return frame;
        }

        bool Live(Request r) => r != null && r == current && !revoked && !Manual && !Faulted;

        string Guard(Interaction action)
        {
            var r = current;
            if (!Live(r) || action.Actor != actor || action.Verb != goal.Verb ||
                action.Target.Id != goal.TargetId || action.Target.Generation != goal.Generation ||
                action.Epoch != goal.Epoch || (lease != null && action != lease) ||
                !host.Allowed(goal) || !Live(r)) return "denied";
            lease = action;
            return "";
        }

        bool Verify(Interaction action)
        {
            var r = current;
            return Live(r) && action == lease && r.Phase == "arrived" && r.Halted &&
                host.Verify(goal) && Live(r) && Matches(r);
        }

        bool Matches(Request r) => Live(r) && snapshot.Matches(Observe()) && Live(r) &&
            host.Allowed(goal) && Live(r) && world.Epoch == goal.Epoch && world.Now < deadline &&
            (lease == null || lease.State == "running");

        bool Halt(Request r)
        {
            if (!needsHalt) return true;
            needsHalt = false;
            // Latch before the callback. Exceptions and uncertain stops both fail closed.
            Faulted = true;
            try
            {
                r.Halted = host.Halt();
                Faulted = !r.Halted;
                return r.Halted;
            }
            finally
            {
                if (Faulted) { r.Phase = "failed"; r.Reason = "halt_unverified"; }
            }
        }

        void End(string reason, bool failed = false)
        {
            var r = current;
            current = null;
            snapshot = null;
            goal = null;
            lease = null;
            port.Stop();
            if (r == null) return;
            r.Phase = failed ? "failed" : r.Steps > 0 ? "interrupted" : "cancelled";
            r.Reason = reason;
            Halt(r);
        }

        void Revoke(string reason)
        {
            bool nested = busy;
            busy = revoked = true;
            try { End(reason); }
            finally { busy = nested; }
        }

        /// <summary>Cancel synchronously, even inside another host callback.</summary>
        public void Stop() => Revoke("stopped");
        public void TakeOver() { Manual = true; Revoke("manual"); }

        public bool ReturnControl()
        {
            if (busy) { Revoke("reentrant"); return false; }
            if (Faulted) return false;
            Manual = false;
            return true;
        }

        /// <summary>After a host repair, explicitly recheck idle. Never resumes a request.</summary>
        public bool Recover()
        {
            if (!Enter()) return false;
            try
            {
                if (Faulted) Faulted = !(host.Halt() && !revoked);
                return !Faulted;
            }
            finally { busy = false; }
        }

        bool Enter()
        {
            if (busy) { Revoke("reentrant"); return false; }
            busy = true;
            revoked = false;
            return true;
        }

        /// <summary>Submit original player input. The earlier of deadline and reader expiry wins.</summary>
        public Request Begin(string text, long tick, long exclusiveDeadline, bool requireReview = false)
        {
            if (!Enter()) return null;
            try
            {
                End("superseded");
                if (revoked || Manual || Faulted || tick < world.Now || tick > long.MaxValue - ttl ||
                    exclusiveDeadline <= tick) return null;
                deadline = Math.Min(exclusiveDeadline, tick + ttl);
                var r = current = new Request();
                long epoch = world.Epoch;
                r.View = port.Ask(text, tick);
                if (!Live(r)) return null;
                if (r.View.Route != "preview") { End(r.View.Reason); return r; }
                foreach (var item in snapshot.Items)
                    if (item.Id == r.View.TargetId) { goal = new Goal(actor, item, epoch); break; }
                if (goal == null || r.View.Verb != goal.Verb || epoch != world.Epoch)
                    End("context_changed");
                else r.Phase = requireReview ? "review" : "preview";
                return r;
            }
            catch { End("host_error", true); throw; }
            finally { busy = false; }
        }

        bool Check(Request r, long tick)
        {
            if (!Live(r)) return false;
            if (world.Epoch != goal.Epoch || tick < world.Now) End("context_changed");
            else
            {
                world.Advance(tick);
                if (tick >= deadline) { End("expired"); return false; }
                if (Matches(r) && world.Now == tick) return true;
                End("revoked");
            }
            return false;
        }

        /// <summary>Consume one optional agreement. No text or model result can authorize execution.</summary>
        public bool Review(Request r, string verb, string target, long tick)
        {
            if (!Enter()) return false;
            try
            {
                if (!Live(r) || r.Phase != "review" || !Check(r, tick)) return false;
                if (verb != goal.Verb || target != goal.TargetId) { End("disagreed"); return false; }
                r.Phase = "preview";
                return true;
            }
            catch { End("host_error", true); throw; }
            finally { busy = false; }
        }

        /// <summary>Reserve the exact preview shown to the player. No movement here.</summary>
        public bool Confirm(Request r, long tick)
        {
            if (!Enter()) return false;
            try
            {
                if (!Live(r) || r.Phase != "preview" || !Check(r, tick)) return false;
                if (!port.Confirm(r.View, tick) || !Live(r)) { End("not_reserved"); return false; }
                r.Phase = "reserved";
                lastStep = tick;
                return true;
            }
            catch { End("host_error", true); throw; }
            finally { busy = false; }
        }

        /// <summary>Call once per simulation tick, including while waiting. True means one observed move.</summary>
        public bool Step(Request r, long tick)
        {
            if (!Enter()) return false;
            try
            {
                if (!Check(r, tick) || (r.Phase != "reserved" && r.Phase != "moving") || tick == lastStep)
                    return false;
                lastStep = tick;
                bool open = true, granted = false;
                bool CanWrite()
                {
                    if (!open || !Live(r)) return false;
                    open = false;
                    if (!Matches(r) || world.Now != tick) { End("revoked"); return false; }
                    return granted = true;
                }
                needsHalt = true;
                Progress result;
                try { result = host.Move(goal, CanWrite); }
                finally { open = false; }
                if (!granted || (result != Progress.Moved && result != Progress.Arrived))
                {
                    if (Live(r)) End("move_failed", true);
                    return false;
                }
                if (r.Steps++ == 0) r.StartedAt = tick;
                // A synchronous post-write notification may already have stopped this
                // request. Account for the acknowledged increment without reviving it.
                if (!Live(r))
                {
                    if (r.Phase == "cancelled") r.Phase = "interrupted";
                    return true;
                }
                r.Phase = "moving";
                // A host notification may have changed the world at the write.
                if (!Matches(r) || world.Now != tick) { End("revoked"); return true; }
                if (result == Progress.Arrived && Halt(r) && Live(r)) r.Phase = "arrived";
                if (Faulted) End("halt_unverified", true);
                return true;
            }
            catch { End("host_error", true); throw; }
            finally { busy = false; }
        }

        /// <summary>Accept only this arrival and freshly verified world state, once.</summary>
        public bool Finish(Request r, long tick)
        {
            if (!Enter()) return false;
            try
            {
                if (!Live(r) || r.Phase != "arrived" || !Check(r, tick)) return false;
                if (!port.Settle(r.View, tick) || !Live(r)) { End("unverified", true); return false; }
                End("verified");
                r.Phase = "verified";
                return true;
            }
            catch { End("host_error", true); throw; }
            finally { busy = false; }
        }
    }
}
