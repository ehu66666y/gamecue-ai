using System;

namespace LSM.GameAI.Cooperation
{
    /// A snapshot of where to look. Age starts at the original observation.
    public readonly struct Clue
    {
        public int Sequence { get; }
        public int SourceActor { get; }
        public int SourceSequence { get; }
        public int Origin { get; }
        public int Direction { get; }
        public int Category { get; }
        public int ObservedTick { get; }
        public int ReceivedTick { get; }
        public int ExpiresTick { get; }
        public int Age { get; }

        internal Clue(int sequence, int sourceActor, int sourceSequence, int origin, int direction,
            int category, int observedTick, int receivedTick, int expiresTick, int age = 0)
        {
            Sequence = sequence;
            SourceActor = sourceActor;
            SourceSequence = sourceSequence;
            Origin = origin;
            Direction = direction;
            Category = category;
            ObservedTick = observedTick;
            ReceivedTick = receivedTick;
            ExpiresTick = expiresTick;
            Age = age;
        }

        internal Clue At(int tick) => new Clue(Sequence, SourceActor, SourceSequence, Origin, Direction,
            Category, ObservedTick, ReceivedTick, ExpiresTick, tick - ObservedTick);
    }

    /// One actor, on the game thread. Only the host chooses what is safe to record or share.
    public sealed class ClueJournal
    {
        /// Make a new shared instance for each live room, including on reload.
        public sealed class Session
        {
            public int Slot { get; }
            public Session(int slot) { Slot = slot; }
        }

        public const int Sight = 1, Sound = 2, Hint = 3;
        public const int North = 1, East = 2, South = 3, West = 4;
        public const int Capacity = 16, MaxActors = 256, MaxTtl = 3600;
        public const int Schema = 1;
        private const int Magic = 0x454A4347; // GCJE, little endian
        private const int Header = 40, PeerSize = 8, RowSize = 36, Digest = 4;
        public const int MaxSavedBytes = Header + (MaxActors - 1) * PeerSize + Capacity * RowSize + Digest;

        private readonly int world, actor, revision;
        private readonly Session session;
        private Clue[] ring = new Clue[Capacity];
        // Last accepted sequence per sender survives expiry, eviction and reload.
        private int[] heard = new int[MaxActors + 1];
        private int clock = -1, latest;
        public bool Valid { get; }

        public ClueJournal(int world, int actor, int revision, Session session)
        {
            this.world = world;
            this.actor = actor;
            this.revision = revision;
            this.session = session;
            Valid = session != null && session.Slot > 0 && world > 0 && ActorInRange(actor) && revision >= 0;
        }

        private static bool ActorInRange(int value) => value >= 1 && value <= MaxActors;
        private static bool Allowed(int direction, int category) =>
            direction >= North && direction <= West && category >= 0 && category <= 15;

        private bool Advance(int tick)
        {
            if (!Valid || tick < 0 || tick < clock) return false;
            clock = tick;
            return true;
        }

        /// Record a new host observation. Returns its journal sequence, or zero on failure.
        public int Observe(int tick, int ttl, int origin, int direction, int category = 0)
        {
            if ((origin != Sight && origin != Sound) || !Allowed(direction, category) ||
                ttl < 1 || ttl > MaxTtl || tick > int.MaxValue - ttl || latest == int.MaxValue ||
                !Advance(tick)) return 0;
            int seq = ++latest;
            ring[(seq - 1) % Capacity] =
                new Clue(seq, actor, seq, origin, direction, category, tick, tick, tick + ttl);
            return seq;
        }

        /// Host-selected delivery of one sight. A hint cannot be forwarded or refresh its lifetime.
        public int HearFrom(ClueJournal sender, int sourceSequence, int tick)
        {
            if (sender == null || !sender.Valid || !ReferenceEquals(session, sender.session) ||
                world != sender.world || revision != sender.revision || actor == sender.actor ||
                sourceSequence <= 0 || latest == int.MaxValue || tick < sender.clock ||
                !Advance(tick) || sourceSequence <= heard[sender.actor]) return 0;
            Clue source = sender.ring[(sourceSequence - 1) % Capacity];
            if (source.Sequence != sourceSequence || source.Origin != Sight || tick >= source.ExpiresTick)
                return 0;
            int seq = ++latest;
            heard[sender.actor] = sourceSequence;
            ring[(seq - 1) % Capacity] = new Clue(seq, sender.actor, sourceSequence, Hint, source.Direction,
                source.Category, source.ObservedTick, tick, source.ExpiresTick);
            return seq;
        }

        /// Oldest first. Gaps from expired events keep their position in the last 16 sequences.
        public Clue[] Read(int tick)
        {
            if (!Advance(tick)) return Array.Empty<Clue>();
            int count = 0;
            foreach (Clue row in ring) if (row.ExpiresTick > tick) count++;
            if (count == 0) return Array.Empty<Clue>();
            var result = new Clue[count];
            int index = 0;
            for (int i = Math.Max(0, latest - Capacity); i < latest; i++)
            {
                Clue row = ring[i % Capacity];
                if (row.ExpiresTick > tick) result[index++] = row.At(tick);
            }
            return result;
        }

        // Explicit little-endian words keep the save independent of serializers and object layouts.
        private static void Write(byte[] data, ref int p, int value)
        {
            for (int shift = 0; shift < 32; shift += 8)
                data[p++] = unchecked((byte)(value >> shift));
        }

        private static int Take(byte[] data, ref int p)
        {
            int value = data[p] | data[p + 1] << 8 | data[p + 2] << 16 | data[p + 3] << 24;
            p += 4;
            return value;
        }

        // FNV-1a detects accidental corruption. Authenticate untrusted saves in the host.
        private static int Checksum(byte[] data)
        {
            uint hash = 2166136261u;
            for (int i = 0; i < data.Length - Digest; i++)
                hash = unchecked((hash ^ data[i]) * 16777619u);
            return unchecked((int)hash);
        }

        public byte[] Save(int tick)
        {
            if (!Advance(tick)) return Array.Empty<byte>();
            Clue[] rows = Read(tick);
            int peers = 0;
            foreach (int mark in heard) if (mark > 0) peers++;
            var data = new byte[Header + peers * PeerSize + rows.Length * RowSize + Digest];
            int p = 0;
            Write(data, ref p, Magic);
            Write(data, ref p, Schema);
            Write(data, ref p, session.Slot);
            Write(data, ref p, world);
            Write(data, ref p, actor);
            Write(data, ref p, revision);
            Write(data, ref p, tick);
            Write(data, ref p, latest);
            Write(data, ref p, peers);
            Write(data, ref p, rows.Length);
            for (int peer = 1; peer <= MaxActors; peer++)
            {
                if (heard[peer] == 0) continue;
                Write(data, ref p, peer);
                Write(data, ref p, heard[peer]);
            }
            foreach (Clue row in rows)
            {
                Write(data, ref p, row.Sequence);
                Write(data, ref p, row.SourceActor);
                Write(data, ref p, row.SourceSequence);
                Write(data, ref p, row.Origin);
                Write(data, ref p, row.Direction);
                Write(data, ref p, row.Category);
                Write(data, ref p, row.ObservedTick);
                Write(data, ref p, row.ReceivedTick);
                Write(data, ref p, row.ExpiresTick);
            }
            Write(data, ref p, Checksum(data));
            return data;
        }

        /// Atomic and single use. Restore into a fresh journal at or after the checkpoint tick.
        public bool Restore(byte[] data, int tick)
        {
            if (!Valid || clock >= 0 || data == null || data.Length < Header + Digest ||
                data.Length > MaxSavedBytes) return false;
            int p = 0, end = data.Length - Digest;
            if (Take(data, ref end) != Checksum(data) || Take(data, ref p) != Magic ||
                Take(data, ref p) != Schema || Take(data, ref p) != session.Slot ||
                Take(data, ref p) != world || Take(data, ref p) != actor ||
                Take(data, ref p) != revision) return false;
            int saved = Take(data, ref p), last = Take(data, ref p);
            int peers = Take(data, ref p), count = Take(data, ref p);
            if (saved < 0 || saved > tick || last < 0 || peers < 0 || peers >= MaxActors || peers > last ||
                count < 0 || count > Capacity || count > last ||
                data.Length != Header + peers * PeerSize + count * RowSize + Digest) return false;

            var marks = new int[MaxActors + 1];
            int previousPeer = 0;
            for (int i = 0; i < peers; i++)
            {
                int peer = Take(data, ref p), mark = Take(data, ref p);
                if (!ActorInRange(peer) || peer <= previousPeer || peer == actor || mark <= 0) return false;
                marks[peer] = mark;
                previousPeer = peer;
            }

            var entries = new Clue[Capacity];
            int previous = Math.Max(0, last - Capacity), received = 0;
            for (int i = 0; i < count; i++)
            {
                var row = new Clue(
                    sequence: Take(data, ref p), sourceActor: Take(data, ref p), sourceSequence: Take(data, ref p),
                    origin: Take(data, ref p), direction: Take(data, ref p), category: Take(data, ref p),
                    observedTick: Take(data, ref p), receivedTick: Take(data, ref p), expiresTick: Take(data, ref p));
                if (row.Sequence <= previous || row.Sequence > last || row.ReceivedTick < received ||
                    row.ReceivedTick > saved || row.ObservedTick < 0 || row.ObservedTick > row.ReceivedTick ||
                    row.ExpiresTick <= saved || row.ExpiresTick - row.ObservedTick > MaxTtl ||
                    !Allowed(row.Direction, row.Category) || !ActorInRange(row.SourceActor) ||
                    (received == saved && row.Sequence - previous > 1)) return false;
                if (row.Origin != Hint && ((row.Origin != Sight && row.Origin != Sound) ||
                    row.SourceActor != actor || row.SourceSequence != row.Sequence ||
                    row.ReceivedTick != row.ObservedTick)) return false;
                entries[(row.Sequence - 1) % Capacity] = row;
                previous = row.Sequence;
                received = row.ReceivedTick;
            }
            if ((received == saved && previous != last) || !CheckHints(entries, marks, last, peers)) return false;
            ring = entries;
            heard = marks;
            latest = last;
            clock = tick;
            return true;
        }

        // A mark newer than the last visible hint needs a later, expired sequence.
        private static bool CheckHints(Clue[] entries, int[] marks, int last, int peers)
        {
            var next = new int[MaxActors + 1];
            int first = Math.Max(0, last - Capacity), gaps = 0;
            for (int i = last - 1; i >= first; i--)
            {
                Clue row = entries[i % Capacity];
                if (row.Sequence == 0) { gaps++; continue; }
                if (row.Origin != Hint) continue;
                int peer = row.SourceActor;
                if (row.SourceSequence <= 0 || row.SourceSequence > marks[peer]) return false;
                if (next[peer] == 0)
                {
                    peers--;
                    if (row.SourceSequence < marks[peer])
                    {
                        if (gaps == 0) return false;
                        gaps--;
                    }
                }
                else
                {
                    Clue later = entries[(next[peer] - 1) % Capacity];
                    if (row.SourceSequence >= later.SourceSequence || row.ObservedTick > later.ObservedTick)
                        return false;
                }
                next[peer] = row.Sequence;
            }
            return peers <= first + gaps;
        }
    }
}
