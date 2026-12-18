using System;

namespace LSM.GameAI.Cooperation
{
    // One complete view per actor. A request carries no object or decision.
    public readonly struct BurstRequest
    {
        public long Epoch { get; }
        public int Actor { get; }
        public long Generation { get; }
        public long Revision { get; }
        public int Scope { get; }
        public long QueuedAt { get; }
        public long Expires { get; }
        public bool Urgent { get; }
        public int Cost => 1;

        internal BurstRequest(long epoch, int actor, long generation, long revision, int scope,
            long queuedAt, long expires, bool urgent)
        {
            Epoch = epoch;
            Actor = actor;
            Generation = generation;
            Revision = revision;
            Scope = scope;
            QueuedAt = queuedAt;
            Expires = expires;
            Urgent = urgent;
        }
    }

    public readonly struct BurstStep
    {
        public string Status { get; }
        public int RequiredUnits { get; }
        public int Planned { get; }
        public bool Overloaded { get; }
        public int Dispatched { get; }
        public int Units => Dispatched;
        public int Expired { get; }
        public int Pending { get; }
        public long OldestDelay { get; }

        internal BurstStep(string status, int pending, int required = 0, int planned = 0,
            bool overloaded = false, int dispatched = 0, int expired = 0, long oldestDelay = 0)
        {
            Status = status;
            Pending = pending;
            RequiredUnits = required;
            Planned = planned;
            Overloaded = overloaded;
            Dispatched = dispatched;
            Expired = expired;
            OldestDelay = oldestDelay;
        }
    }

    // Fixed relative deadlines and monotonic admission keep the linked dirty set in deadline
    // order. Marking or cancelling an actor is O(1). Planning scans only pending actors.
    public sealed class BurstBudget
    {
        private struct ActorSlot
        {
            internal long Generation, Revision, QueuedAt, Expires;
            internal bool Active, Pending, Urgent;
            internal int Scope, Previous, Next;
        }

        private readonly ActorSlot[] slots;
        private readonly int[] order;
        private long clock, lastStep;
        private int first, last;
        private bool stepping;

        public long Epoch { get; private set; }
        public int Target { get; }
        public int Ceiling { get; }
        public int Horizon { get; }
        public int Count { get; private set; }
        public long QueuedCount { get; private set; }
        public long CoalescedCount { get; private set; }
        public long RejectedCount { get; private set; }
        public long DispatchedCount { get; private set; }
        public long ExpiredCount { get; private set; }
        public long CancelledCount { get; private set; }

        public BurstBudget(long epoch, int actors, int target, int ceiling, int horizon)
        {
            if (epoch <= 0) throw new ArgumentOutOfRangeException(nameof(epoch));
            if (actors < 1 || actors > 4096) throw new ArgumentOutOfRangeException(nameof(actors));
            if (target < 1 || target > 4096) throw new ArgumentOutOfRangeException(nameof(target));
            if (ceiling < target || ceiling > 4096) throw new ArgumentOutOfRangeException(nameof(ceiling));
            if (horizon < 1 || horizon > 4096) throw new ArgumentOutOfRangeException(nameof(horizon));
            Target = target;
            Ceiling = ceiling;
            Horizon = horizon;
            slots = new ActorSlot[actors + 1];
            order = new int[actors];
            Reset(epoch);
        }

        public bool Reset(long newEpoch)
        {
            if (newEpoch <= Epoch) return false;
            CancelledCount += Count;
            Epoch = newEpoch;
            first = last = Count = 0;
            clock = lastStep = -1;
            Array.Clear(slots, 0, slots.Length);
            return true;
        }

        public bool Bind(long epoch, int actor, long generation, long revision) =>
            SetContext(epoch, actor, generation, revision, true);

        public bool Stop(long epoch, int actor, long generation, long revision) =>
            SetContext(epoch, actor, generation, revision, false);

        private bool SetContext(long epoch, int actor, long generation, long revision, bool active)
        {
            if (epoch != Epoch || actor < 1 || actor >= slots.Length || generation < 1 || revision < 0)
                return false;
            ref ActorSlot s = ref slots[actor];
            if (generation < s.Generation || (generation == s.Generation && revision < s.Revision)) return false;
            if (generation == s.Generation && revision == s.Revision)
            {
                if (active == s.Active) return true;
                if (active) return false;
            }
            if (s.Pending) { Remove(actor); ++CancelledCount; }
            s = new ActorSlot { Generation = generation, Revision = revision, Scope = -1, Active = active };
            return true;
        }

        private void Remove(int actor)
        {
            ref ActorSlot s = ref slots[actor];
            if (s.Previous == 0) first = s.Next;
            else slots[s.Previous].Next = s.Next;
            if (s.Next == 0) last = s.Previous;
            else slots[s.Next].Previous = s.Previous;
            s.Pending = false;
            --Count;
        }

        private string Reject(string reason)
        {
            ++RejectedCount;
            return reason;
        }

        // Offer before Step. Multiple dirty cells for one actor must address that
        // actor's complete view using the same context scope.
        public string Offer(long epoch, int actor, long generation, long revision, int scope,
            long now, long expires, int cost = 1, bool urgent = false)
        {
            if (stepping) return Reject("busy");
            if (actor < 1 || actor >= slots.Length || generation < 1 || revision < 0 ||
                scope < 0 || now < 0 || expires < 0 || cost != 1) return Reject("invalid");
            ref ActorSlot s = ref slots[actor];
            if (epoch != Epoch || !s.Active || generation != s.Generation || revision != s.Revision ||
                now < clock) return Reject("stale");
            if (now == lastStep) return Reject("closed");
            if (expires <= now) return Reject("expired");
            if (expires - now != Horizon) return Reject("window");
            clock = now;
            if (s.Scope >= 0 && s.Scope != scope)
            {
                // Never let a moved observer dispatch a request for its previous room.
                Stop(epoch, actor, generation, revision);
                return Reject("scope");
            }
            if (s.Pending && s.Expires <= now) { Remove(actor); ++ExpiredCount; }
            if (s.Pending)
            {
                s.Urgent |= urgent;
                ++CoalescedCount;
                return "coalesced";
            }
            s.Scope = scope;
            s.QueuedAt = now;
            s.Expires = expires;
            s.Urgent = urgent;
            s.Pending = true;
            s.Previous = last;
            s.Next = 0;
            if (last == 0) first = actor;
            else slots[last].Next = actor;
            last = actor;
            ++Count;
            ++QueuedCount;
            return "queued";
        }

        private int Plan(long now)
        {
            int cursor = first, n = 0, required = 0;
            while (cursor != 0)
            {
                int group = cursor;
                long deadline = slots[group].Expires;
                do
                {
                    if (slots[cursor].Urgent) order[n++] = cursor;
                    cursor = slots[cursor].Next;
                } while (cursor != 0 && slots[cursor].Expires == deadline);
                // A promotion may only change order within the same deadline.
                for (int a = group; a != cursor; a = slots[a].Next)
                    if (!slots[a].Urgent) order[n++] = a;
                int remaining = (int)(deadline - now);
                required = Math.Max(required, 1 + (n - 1) / remaining);
            }
            return required;
        }

        public BurstStep Step(long now, Action<BurstRequest> observe)
        {
            if (stepping) return new BurstStep("busy", Count);
            if (now < 0 || observe == null) return new BurstStep("invalid", Count);
            if (now < clock) return new BurstStep("stale", Count);
            if (now == lastStep) return new BurstStep("duplicate", Count);
            clock = lastStep = now;
            int expired = 0;
            while (first != 0 && slots[first].Expires <= now)
            {
                Remove(first);
                ++expired;
                ++ExpiredCount;
            }
            int required = Plan(now), candidates = Count;
            int planned = Math.Min(candidates, Math.Min(Ceiling, Math.Max(Target, required)));
            long epoch = Epoch, delay = 0;
            int dispatched = 0;
            stepping = true;
            try
            {
                for (int i = 0; i < candidates && dispatched < planned; ++i)
                {
                    int a = order[i];
                    ref ActorSlot s = ref slots[a];
                    if (!s.Pending) continue; // An earlier callback invalidated this actor.
                    var job = new BurstRequest(epoch, a, s.Generation, s.Revision, s.Scope, s.QueuedAt, s.Expires, s.Urgent);
                    Remove(a);
                    ++DispatchedCount;
                    ++dispatched;
                    delay = Math.Max(delay, now - job.QueuedAt);
                    observe(job);
                    if (Epoch != epoch) break;
                }
            }
            finally { stepping = false; }
            string status = Epoch != epoch ? "reset" : Count > 0 ? "budget" : "drained";
            return new BurstStep(status, Count, required, planned, required > Ceiling, dispatched, expired, delay);
        }
    }
}
