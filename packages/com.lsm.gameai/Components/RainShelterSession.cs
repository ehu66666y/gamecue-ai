using System;
using System.Linq;

namespace LSM.GameAI.Unity
{
    // The room owns the objects. This class can choose only from a newly sampled frame.
    internal sealed class RainShelterSession
    {
        internal const string Actor = "mei";
        internal const int Rate = 10, MemoryTicks = 80, PreviewTicks = 100, ActionTicks = 24;
        internal readonly Perception Senses = new Perception(Actor, 1, MemoryTicks, 2);
        readonly InteractionSession ledger = new InteractionSession(1);
        readonly Func<RainShelterSession, bool, PerceptionFrame> scan;
        readonly Func<string, object> resolve;
        readonly Func<Interaction, bool> apply;
        object bound;
        long originRevision, finishAt, heardAt;
        Percept lastSound;

        internal long Epoch { get; private set; } = 1;
        internal long Revision { get; private set; }
        internal long Sequence { get; private set; }
        internal long Tick { get; private set; }
        internal PerceptionFrame View { get; private set; }
        internal Percept Sound => Tick - heardAt < 25 ? lastSound : null;
        internal Interaction Current { get; private set; }
        internal string Status { get; private set; } = "idle";
        internal long Remaining => Current == null ? 0 : Math.Max(0,
            (Current.State == "running" ? Math.Min(finishAt, Current.Expires) : Current.Expires) - Tick);
        internal bool TooLate => Current != null &&
            (Current.State == "running" ? finishAt : Tick + ActionTicks) >= Current.Expires;

        internal RainShelterSession(Func<RainShelterSession, bool, PerceptionFrame> scan,
            Func<string, object> resolve, Func<Interaction, bool> apply)
        {
            this.scan = scan;
            this.resolve = resolve;
            this.apply = apply;
        }

        internal void Reset()
        {
            Cancel("idle");
            ledger.Reset(++Epoch);
            Senses.Reset(Epoch);
            Tick = Revision = Sequence = 0;
            lastSound = null;
            Refresh(true);
        }

        internal void Cancel(string status = "cancelled")
        {
            if (Current != null) ledger.Cancel(Current);
            Current = null;
            bound = null;
            Status = status;
        }

        // Turning away leaves a fading, anonymous direction. Replacing a target
        // or revoking permission also erases all memory of the previous context.
        internal void Changed(bool forget)
        {
            Cancel(Current == null ? "idle" : "lost");
            if (forget) Revision++;
            lastSound = null;
            Refresh();
        }

        bool Refresh(bool pulse = false)
        {
            Sequence++;
            View = scan(this, pulse);
            if (!Senses.IsCurrent(View, Actor, Epoch, Revision, Tick, Sequence))
            {
                View = null;
                lastSound = null;
                Cancel("invalid");
                return false;
            }
            if (pulse)
            {
                // Glimpses and unrelated visible props cannot supply a sound's identity.
                lastSound = View.Cues.FirstOrDefault(c => c.Kind == "sound");
                heardAt = Tick;
            }
            if (Current != null && Validate(Current) != "") Cancel("lost");
            return true;
        }

        internal void Chime()
        {
            Cancel("idle");
            Refresh(true);
        }

        // The input field is a deliberately small target selector, not a text model.
        static string Requested(string text)
        {
            switch ((text ?? "").Trim().ToLowerInvariant())
            {
                case "": case "umbrella": case "伞": return "";
                case "red": case "red umbrella": case "红": case "红伞": return "red";
                case "blue": case "blue umbrella": case "蓝": case "蓝伞": return "blue";
                default: return null;
            }
        }

        internal bool Preview(string text)
        {
            Cancel("idle");
            if (!Refresh()) return false;
            var requested = Requested(text);
            if (requested == null) { Status = "unknown"; return false; }
            var visible = View.Items;
            var options = visible.Where(i => i.Verbs.Contains("open") &&
                (requested == "" || i.Id == requested)).ToArray();
            if (options.Length != 1)
            {
                Status = options.Length == 0 ? "unseen" : "choose";
                return false;
            }
            var chosen = options[0];
            bound = resolve(chosen.Id);
            if (bound == null) { Status = "lost"; return false; }
            originRevision = Revision;
            // One lifetime from preview through settlement. Confirmation cannot extend it.
            Current = ledger.Observe(Actor, Tick, visible, PreviewTicks);
            if (!ledger.Propose(Current, "open", new[] { chosen.Id }))
            {
                Cancel("lost");
                return false;
            }
            Status = "preview";
            return true;
        }

        string Validate(Interaction request)
        {
            if (request != Current || request.Actor != Actor || request.Epoch != Epoch ||
                originRevision != Revision || request.Verb != "open" || request.Target == null ||
                !Senses.IsCurrent(View, Actor, Epoch, Revision, Tick, Sequence)) return "changed";
            var original = request.Target;
            var live = View.Items.FirstOrDefault(i => i.Id == original.Id);
            return live != null && live.Generation == original.Generation && live.Verbs.Contains(request.Verb) &&
                live.Distance == original.Distance && live.Alignment == original.Alignment &&
                ReferenceEquals(bound, resolve(original.Id)) ? "" : "changed";
        }

        internal bool Confirm(Interaction displayed)
        {
            if (displayed == null || displayed != Current || displayed.State != "preview") return false;
            if (!Refresh() || displayed != Current || !ledger.Confirm(displayed, Validate))
            {
                if (Current != null) Cancel("lost");
                return false;
            }
            finishAt = Tick + ActionTicks;
            Status = "running";
            return true;
        }

        internal void Advance(long now, bool allowEffect = true)
        {
            if (now < Tick) throw new ArgumentOutOfRangeException(nameof(now));
            Tick = now;
            ledger.Advance(now);
            if (Current?.State == "cancelled") Cancel("expired");
            if (!Refresh() || !allowEffect || Current == null || Current.State != "running" || Tick < finishAt) return;
            // Refresh above includes a fresh physics query, even when time is skipped.
            bool opened = ledger.Settle(Current, Validate, apply);
            Current = null;
            bound = null;
            Status = opened ? "opened" : "lost";
            if (opened) Refresh();
        }
    }
}
