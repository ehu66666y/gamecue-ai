using System;
using System.Collections.Generic;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// Host-only arbitration for a single simulation thread. No scene lookup, consent,
    /// model callbacks or saveable authority. Give agents neither this object nor its slots.
    /// </summary>
    public sealed class ClaimBoard
    {
        // A reference is valid only while its exact award is still in this instance.
        public sealed class Lease { internal Lease() { } }

        sealed class Bid
        {
            internal readonly int Actor, Turn, Slot, Generation, Priority, Until;
            internal Lease Key;

            internal Bid(int actor, int turn, int slot, int generation, int priority, int until)
            {
                Actor = actor;
                Turn = turn;
                Slot = slot;
                Generation = generation;
                Priority = priority;
                Until = until;
            }
        }

        // A slot is zero before publication, +generation when available and
        // -generation after closure, including an effect with an unknown outcome.
        readonly int[] states, lastWinner, turns;
        readonly Bid[] bids;
        readonly Dictionary<int, Bid> holders = new Dictionary<int, Bid>();
        readonly Dictionary<int, Bid> winners = new Dictionary<int, Bid>();
        bool resolved;

        public int Epoch { get; private set; }
        public int Now { get; private set; }
        public int Held => holders.Count;
        public int ActorLimit => bids.Length - 1;
        public int SlotLimit => states.Length - 1;

        public ClaimBoard(int epoch, int actors = 256, int slots = 1024)
        {
            if (epoch < 1) throw new ArgumentOutOfRangeException(nameof(epoch));
            if (actors < 1 || actors > 256) throw new ArgumentOutOfRangeException(nameof(actors));
            if (slots < 1 || slots > 65536) throw new ArgumentOutOfRangeException(nameof(slots));
            Epoch = epoch;
            bids = new Bid[actors + 1];
            turns = new int[actors + 1];
            states = new int[slots + 1];
            lastWinner = new int[slots + 1];
        }

        public bool Reset(int epoch)
        {
            if (epoch <= Epoch) return false;
            Array.Clear(bids, 0, bids.Length);
            Array.Clear(turns, 0, turns.Length);
            Array.Clear(states, 0, states.Length);
            Array.Clear(lastWinner, 0, lastWinner.Length);
            holders.Clear();
            winners.Clear();
            Epoch = epoch;
            Now = 0;
            resolved = false;
            return true;
        }

        void Drop(int actor)
        {
            Bid old = bids[actor];
            if (old == null) return;
            if (old.Key != null) holders.Remove(old.Slot);
            bids[actor] = null;
        }

        /// <summary>Advance the host clock. Unresolved bids do not roll into a later tick.</summary>
        public bool Advance(int epoch, int tick)
        {
            if (epoch != Epoch || tick < Now) return false;
            if (tick == Now) return true;
            for (int actor = 1; actor < bids.Length; ++actor)
            {
                Bid old = bids[actor];
                if (old != null && (old.Key == null || tick >= old.Until)) Drop(actor);
            }
            Now = tick;
            resolved = false;
            return true;
        }

        /// <summary>
        /// Publish authoritative state. A transition to unavailable cannot be undone
        /// without a newer generation. Repeating an open state never extends its lease.
        /// </summary>
        public bool Publish(int epoch, int slot, int generation, bool available, int tick)
        {
            if (slot < 1 || slot >= states.Length || generation < 1 || !Advance(epoch, tick)) return false;
            int old = states[slot];
            if (generation < Math.Abs(old) || (available && old == -generation)) return false;
            int next = available ? generation : -generation;
            if (old == next) return true;
            if (holders.TryGetValue(slot, out Bid previous)) Drop(previous.Actor);
            states[slot] = next;
            return true;
        }

        /// <summary>
        /// Post one already authorized intent per actor, after explicit player consent.
        /// A newer valid turn supersedes the old one even if its resource is unavailable.
        /// The clock, actor-turn IDs and priority must come from the host.
        /// </summary>
        public string Offer(int epoch, int actor, int turn, int slot, int generation, int priority, int tick, int ttl)
        {
            if (actor < 1 || actor >= bids.Length || turn < 1 || tick < 0) return "invalid";
            if (epoch != Epoch || turn <= turns[actor] || !Advance(epoch, tick)) return "stale";
            Drop(actor);
            turns[actor] = turn;
            if (slot < 1 || slot >= states.Length || generation < 1 || priority < 0 || priority > 3 ||
                ttl < 1 || ttl > 3600 || tick > int.MaxValue - ttl) return "invalid";
            if (resolved) return "closed";
            if (states[slot] != generation) return "unavailable";
            // Test occupancy at the barrier, not on arrival. The previous owner
            // may withdraw later in this very tick.
            bids[actor] = new Bid(actor, turn, slot, generation, priority, tick + ttl);
            return "queued";
        }

        // Cyclic ordering starts *after* the last winner. Iteration order and
        // language model confidence are deliberately absent from this decision.
        int Rank(Bid bid) => (bid.Actor - lastWinner[bid.Slot] + ActorLimit - 1) % ActorLimit;

        /// <summary>Seal a round once. Returns the number of new leases or -1 on misuse.</summary>
        public int Resolve(int epoch, int tick)
        {
            if (!Advance(epoch, tick) || resolved) return -1;
            resolved = true;
            for (int actor = 1; actor < bids.Length; ++actor)
            {
                Bid bid = bids[actor];
                if (bid == null || bid.Key != null || states[bid.Slot] != bid.Generation ||
                    holders.ContainsKey(bid.Slot)) continue;
                if (!winners.TryGetValue(bid.Slot, out Bid best) || bid.Priority > best.Priority ||
                    (bid.Priority == best.Priority && Rank(bid) < Rank(best))) winners[bid.Slot] = bid;
            }
            int count = winners.Count;
            for (int actor = 1; actor < bids.Length; ++actor)
            {
                Bid bid = bids[actor];
                if (bid == null || bid.Key != null) continue;
                if (!winners.TryGetValue(bid.Slot, out Bid winner) || winner != bid)
                {
                    bids[actor] = null;
                    continue;
                }
                lastWinner[bid.Slot] = actor;
                bid.Key = new Lease();
                holders.Add(bid.Slot, bid);
            }
            winners.Clear();
            return count;
        }

        /// <summary>Stop bypasses the work queue. Late input cannot revive an older turn.</summary>
        public bool Withdraw(int epoch, int actor, int throughTurn)
        {
            if (epoch != Epoch || actor < 1 || actor >= bids.Length || throughTurn < 1 ||
                throughTurn < turns[actor]) return false;
            Drop(actor);
            turns[actor] = throughTurn;
            return true;
        }

        public Lease LeaseFor(int epoch, int actor, int turn, int tick)
        {
            if (actor < 1 || actor >= bids.Length || turn < 1 || turn != turns[actor] || !Advance(epoch, tick)) return null;
            return bids[actor]?.Key;
        }

        public bool Matches(Lease lease, int actor, int turn, int slot, int generation, int tick)
        {
            if (lease == null || actor < 1 || actor >= bids.Length) return false;
            Bid bid = bids[actor];
            return bid != null && bid.Key == lease && bid.Turn == turn && bid.Slot == slot &&
                bid.Generation == generation && Advance(Epoch, tick) && tick < bid.Until;
        }

        /// <summary>
        /// Last gate inside a host's already revalidated synchronous settle callback.
        /// Consume before mutation. Never resubmit a timeout or failed effect at this generation.
        /// </summary>
        public bool Spend(Lease lease, int actor, int turn, int slot, int generation, int tick)
        {
            if (!Matches(lease, actor, turn, slot, generation, tick)) return false;
            states[slot] = -generation;
            Drop(actor);
            return true;
        }
    }
}
