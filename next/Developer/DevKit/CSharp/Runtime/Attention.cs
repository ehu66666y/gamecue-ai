using System;

namespace LSM.GameAI.Cooperation
{
    /// <summary>A local, optional cue to look or listen. Never a target or permission.</summary>
    public sealed class Attention
    {
        public sealed class Suggestion
        {
            internal readonly object Owner;
            public int Category { get; }
            public int Direction { get; }
            public int Evidence { get; }
            public int ObservedAt { get; }
            public int ReceivedAt { get; }
            public int Expires { get; }
            public string Response { get; }
            internal Suggestion(object owner, int category, Clue clue, string response)
            {
                Owner = owner;
                Category = category;
                Direction = clue.Direction;
                Evidence = clue.Sequence;
                ObservedAt = clue.ObservedTick;
                ReceivedAt = clue.ReceivedTick;
                Expires = clue.ExpiresTick;
                Response = response;
            }
        }

        // A private identity travels only inside the host. No object names,
        // sensor text or authority can be passed with a correction.
        public sealed class Correction
        {
            internal readonly object Source;
            internal readonly int Sequence, Issued;
            internal Correction(object source,int sequence,int tick)
            {
                Source=source;
                Sequence=sequence;
                Issued=tick;
            }
        }

        readonly object owner = new object();
        readonly object[] versions = new object[16];
        readonly object[] sources = new object[ClueJournal.Capacity];
        readonly ClueJournal journal;
        readonly int[] withdrawn = new int[ClueJournal.Capacity];
        readonly int world, actor, revision;
        readonly ClueJournal.Session session;
        int clock = -1;

        public Attention(int world, int actor, int revision, ClueJournal.Session session)
        {
            this.world = world;
            this.actor = actor;
            this.revision = revision;
            this.session = session;
            journal = new ClueJournal(world,actor,revision,session);
            if (!journal.Valid) throw new ArgumentException("Invalid observer");
        }

        bool Advance(int tick)
        {
            if (tick < 0 || tick < clock) return false;
            clock = tick;
            return true;
        }

        bool Active(Clue clue) => withdrawn[(clue.Sequence - 1) % ClueJournal.Capacity] != clue.Sequence;

        int Record(int seq, int tick, object source)
        {
            if (seq == 0) return 0;
            var clues = journal.Read(tick);
            versions[clues[clues.Length-1].Category] = new object();
            sources[(seq-1)%ClueJournal.Capacity] = source;
            return seq;
        }

        public int Observe(int tick, int ttl, int origin, int direction, int category) =>
            Advance(tick) ? Record(journal.Observe(tick,ttl,origin,direction,category),tick,owner) : 0;

        bool Peer(Attention source) => source != null && Object.ReferenceEquals(source.session,session) &&
            source.world == world && source.actor != actor && source.revision == revision;

        /// <summary>Host-controlled, one-hop delivery. Old evidence keeps its original age and expiry.</summary>
        public int Tell(Attention source, int sequence, int tick)
        {
            // A misrouted or withdrawn report must not advance the receiver's clock.
            if (!Peer(source) || sequence <= 0 || tick < source.clock ||
                source.withdrawn[(sequence-1)%ClueJournal.Capacity] == sequence || !Advance(tick)) return 0;
            return Record(journal.HearFrom(source.journal,sequence,tick),tick,source.owner);
        }

        public Correction Retract(int sequence,int tick)
        {
            if (sequence <= 0 || !Advance(tick)) return null;
            foreach (var row in journal.Read(tick))
                if (row.Sequence == sequence && Active(row))
                {
                    withdrawn[(sequence-1)%ClueJournal.Capacity] = sequence;
                    versions[row.Category] = new object();
                    return new Correction(owner,sequence,tick);
                }
            return null;
        }

        /// <summary>Explicit correction on the receiving side. No telepathic updates.</summary>
        public bool NotifyRetraction(Correction correction,int tick)
        {
            if (correction == null || tick < correction.Issued || !Advance(tick)) return false;
            foreach (var row in journal.Read(tick))
                if (row.SourceSequence == correction.Sequence && row.Origin == ClueJournal.Hint &&
                    Object.ReferenceEquals(sources[(row.Sequence-1)%ClueJournal.Capacity],correction.Source) &&
                    Active(row)) return Retract(row.Sequence,tick) != null;
            return false;
        }

        // A fresh sight beats equally recent sound, which beats a relayed clue.
        // Repeating a report does not add weight. Equal conflicting cues ask.
        public Suggestion Read(int category,int tick)
        {
            if (category < 0 || category > 15 || !Advance(tick)) return null;
            var best = default(Clue);
            bool tied = false;
            foreach (var clue in journal.Read(tick))
            {
                if (clue.Category != category || !Active(clue)) continue;
                if (best.Sequence == 0 || clue.ObservedTick > best.ObservedTick ||
                    clue.ObservedTick == best.ObservedTick && clue.Origin < best.Origin)
                {
                    best = clue;
                    tied = false;
                }
                else if (clue.ObservedTick == best.ObservedTick && clue.Origin == best.Origin &&
                         clue.Direction != best.Direction) tied = true;
            }
            if (best.Sequence==0) return null;
            if (tied) return new Suggestion(versions[category],category,default,"ask");
            return new Suggestion(versions[category],category,best,best.Origin==ClueJournal.Sound ? "listen" : "look");
        }

        /// <summary>Call immediately before sampling animation. A conflict is never a pointable direction.</summary>
        public bool Current(Suggestion preview,int tick)
        {
            if (preview==null || preview.Category < 0 || preview.Category > 15 || !Object.ReferenceEquals(preview.Owner,versions[preview.Category]) || preview.Evidence==0) return false;
            var latest=Read(preview.Category,tick);
            return latest!=null && preview.Evidence==latest.Evidence && preview.Direction==latest.Direction;
        }
    }
}
