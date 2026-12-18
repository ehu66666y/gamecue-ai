using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    /// <summary>
    /// One host, one thread and one loaded world. A proposal, an exclusive lease,
    /// a fresh view and the host's final guard are all required for a simulated effect.
    /// </summary>
    public sealed class ClaimRoom : IDisposable
    {
        /// <summary>One registration. No public transition can bypass the shared board.</summary>
        public sealed class Channel
        {
            readonly int actor, ttl;
            readonly ReviewCoordinator stream;
            ClaimRoom owner;
            TurnContext snapshot;
            long deadline;

            internal Channel(ClaimRoom owner, int actor, ReviewCoordinator stream, int ttl)
            {
                this.owner = owner;
                this.actor = actor;
                this.stream = stream;
                this.ttl = ttl;
            }

            public ScopedTurn Current => owner == null ? null : stream.Current;
            public bool AwaitingReview => owner != null && stream.AwaitingReview;
            public string[] CandidateIds => owner == null ? Array.Empty<string>() : stream.CandidateIds;

            /// <summary>Changed evidence also invalidates a bid between Offer and Resolve.</summary>
            public PerceptionFrame Sample(string name, long epoch, long revision, long tick, long sequence,
                Percept[] evidence, ObservedItem[] allowed)
            {
                var room = owner;
                var peer = room?.Lookup(actor);
                if (peer == null) return null;
                var frame = peer.Eyes.Sample(name, epoch, revision, tick, sequence, evidence, allowed);
                // Late or foreign packets did not supersede the current sample.
                if (peer.Live != null && frame.Reason != "scope" && frame.Reason != "stale" &&
                    (!frame.Valid || snapshot == null || Remaining(frame, 1, snapshot.PlayerDistances, snapshot.Horizontal) == 0))
                    room.Drop(actor, peer, true);
                return frame;
            }

            public ScopedTurn Ask(string input, PerceptionFrame frame, string offeredVerb = "",
                IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
            {
                var room = owner;
                if (room == null || room.closed) return null;
                room.Drop(actor, room.peers[actor], false);
                snapshot = null;
                ScopedTurn shown = stream.Ask(input, frame, offeredVerb, playerDistances, horizontal);
                if (owner == null) { stream.Invalidate(); return null; }
                if (shown.CanConfirm || stream.CandidateIds.Length != 0)
                {
                    snapshot = new TurnContext(frame.Actor, frame.Revision, frame.Items, playerDistances, horizontal);
                    deadline = frame.Tick + ttl;
                }
                return shown;
            }

            public ReviewJob BeginReview(ScopedTurn ticket, PerceptionFrame frame, string publicText, string lang,
                ReviewOption[] ranked, int deadlineMs = 1000, bool verifyPreview = false)
            {
                if (owner == null || owner.peers[actor].Live != null) return null;
                return stream.BeginReview(ticket, frame, publicText, lang, ranked, deadlineMs, verifyPreview);
            }

            public ScopedTurn Finish(ReviewJob job, ReviewReply reply, PerceptionFrame frame,
                IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
                => owner?.Lookup(actor)?.Stream.Finish(job, reply, frame, playerDistances, horizontal);

            public bool Expire(long tick) => owner != null && stream.Expire(tick);

            internal void Detach()
            {
                owner = null;
                snapshot = null;
                stream.Invalidate();
            }

            static bool Axes(IReadOnlyDictionary<string, float> old, IReadOnlyDictionary<string, float> fresh)
            {
                if (old.Count != (fresh?.Count ?? 0)) return false;
                foreach (var p in old)
                    if (!fresh.TryGetValue(p.Key, out float v) || v != p.Value) return false;
                return true;
            }

            // Keep the 0.8 agreement check at Confirm AND check here, before an obsolete
            // high-priority request can evict a live one. Sensor order is immaterial.
            internal int Remaining(PerceptionFrame frame, int requested,
                IReadOnlyDictionary<string, float> playerDistances, IReadOnlyDictionary<string, float> horizontal)
            {
                if (snapshot == null || requested < 1 || requested > 3600 || frame.Tick >= deadline ||
                    frame.Revision != snapshot.Revision || frame.Actor != snapshot.Actor ||
                    !Axes(snapshot.PlayerDistances, playerDistances) || !Axes(snapshot.Horizontal, horizontal)) return 0;
                var items = frame.Items;
                if (items.Length != snapshot.Items.Count) return 0;
                var visible = items.ToDictionary(row => row.Id, StringComparer.Ordinal);
                foreach (var old in snapshot.Items)
                {
                    if (!visible.TryGetValue(old.Id, out var current) || old.Generation != current.Generation ||
                        old.Distance != current.Distance || old.Alignment != current.Alignment || old.Label != current.Label ||
                        !old.Verbs.SequenceEqual(current.Verbs) || !old.Names.SequenceEqual(current.Names) ||
                        !old.Tags.SequenceEqual(current.Tags)) return 0;
                }
                return (int)Math.Min(requested, deadline - frame.Tick);
            }
        }

        sealed class Peer
        {
            internal readonly string Name;
            internal readonly Perception Eyes;
            internal readonly ReviewCoordinator Stream;
            internal Channel Input;
            internal Request Live;

            internal Peer(string name, Perception eyes, ReviewCoordinator stream)
            {
                Name = name;
                Eyes = eyes;
                Stream = stream;
            }
        }

        sealed class Request
        {
            internal readonly ScopedTurn Display;
            internal readonly int Serial, Slot, Generation, Tick;
            internal ClaimBoard.Lease Award;
            internal bool Running;

            internal Request(ScopedTurn display, int serial, int slot, int generation, int tick)
            {
                Display = display;
                Serial = serial;
                Slot = slot;
                Generation = generation;
                Tick = tick;
            }
        }

        readonly ClaimBoard board;
        readonly Peer[] peers;
        readonly int[] serials;
        readonly Dictionary<string, int> slots = new Dictionary<string, int>(StringComparer.Ordinal);
        bool inside, closed;
        public int Epoch => board.Epoch;
        public int Held => board.Held;
        public int Now => board.Now;
        public bool Closed => closed;

        public ClaimRoom(int epoch, int actors = 256, int objects = 1024)
        {
            board = new ClaimBoard(epoch, actors, objects);
            peers = new Peer[actors + 1];
            serials = new int[peers.Length];
        }

        static bool Id(string value)
        {
            if (string.IsNullOrEmpty(value) || value.Length > 64) return false;
            foreach (char c in value)
                if (!(c >= 'A' && c <= 'Z' || c >= 'a' && c <= 'z' || c >= '0' && c <= '9' ||
                    c == '_' || c == '.' || c == '-')) return false;
            return true;
        }

        Peer Lookup(int actor) => !closed && actor > 0 && actor < peers.Length ? peers[actor] : null;

        /// <summary>Each agent owns its eyes and a private preview ledger. Only the room arbitrates shared state.</summary>
        public bool Register(int actor, string name, IDictionary<string, string[]> verbs, bool enableReview = false,
            string[] addresses = null, int ttl = 300)
        {
            if (closed || inside || actor < 1 || actor >= peers.Length || peers[actor] != null ||
                !Id(name) || verbs == null || ttl < 1 || ttl > 36000) return false;
            foreach (Peer p in peers)
                if (p?.Name == name) return false;
            var eyes = new Perception(name, Epoch);
            try
            {
                var stream = new ReviewCoordinator(new InteractionSession(Epoch), eyes, verbs, enableReview, addresses, ttl);
                peers[actor] = new Peer(name, eyes, stream) { Input = new Channel(this, actor, stream, ttl) };
                return true;
            }
            catch (ArgumentException) { return false; }
        }

        public Channel Senses(int actor) => Lookup(actor)?.Input;

        /// <summary>Use for Ask and optional review only. Shared effects must go through this room.</summary>
        public Channel Commands(int actor) => Lookup(actor)?.Input;

        /// <summary>Free a seat without reviving its old turn numbers or outstanding jobs.</summary>
        public bool Unregister(int actor)
        {
            Peer peer = Lookup(actor);
            if (peer == null) return false;
            peers[actor] = null;
            Drop(actor, peer, false);
            peer.Input.Detach();
            return true;
        }

        static bool Live(Peer peer, PerceptionFrame frame, int epoch) =>
            frame?.Valid == true && frame.Tick >= 0 && frame.Tick <= int.MaxValue &&
            peer.Eyes.IsCurrent(frame, peer.Name, epoch, frame.Revision, frame.Tick, frame.Sequence);

        void Drop(int actor, Peer peer, bool invalidate)
        {
            Request request = peer.Live;
            if (request == null) return;
            peer.Live = null;
            board.Withdraw(Epoch, actor, request.Serial);
            if (invalidate && peer.Stream.Current == request.Display) peer.Stream.Invalidate();
        }

        /// <summary>Call immediately on any new input, manual takeover or loss of permission.</summary>
        public void Interrupt(int actor)
        {
            Peer peer = Lookup(actor);
            if (peer == null) return;
            Drop(actor, peer, false);
            peer.Stream.Invalidate();
        }

        void Sweep()
        {
            for (int actor = 1; actor < peers.Length; ++actor)
            {
                Peer peer = peers[actor];
                Request r = peer?.Live;
                if (r == null) continue;
                bool valid = r.Award == null ? r.Tick == Now :
                    board.Matches(r.Award, actor, r.Serial, r.Slot, r.Generation, Now);
                if (!valid || peer.Stream.Current != r.Display) Drop(actor, peer, true);
            }
        }

        public bool Advance(int tick)
        {
            if (closed || !board.Advance(Epoch, tick)) return false;
            Sweep();
            return true;
        }

        /// <summary>One stable host identifier per resource, across every verb and actor.</summary>
        public bool Publish(string id, int generation, bool available, int tick)
        {
            if (closed || !Id(id) || generation < 1 || tick < Now) return false;
            if (!slots.TryGetValue(id, out int slot))
            {
                if (slots.Count == board.SlotLimit) return false;
                slots.Add(id, slot = slots.Count + 1);
            }
            if (tick > Now && !Advance(tick)) return false;
            if (!board.Publish(Epoch, slot, generation, available, tick)) return false;
            for (int actor = 1; actor < peers.Length; ++actor)
            {
                var peer = peers[actor];
                var r = peer?.Live;
                if (r != null && r.Slot == slot && (!available || r.Generation != generation))
                    Drop(actor, peer, true);
            }
            return true;
        }

        /// <summary>Collect one explicit confirmation. The host decides priority, never the language model.</summary>
        public bool Offer(int actor, ScopedTurn shown, PerceptionFrame view, int priority = 1, int ttl = 8,
            IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
        {
            Peer peer = Lookup(actor);
            if (peer == null || inside || shown == null || shown != peer.Stream.Current || !shown.CanConfirm ||
                shown.Route != "preview" || !Live(peer, view, Epoch) || view.Tick < Now) return false;
            if (peer.Live?.Display == shown) return false;
            Drop(actor, peer, false);
            ttl = peer.Input.Remaining(view, ttl, playerDistances, horizontal);
            if (ttl == 0 || serials[actor] == int.MaxValue || !slots.TryGetValue(shown.TargetId, out int slot))
            {
                peer.Stream.Invalidate();
                return false;
            }
            int serial = ++serials[actor];
            int tick = (int)view.Tick;
            var item = Array.Find(view.Items, row => row.Id == shown.TargetId);
            if (item == null || item.Generation > int.MaxValue ||
                board.Offer(Epoch, actor, serial, slot, (int)item.Generation, priority, tick, ttl) != "queued")
            {
                peer.Stream.Invalidate();
                return false;
            }
            peer.Live = new Request(shown, serial, slot, (int)item.Generation, tick);
            return true;
        }

        /// <summary>Call once after collecting the tick's confirmations. Losers must ask again.</summary>
        public int Resolve(int tick)
        {
            if (inside || !Advance(tick)) return -1;
            int count = board.Resolve(Epoch, tick);
            if (count < 0) return -1;
            for (int actor = 1; actor < peers.Length; ++actor)
            {
                Peer peer = peers[actor];
                Request r = peer?.Live;
                if (r == null || r.Award != null) continue;
                r.Award = board.LeaseFor(Epoch, actor, r.Serial, tick);
                if (r.Award == null) Drop(actor, peer, true);
            }
            return count;
        }

        public bool Confirm(int actor, ScopedTurn shown, PerceptionFrame view, Func<Interaction, string> guard,
            IReadOnlyDictionary<string, float> playerDistances = null, IReadOnlyDictionary<string, float> horizontal = null)
            => Step(actor, shown, view, guard, null, false, playerDistances, horizontal);

        /// <summary>Spend before mutation. Verify synchronously, then publish the host's new generation.</summary>
        public bool Settle(int actor, ScopedTurn shown, PerceptionFrame view, Func<Interaction, string> guard,
            Func<Interaction, bool> applyAndVerify, IReadOnlyDictionary<string, float> playerDistances = null,
            IReadOnlyDictionary<string, float> horizontal = null)
            => Step(actor, shown, view, guard, applyAndVerify, true, playerDistances, horizontal);

        bool Step(int actor, ScopedTurn shown, PerceptionFrame view, Func<Interaction, string> guard,
            Func<Interaction, bool> effect, bool settle, IReadOnlyDictionary<string, float> playerDistances,
            IReadOnlyDictionary<string, float> horizontal)
        {
            Peer peer = Lookup(actor);
            Request r = peer?.Live;
            if (inside || r == null || shown != r.Display || r.Award == null || r.Running != settle) return false;
            if (peer.Stream.Current != shown || !Live(peer, view, Epoch) || guard == null || settle && effect == null)
            {
                Drop(actor, peer, true);
                return false;
            }
            int tick = (int)view.Tick;
            bool Active() => !closed && peer.Live == r && peer.Stream.Current == shown &&
                board.Matches(r.Award, actor, r.Serial, r.Slot, r.Generation, tick);
            string Check(Interaction command)
            {
                if (!Active() || command.Actor != peer.Name || command.Target.Id != shown.TargetId ||
                    command.Target.Generation != r.Generation || command.Verb != shown.Verb) return "stale_claim";
                string result = guard(command);
                if (!Active()) return "stale_claim";
                return result == "" || Id(result) ? result : "unavailable";
            }
            bool Apply(Interaction command) => Active() &&
                board.Spend(r.Award, actor, r.Serial, r.Slot, r.Generation, tick) && effect(command);
            inside = true;
            bool ok = false;
            try
            {
                if (!Active()) return false;
                ok = settle ? peer.Stream.Settle(shown, view, Check, Apply, playerDistances, horizontal)
                            : peer.Stream.Confirm(shown, view, Check, playerDistances, horizontal);
                // Spend is final even when acknowledgement is lost to a simultaneous stop.
                if (ok && (closed || peer.Live != r || peer.Stream.Current != shown)) ok = false;
                if (!settle && ok) r.Running = true;
                return ok;
            }
            finally
            {
                inside = false;
                if (peer.Live == r && (settle || !ok)) Drop(actor, peer, !ok);
            }
        }

        /// <summary>Dispose before restore, travel or unload. A replacement room starts without leases.</summary>
        public void Dispose()
        {
            if (closed) return;
            closed = true;
            for (int actor = 1; actor < peers.Length; ++actor)
            {
                Peer peer = peers[actor];
                if (peer == null) continue;
                Drop(actor, peer, false);
                peer.Input.Detach();
            }
        }
    }
}
