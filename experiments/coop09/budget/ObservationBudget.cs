using System;
using System.Collections.Generic;
using System.Diagnostics;

namespace LSM.GameAI.Cooperation
{
    // An address for a fresh observation on the game thread. No targets or permissions.
    public readonly struct ObservationRequest
    {
        public long Epoch { get; }
        public int Actor { get; }
        public long Generation { get; }
        public long Revision { get; }
        public int Scope { get; }
        public long QueuedAt { get; }
        public long Expires { get; }
        public int Cost { get; }
        public bool Urgent { get; }

        internal ObservationRequest(long epoch, int actor, long generation, long revision,
            int scope, long queuedAt, long expires, int cost, bool urgent)
        {
            Epoch = epoch;
            Actor = actor;
            Generation = generation;
            Revision = revision;
            Scope = scope;
            QueuedAt = queuedAt;
            Expires = expires;
            Cost = cost;
            Urgent = urgent;
        }
    }

    public readonly struct ObservationStep
    {
        public string Status { get; }
        public int Dispatched { get; }
        public int Units { get; }
        public int Pending { get; }
        public int Expired { get; }
        public long OldestDelay { get; }

        internal ObservationStep(string status, int pending, int dispatched = 0,
            int units = 0, int expired = 0, long oldestDelay = 0)
        {
            Status = status;
            Pending = pending;
            Dispatched = dispatched;
            Units = units;
            Expired = expired;
            OldestDelay = oldestDelay;
        }
    }

    // One game thread and one world. Slot zero is the null link in every list.
    public sealed class ObservationBudget
    {
        private struct Context
        {
            internal long Generation, Revision;
            internal bool Active;
            internal int First;
        }

        private struct Slot
        {
            internal ObservationRequest Job;
            internal int Previous, Next, ActorPrevious, ActorNext, HeapIndex;
        }

        private readonly Context[] contexts;
        private readonly Slot[] slots;
        private readonly Dictionary<long, int> byScope;
        private readonly int[] heap;
        private readonly int[] head = new int[2], tail = new int[2];
        private int free, burst;
        private long clock, lastStep;
        private bool stepping;

        public long Epoch { get; private set; }
        public int UnitsPerStep { get; }
        public int Count => byScope.Count;
        // Lifetime accounting, including reloads. RejectedCount includes FullCount.
        public long QueuedCount { get; private set; }
        public long CoalescedCount { get; private set; }
        public long RejectedCount { get; private set; }
        public long FullCount { get; private set; }
        public long ExpiredCount { get; private set; }
        public long CancelledCount { get; private set; }
        public long DispatchedCount { get; private set; }

        public ObservationBudget(long epoch, int actors, int capacity, int unitsPerStep)
        {
            if (epoch < 1) throw new ArgumentOutOfRangeException(nameof(epoch));
            if (actors < 1 || actors > 4096) throw new ArgumentOutOfRangeException(nameof(actors));
            if (capacity < 1 || capacity > 4096) throw new ArgumentOutOfRangeException(nameof(capacity));
            if (unitsPerStep < 1 || unitsPerStep > 4096) throw new ArgumentOutOfRangeException(nameof(unitsPerStep));
            UnitsPerStep = unitsPerStep;
            contexts = new Context[actors + 1];
            slots = new Slot[capacity + 1];
            byScope = new Dictionary<long, int>(capacity);
            heap = new int[capacity + 1];
            Reset(epoch);
        }

        // Conservative square of host cells. Unknown range means refresh.
        public static bool Interested(int x, int y, int radius, int dirtyX, int dirtyY) =>
            radius < 0 || (Math.Abs((long)x - dirtyX) <= radius && Math.Abs((long)y - dirtyY) <= radius);

        public bool Reset(long newEpoch)
        {
            if (newEpoch <= Epoch) return false;
            CancelledCount += Count;
            Epoch = newEpoch;
            byScope.Clear();
            Array.Clear(contexts, 0, contexts.Length);
            Array.Clear(slots, 0, slots.Length);
            for (int i = 1; i < slots.Length - 1; ++i) slots[i].Next = i + 1;
            free = 1;
            head[0] = head[1] = tail[0] = tail[1] = burst = 0;
            clock = lastStep = -1;
            return true;
        }

        public bool Bind(long epoch, int actor, long generation, long revision) =>
            SetContext(epoch, actor, generation, revision, true);

        public bool Stop(long epoch, int actor, long generation, long revision) =>
            SetContext(epoch, actor, generation, revision, false);

        // A stop can arrive before the corresponding bind. Remember its high-water mark.
        private bool SetContext(long epoch, int actor, long generation, long revision, bool active)
        {
            if (epoch != Epoch || actor < 1 || actor >= contexts.Length || generation < 1 || revision < 0)
                return false;
            ref Context c = ref contexts[actor];
            if (generation < c.Generation || (generation == c.Generation && revision < c.Revision)) return false;
            if (generation == c.Generation && revision == c.Revision)
            {
                if (active == c.Active) return true;
                if (active) return false;
            }
            while (c.First != 0)
            {
                Remove(c.First);
                ++CancelledCount;
            }
            c.Generation = generation;
            c.Revision = revision;
            c.Active = active;
            return true;
        }

        private string Reject(string reason)
        {
            ++RejectedCount;
            if (reason == "full") ++FullCount;
            return reason;
        }

        // Only the bound generation and revision can own slots. Distinct scopes never merge.
        private static long Key(int actor, int scope) => ((long)scope << 13) | (uint)actor;

        public string Offer(long epoch, int actor, long generation, long revision, int scope,
            long now, long expires, int cost = 1, bool urgent = false)
        {
            if (stepping) return Reject("busy");
            if (actor < 1 || actor >= contexts.Length || generation < 1 || revision < 0 ||
                scope < 0 || now < 0 || expires < 0 || cost < 1) return Reject("invalid");
            ref Context c = ref contexts[actor];
            if (epoch != Epoch || !c.Active || generation != c.Generation || revision != c.Revision ||
                now < clock) return Reject("stale");
            clock = now;
            if (expires <= now) return Reject("expired");
            long key = Key(actor, scope);
            byScope.TryGetValue(key, out int id);
            if (id != 0 && slots[id].Job.Expires <= now)
            {
                Remove(id);
                ++ExpiredCount;
                id = 0;
            }
            if (cost > UnitsPerStep)
            {
                // A higher estimate must not leave an underpriced duplicate in flight.
                if (id != 0) { Remove(id); ++CancelledCount; }
                return Reject("too_costly");
            }
            if (id != 0)
            {
                ObservationRequest old = slots[id].Job;
                bool promote = urgent && !old.Urgent;
                if (promote) Unlink(id);
                slots[id].Job = new ObservationRequest(epoch, actor, generation, revision, scope,
                    old.QueuedAt, Math.Min(old.Expires, expires), Math.Max(old.Cost, cost), urgent || old.Urgent);
                if (promote) Append(id);
                if (expires < old.Expires) SiftUp(slots[id].HeapIndex, id);
                ++CoalescedCount;
                return "coalesced";
            }
            if (free == 0)
            {
                // Reclaim at most one expired request, even if many expired together.
                if (slots[heap[1]].Job.Expires > now) return Reject("full");
                Remove(heap[1]);
                ++ExpiredCount;
            }
            id = free;
            free = slots[id].Next;
            slots[id].Job = new ObservationRequest(epoch, actor, generation, revision, scope, now, expires, cost, urgent);
            slots[id].ActorNext = c.First;
            if (c.First != 0) slots[c.First].ActorPrevious = id;
            c.First = id;
            byScope.Add(key, id);
            Append(id);
            SiftUp(Count, id);
            ++QueuedCount;
            return "queued";
        }

        // Supply a synchronous fresh-observation callback. Stops, rebinds and reloads stay
        // immediate inside the callback. A recursive step or offer cannot spend extra units.
        public ObservationStep Step(long now, Action<ObservationRequest> observe, long softMicroseconds = 0)
        {
            if (stepping) return new ObservationStep("busy", Count);
            if (now < 0 || observe == null || softMicroseconds < 0) return new ObservationStep("invalid", Count);
            if (now < clock) return new ObservationStep("stale", Count);
            if (now == lastStep) return new ObservationStep("duplicate", Count);
            clock = lastStep = now;
            long started = softMicroseconds > 0 ? Stopwatch.GetTimestamp() : 0;
            long epoch = Epoch, oldestDelay = 0;
            int dispatched = 0, units = 0, expired = 0;
            string status = "drained";
            stepping = true;
            try
            {
                while (Count != 0)
                {
                    int lane = head[1] != 0 && (head[0] == 0 || burst < 3) ? 1 : 0;
                    int id = head[lane];
                    ObservationRequest job = slots[id].Job;
                    bool overdue = job.Expires <= now;
                    // Keep the head in place instead of skipping expensive work forever.
                    if (units + expired + (overdue ? 1 : job.Cost) > UnitsPerStep)
                    {
                        status = "budget";
                        break;
                    }
                    Remove(id);
                    burst = lane == 1 ? Math.Min(3, burst + 1) : 0;
                    if (overdue)
                    {
                        ++expired;
                        ++ExpiredCount;
                    }
                    else
                    {
                        units += job.Cost;
                        ++dispatched;
                        ++DispatchedCount;
                        oldestDelay = Math.Max(oldestDelay, now - job.QueuedAt);
                        observe(job);
                        if (Epoch != epoch) { status = "reset"; break; }
                    }
                    // A callback cannot be preempted. Clock-free by default for replay.
                    if (softMicroseconds > 0 && (Stopwatch.GetTimestamp() - started) * 1000000.0 >=
                        (double)softMicroseconds * Stopwatch.Frequency) { status = "elapsed"; break; }
                }
                return new ObservationStep(status, Count, dispatched, units, expired, oldestDelay);
            }
            finally { stepping = false; }
        }

        private void Append(int id)
        {
            ref Slot slot = ref slots[id];
            int lane = slot.Job.Urgent ? 1 : 0;
            slot.Next = 0;
            slot.Previous = tail[lane];
            if (slot.Previous == 0) head[lane] = id;
            else slots[slot.Previous].Next = id;
            tail[lane] = id;
        }

        private void Unlink(int id)
        {
            ref Slot slot = ref slots[id];
            int lane = slot.Job.Urgent ? 1 : 0;
            if (slot.Previous == 0) head[lane] = slot.Next;
            else slots[slot.Previous].Next = slot.Next;
            if (slot.Next == 0) tail[lane] = slot.Previous;
            else slots[slot.Next].Previous = slot.Previous;
        }

        private void Remove(int id)
        {
            ref Slot slot = ref slots[id];
            Unlink(id);
            if (slot.ActorPrevious == 0) contexts[slot.Job.Actor].First = slot.ActorNext;
            else slots[slot.ActorPrevious].ActorNext = slot.ActorNext;
            if (slot.ActorNext != 0) slots[slot.ActorNext].ActorPrevious = slot.ActorPrevious;
            byScope.Remove(Key(slot.Job.Actor, slot.Job.Scope));
            RemoveDeadline(slot.HeapIndex);
            slot = new Slot { Next = free };
            free = id;
        }

        // Exactly one heap entry per pending request. Updating a deadline never appends debris.
        private bool Earlier(int a, int b)
        {
            long x = slots[a].Job.Expires, y = slots[b].Job.Expires;
            return x < y || (x == y && a < b);
        }

        private void Place(int index, int id)
        {
            heap[index] = id;
            slots[id].HeapIndex = index;
        }

        private void SiftUp(int index, int id)
        {
            while (index > 1 && Earlier(id, heap[index / 2]))
            {
                Place(index, heap[index / 2]);
                index /= 2;
            }
            Place(index, id);
        }

        private void RemoveDeadline(int index)
        {
            int size = Count;
            if (index > size) return;
            int id = heap[size + 1];
            if (index > 1 && Earlier(id, heap[index / 2])) { SiftUp(index, id); return; }
            while (index * 2 <= size)
            {
                int child = index * 2;
                if (child < size && Earlier(heap[child + 1], heap[child])) ++child;
                if (!Earlier(heap[child], id)) break;
                Place(index, heap[child]);
                index = child;
            }
            Place(index, id);
        }
    }
}
