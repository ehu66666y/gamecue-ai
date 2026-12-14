using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI
{
    // A pulse belongs to the stamped Sample batch. Only a clear sight can carry an identity.
    public sealed class Percept
    {
        public const int Clear = 70;
        public const int Localized = 35;
        public string Kind { get; }
        public string Direction { get; }
        public int Strength { get; }
        public ObservedItem Item { get; }

        private Percept(string kind, string direction, int strength, ObservedItem item = null)
        {
            if (strength < 1 || strength > 100) throw new ArgumentOutOfRangeException(nameof(strength));
            if (direction != "unknown" && direction != "left" && direction != "right" && direction != "front")
                throw new ArgumentException("Unknown sector.", nameof(direction));
            Kind = kind;
            Direction = strength < Localized ? "unknown" : direction;
            Strength = strength;
            Item = item;
        }

        public static Percept Sight(ObservedItem item, int strength = 100, string direction = "unknown")
        {
            if (item == null) throw new ArgumentNullException(nameof(item));
            return strength < Clear ? Glimpse(direction, strength) : new Percept("sight", direction, strength, item);
        }

        public static Percept Glimpse(string direction = "unknown", int strength = 50) =>
            new Percept("glimpse", direction, strength);
        public static Percept Sound(string direction = "unknown", int strength = 50) =>
            new Percept("sound", direction, strength);
        public static Percept Proximity(string direction = "unknown", int strength = 50) =>
            new Percept("proximity", direction, strength);
    }

    // Next is advice for the host's UI. This snapshot is never an interaction receipt.
    public sealed class PerceptionFrame
    {
        public bool Valid { get; internal set; }
        public string Actor { get; internal set; }
        public long Epoch { get; internal set; }
        public long Revision { get; internal set; }
        public long Tick { get; internal set; }
        public long Sequence { get; internal set; }
        public string Next { get; internal set; } = "abstain";
        public string Reason { get; internal set; }
        public string Direction { get; internal set; } = "unknown";
        public int Confidence { get; internal set; }
        public int Age { get; internal set; }
        public int MemoryCount { get; internal set; }
        public IReadOnlyList<Percept> Cues { get; internal set; } = Array.Empty<Percept>();
        private ObservedItem[] items = Array.Empty<ObservedItem>();
        public ObservedItem[] Items
        {
            get => items.Length == 0 ? Array.Empty<ObservedItem>() : (ObservedItem[])items.Clone();
            internal set => items = value;
        }

        internal PerceptionFrame() { }

        // For "what made that sound?" never substitute an unrelated visible object.
        public PerceptionFrame ForSignal()
        {
            var answer = new PerceptionFrame { Actor = Actor, Epoch = Epoch, Revision = Revision,
                Tick = Tick, Sequence = Sequence, Valid = Valid, Reason = Valid ? "no_evidence" : Reason, Cues = Cues };
            if (Valid && Cues.Count > 0) Perception.Advise(answer, Cues);
            return answer;
        }
    }

    // One game-thread instance per actor and save epoch. A revision is a context boundary.
    public sealed class Perception
    {
        private const int MaxItems = 128, MaxCues = 32;
        private readonly int memoryTicks, capacity;
        private readonly string actor;
        private long epoch, revision = -1, tick = -1, sequence = -1;
        private PerceptionFrame current;

        // An ID deduplicates previous sightings privately. Never return or resolve a remembered ID.
        private readonly struct Trace
        {
            internal readonly string Id, Direction;
            internal readonly int Strength;
            internal readonly long Tick;
            internal Trace(Percept sight, long tick)
            {
                Id = sight.Item.Id;
                Direction = sight.Direction;
                Strength = sight.Strength;
                Tick = tick;
            }
        }
        private readonly List<Trace> memory = new List<Trace>();

        public Perception(string actor, long epoch, int memoryTicks = 12, int capacity = 8)
        {
            Rules.Identifier(actor, 64, nameof(actor));
            if (epoch <= 0) throw new ArgumentOutOfRangeException(nameof(epoch));
            if (memoryTicks < 1 || memoryTicks > 3600) throw new ArgumentOutOfRangeException(nameof(memoryTicks));
            if (capacity < 0 || capacity > 32) throw new ArgumentOutOfRangeException(nameof(capacity));
            this.actor = actor;
            this.memoryTicks = memoryTicks;
            this.capacity = capacity;
            Reset(epoch);
        }

        public bool Reset(long newEpoch)
        {
            if (newEpoch <= epoch) return false;
            epoch = newEpoch;
            revision = tick = sequence = -1;
            current = null;
            memory.Clear();
            return true;
        }

        public bool IsCurrent(PerceptionFrame frame, string actor, long epoch, long revision, long tick, long sequence) =>
            frame != null && ReferenceEquals(frame, current) && this.actor == actor && this.epoch == epoch &&
            this.revision == revision && this.tick == tick && this.sequence == sequence;

        private static bool Same(ObservedItem a, ObservedItem b) =>
            ReferenceEquals(a, b) || (a.Id == b.Id && a.Generation == b.Generation && a.Label == b.Label &&
            a.Distance == b.Distance && a.Alignment == b.Alignment && a.Verbs.SequenceEqual(b.Verbs) &&
            a.Tags.SequenceEqual(b.Tags) && a.Names.SequenceEqual(b.Names));

        private static PerceptionFrame Reject(string reason) => new PerceptionFrame { Reason = reason };

        // 'allowed' is the host's live, currently observable, pre-authorized and unblocked subset.
        // Recompute it, and the evidence, at preview, confirmation and settlement.
        public PerceptionFrame Sample(string actor, long epoch, long revision, long tick, long sequence,
            Percept[] evidence, ObservedItem[] allowed)
        {
            if (this.actor != actor || this.epoch != epoch) return Reject("scope");
            if (revision < 0 || tick < 0 || revision < this.revision || tick < this.tick || sequence <= this.sequence)
                return Reject("stale");
            // Consume even a malformed new batch. A failed refresh cannot leave a prior preview current.
            current = null;
            if (revision != this.revision) memory.Clear();
            this.revision = revision;
            this.tick = tick;
            this.sequence = sequence;
            for (int i = memory.Count - 1; i >= 0; --i)
                if (tick - memory[i].Tick >= memoryTicks) memory.RemoveAt(i);
            if (allowed == null || allowed.Length > MaxItems || evidence == null || evidence.Length > MaxItems + MaxCues)
                return Reject("invalid_batch");

            var live = new Dictionary<string, ObservedItem>(allowed.Length, StringComparer.Ordinal);
            foreach (var item in allowed)
            {
                if (item == null || live.ContainsKey(item.Id)) return Reject("invalid_live");
                live.Add(item.Id, item);
            }

            var cues = new List<Percept>();
            var seen = new Dictionary<string, Percept>(StringComparer.Ordinal);
            var ordered = new List<string>();
            bool conflict = false;
            int sightCount = 0;
            foreach (var pulse in evidence)
            {
                if (pulse == null) return Reject("invalid_event");
                if (pulse.Item == null)
                {
                    if (cues.Count >= MaxCues) return Reject("invalid_batch");
                    cues.Add(pulse);
                    continue;
                }
                if (++sightCount > MaxItems) return Reject("invalid_batch");
                string id = pulse.Item.Id;
                if (!live.ContainsKey(id)) continue;
                if (seen.TryGetValue(id, out var previous))
                {
                    if (!Same(previous.Item, pulse.Item) || previous.Direction != pulse.Direction) conflict = true;
                    if (pulse.Strength > previous.Strength) seen[id] = pulse;
                }
                else
                {
                    seen.Add(id, pulse);
                    ordered.Add(id);
                }
            }

            var frame = new PerceptionFrame { Actor = actor, Epoch = epoch, Revision = revision,
                Tick = tick, Sequence = sequence, Valid = true, Reason = "no_evidence",
                MemoryCount = memory.Count, Cues = cues.AsReadOnly() };
            current = frame;
            if (conflict)
            {
                frame.Next = "ask";
                frame.Reason = "conflicting_sight";
                return frame;
            }

            var items = new List<ObservedItem>(ordered.Count);
            foreach (string id in ordered)
            {
                var sight = seen[id];
                if (!live.TryGetValue(id, out var item) || !Same(sight.Item, item)) continue;
                items.Add(item);
                if (items.Count == 1)
                {
                    frame.Direction = sight.Direction;
                    frame.Confidence = sight.Strength;
                }
                Remember(sight);
            }
            frame.MemoryCount = memory.Count;
            if (items.Count > 0)
            {
                frame.Items = items.ToArray();
                frame.Next = items.Count == 1 ? "preview" : "ask";
                frame.Reason = items.Count == 1 ? "fresh_sight" : "multiple_visible";
                if (items.Count > 1)
                {
                    frame.Direction = "unknown";
                    frame.Confidence = 0;
                }
            }
            else if (cues.Count != 0) Advise(frame, cues);
            else Recall(frame);
            return frame;
        }

        private void Remember(Percept sight)
        {
            if (capacity == 0) return;
            for (int i = 0; i < memory.Count; ++i)
                if (memory[i].Id == sight.Item.Id) { memory.RemoveAt(i); break; }
            if (memory.Count >= capacity) memory.RemoveAt(0);
            memory.Add(new Trace(sight, tick));
        }

        private void Recall(PerceptionFrame frame)
        {
            // Newer evidence wins an exact tie. Decay uses simulation time, never frame rate.
            for (int i = memory.Count - 1; i >= 0; --i)
            {
                Trace trace = memory[i];
                int age = (int)(tick - trace.Tick);
                int confidence = (trace.Strength * (memoryTicks - age) + memoryTicks - 1) / memoryTicks;
                if (confidence <= frame.Confidence) continue;
                frame.Next = "reobserve";
                frame.Reason = "last_seen";
                frame.Direction = trace.Direction;
                frame.Confidence = confidence;
                frame.Age = age;
            }
        }

        internal static void Advise(PerceptionFrame frame, IReadOnlyList<Percept> cues)
        {
            // Repetition cannot manufacture certainty. Only comparable, localized cues can conflict.
            var best = cues[0];
            foreach (var cue in cues) if (cue.Strength > best.Strength) best = cue;
            string direction = "unknown";
            foreach (var cue in cues)
            {
                if (cue.Direction == "unknown" || best.Strength - cue.Strength > 12) continue;
                if (direction != "unknown" && direction != cue.Direction)
                {
                    frame.Next = "ask";
                    frame.Reason = "conflicting_cues";
                    return;
                }
                direction = cue.Direction;
            }
            frame.Next = best.Kind == "sound" ? "listen" : "reobserve";
            frame.Reason = best.Kind;
            frame.Direction = best.Direction;
            frame.Confidence = best.Strength;
        }
    }
}
