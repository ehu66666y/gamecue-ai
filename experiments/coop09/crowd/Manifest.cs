using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// Offline parcel-manifest audit. The only effect is a mark on an in-memory revision.
sealed partial class Manifest
{
    const int Workers = 256, Size = 65536, Epoch = 1, Horizon = 4;
    const string Phrase = "audit cobalt";
    static readonly string[] Colors = { "cobalt", "umber", "pearl", "jade", "slate", "ivory", "amber", "ochre" };
    static readonly string[] Actions = { "audit" };
    static readonly string[] Tags = { "parcel" };
    static readonly Dictionary<string, string[]> Verbs = new Dictionary<string, string[]> { ["audit"] = Actions };

    struct Parcel
    {
        public string Id;
        public int Generation, Marked;
    }

    readonly bool reverse;
    readonly ClaimRoom room = new ClaimRoom(Epoch, Workers, Size);
    readonly BurstBudget queue = new BurstBudget(Epoch, Workers, 32, 64, Horizon);
    readonly Parcel[] store = new Parcel[Size];
    readonly byte[] visited = new byte[Size];
    readonly string[] names = new string[Workers + 1];
    readonly int[] revision = new int[Workers + 1], occupant = new int[Workers + 1], seq = new int[Workers + 1];
    readonly ScopedTurn[] shown = new ScopedTurn[Workers + 1];
    readonly PerceptionFrame[] previous = new PerceptionFrame[Workers + 1];
    int tick, hints, changed, replacements, minimum = 9, maximum, droppedPackets;

    Manifest(bool reverse) { this.reverse = reverse; }

    void Check(bool pass, string problem)
    {
        if (!pass) throw new InvalidOperationException($"tick {tick}, reversed={reverse}: {problem}");
    }

    int At(int i, int count) => reverse ? count - 1 - i : i;

    void Advance(int steps = 1)
    {
        tick += steps;
        Check(room.Advance(tick), "invalid host clock");
    }

    void Register(int actor)
    {
        ++occupant[actor];
        revision[actor] = 1;
        seq[actor] = 0;
        Check(room.Register(actor, names[actor], Verbs, ttl: 32) &&
            queue.Bind(Epoch, actor, occupant[actor], 1), "registration");
    }

    // Reuse the *same* public name and seat. Old private state must not transfer.
    void ReplaceWorker(int actor, PerceptionFrame oldView, ScopedTurn oldTurn)
    {
        var former = room.Commands(actor);
        Check(room.Unregister(actor), "seat release");
        Register(actor);
        Check(former.Current == null && former.Ask(Phrase, oldView) == null &&
            former.Sample(names[actor], Epoch, 1, tick, 1, Array.Empty<Percept>(), Array.Empty<ObservedItem>()) == null,
            "detached channel still attached");
        Check(!room.Commands(actor).Ask(Phrase, oldView).CanConfirm && !room.Offer(actor, oldTurn, oldView),
            "replacement inherited approval");
        Check(queue.Offer(Epoch, actor, occupant[actor] - 1, 1, 1, tick, tick + Horizon) == "stale",
            "previous occupant admitted");
        replacements++;
    }

    void Publish(int slot, int generation)
    {
        ref Parcel p = ref store[slot];
        Check(generation > p.Generation && room.Publish(p.Id, generation, true, tick), "publish generation");
        p.Generation = generation;
    }

    ObservedItem Row(int slot)
    {
        Parcel p = store[slot];
        string color = Colors[slot % 8];
        return new ObservedItem(p.Id, p.Generation, color + " parcel", Actions, Tags, new[] { color },
            1 + (slot % 8) + p.Generation * 0.25f, 1);
    }

    PerceptionFrame Capture(int actor, ObservedItem[] allowed, bool sound = false, ObservedItem delayed = null)
    {
        if (reverse) Array.Reverse(allowed);
        int sequence = ++seq[actor];
        var evidence = new Percept[allowed.Length + (sound ? 1 : 0)];
        for (int i = 0; i < allowed.Length; ++i)
            evidence[i] = Percept.Sight(delayed?.Id == allowed[i].Id ? delayed : allowed[i]);
        if (sound) evidence[allowed.Length] = Percept.Sound("right", 40);
        // The sensor's order can also change between two looks at the same parcels.
        if (sequence % 2 == 0) Array.Reverse(evidence);
        var frame = room.Senses(actor).Sample(names[actor], Epoch, revision[actor], tick, sequence, evidence, allowed);
        Check(frame.Valid && frame.Actor == names[actor] && frame.Tick == tick, "invalid sample");
        return frame;
    }

    int Identify(ObservedItem row)
    {
        int slot = int.Parse(row.Id.Substring(4), CultureInfo.InvariantCulture);
        Parcel p = store[slot];
        Check(p.Id == row.Id && row.Generation == p.Generation && row.Label == Colors[slot % 8] + " parcel" &&
            row.Distance == (4 + 4 * (slot % 8) + p.Generation) / 4f, "stale or foreign descriptor");
        return slot;
    }

    // A shared manifest entry plus 2–7 private neighbors. A covered observer only sees neighbors.
    PerceptionFrame Look(int actor, int target, int phase, bool covered = false)
    {
        int side = 2 + (actor + phase) % 6;
        int start = (actor - 1) * 256 + phase * 8;
        var raw = new ObservedItem[side + (covered ? 0 : 1)];
        for (int j = 1; j <= side; ++j) raw[j - 1] = Row(start + j);
        if (!covered) raw[side] = Row(target);
        var frame = Capture(actor, raw, covered);
        // Derive exact membership from returned identities, independently of the sensor array.
        int found = 0;
        ObservedItem[] rows = frame.Items;
        foreach (var row in rows)
        {
            int slot = Identify(row);
            int offset = slot == target ? 0 : slot - start;
            Check(slot == target || (offset > 0 && offset <= side), "another observer's parcel");
            Check((found & (1 << offset)) == 0, "duplicate candidate");
            found |= 1 << offset;
        }
        Check(found == (2 << side) - (covered ? 2 : 1), "hidden or missing parcel");
        minimum = Math.Min(minimum, rows.Length);
        maximum = Math.Max(maximum, rows.Length);
        return frame;
    }

    void QueueAll()
    {
        Advance();
        for (int i = 0; i < Workers; i++)
        {
            int a = At(i, Workers) + 1;
            string Enqueue(bool urgent) =>
                queue.Offer(Epoch, a, occupant[a], revision[a], 1, tick, tick + Horizon, urgent: urgent);
            Check(Enqueue(false) == "queued" && Enqueue(a % 4 == 0) == "coalesced", "coalesce observations");
        }
    }

    void Drain(Action<int> observe)
    {
        var seen = new bool[Workers + 1];
        for (int delay = 0; delay < Horizon; ++delay)
        {
            if (delay > 0) Advance();
            var step = queue.Step(tick, job =>
            {
                int a = job.Actor;
                Check(!seen[a] && job.Epoch == Epoch && job.Generation == occupant[a] &&
                    job.Revision == revision[a] && job.QueuedAt + delay == tick && job.Expires > tick &&
                    job.Urgent == (delay == 0), "late, duplicate or misrouted observation");
                seen[a] = true;
                observe(a);
            });
            Check(step.Dispatched == 64 && step.RequiredUnits == 64 && !step.Overloaded &&
                step.OldestDelay == delay, "unexpected dispatch plan");
        }
        Check(queue.Count == 0, "backlog after deadline");
    }

    void Sweep()
    {
        var delayed = new ObservedItem[Workers];
        for (int a = 0; a < Workers; ++a) delayed[a] = Row(a * 256);
        for (int page = 0; page < 64; page++)
        {
            QueueAll();
            // Change every cell the queued observers are about to see, before the first dispatch.
            for (int a = 0; a < Workers; a++)
                for (int n = 0; n < 4; n++) Publish(a * 256 + page * 4 + n, 2);
            Drain(a =>
            {
                int start = (a - 1) * 256 + page * 4;
                var rows = Capture(a, new[] { Row(start), Row(start + 1), Row(start + 2), Row(start + 3) }).Items;
                Check(rows.Length == 4, "incomplete sweep");
                foreach (var row in rows)
                {
                    int slot = Identify(row);
                    Check(slot / 256 == a - 1 && (slot % 256) / 4 == page && row.Generation == 2 &&
                        visited[slot] == 0, "sweep did not observe the pending change exactly once");
                    visited[slot] = (byte)row.Generation;
                    changed++;
                }
            });
            if (page == 0) CheckOldSightings(delayed);
        }
        Check(changed == Size && Array.TrueForAll(visited, v => v == 2), "coverage gap");
    }

    // A current timestamp cannot repair an old sighting even if that desk just saw its replacement.
    void CheckOldSightings(ObservedItem[] delayed)
    {
        for (int i = 0; i < Workers; ++i)
        {
            int a = At(i, Workers) + 1;
            int slot = (a - 1) * 256;
            var allowed = new[] { Row(slot), Row(slot + 1), Row(slot + 2), Row(slot + 3) };
            var frame = Capture(a, allowed, delayed: delayed[a - 1]);
            var rows = frame.Items;
            Check(delayed[a - 1].Generation == 1 && rows.Length == 3 &&
                Array.TrueForAll(rows, row => Identify(row) != slot) && !room.Commands(a).Ask(Phrase, frame).CanConfirm,
                "a delayed version became actionable");
        }
    }

    void HintsAndBacklog()
    {
        Advance();
        var session = new ClueJournal.Session(1);
        var journals = new ClueJournal[Workers + 1];
        for (int a = 1; a <= Workers; a++)
        {
            journals[a] = new ClueJournal(1, a, 1, session);
            if (a % 2 == 0) continue;
            Look(a, 0, 0);
            Check(journals[a].Observe(tick, 4, ClueJournal.Sight, ClueJournal.East, 1) == 1, "direct evidence");
        }
        Advance();
        for (int a = 2; a <= Workers; a += 2)
        {
            var listener = journals[a];
            Check(listener.HearFrom(journals[a - 1], 1, tick) == 1 &&
                listener.HearFrom(journals[a - 1], 1, tick) == 0 &&
                journals[a - 1].HearFrom(listener, 1, tick) == 0, "duplicate or forwarded rumor");
            var hint = listener.Read(tick)[0];
            var dark = Look(a, 0, 0, true);
            var refused = room.Commands(a).Ask(Phrase, dark);
            Check(hint.Age == 1 && hint.SourceActor == a - 1 && hint.Origin == ClueJournal.Hint &&
                !refused.CanConfirm && refused.TargetId.Length == 0 && !room.Offer(a, refused, dark),
                "a bearing became a target");
            ++hints;
        }

        QueueAll();
        for (int a = 1; a <= 32; ++a)
        {
            room.Interrupt(a);
            Check(queue.Stop(Epoch, a, occupant[a], revision[a]) &&
                !queue.Bind(Epoch, a, occupant[a], revision[a]) &&
                queue.Bind(Epoch, a, occupant[a], ++revision[a]), "reactivated a stopped context");
        }
        // The host ends the entire evidence session on a roster change.
        var next = new ClueJournal.Session(1);
        for (int a = 33; a <= 64; ++a)
        {
            var old = Look(a, 0, 0);
            var preview = room.Commands(a).Ask(Phrase, old);
            Check(preview.CanConfirm, "replacement setup");
            ReplaceWorker(a, old, preview);
            var fresh = new ClueJournal(1, a, 1, next);
            Check(fresh.HearFrom(journals[1], 1, tick) == 0 && fresh.Read(tick).Length == 0,
                "new occupant inherited a hint");
        }
        Advance(2);
        var partial = queue.Step(tick, job =>
        {
            Check(job.Actor > 64 && job.Expires > tick, "revoked observation dispatched");
            Look(job.Actor, 0, 0);
        });
        Check(partial.Overloaded && partial.RequiredUnits == 96 && partial.Dispatched == 64, "missed overload");
        Advance(2);
        var late = queue.Step(tick, _ => throw new InvalidOperationException("expired callback"));
        Check(late.Expired == 128 && late.Pending == 0, "late work survived");
    }

    string Run()
    {
        using (room)
        using (var stream = new MemoryStream())
        using (var log = new BinaryWriter(stream))
        using (var sha = SHA256.Create())
        {
            for (int a = 1; a <= Workers; ++a)
            {
                names[a] = "desk." + a;
                Register(a);
            }
            for (int i = 0; i < Size; i++)
            {
                store[i].Id = "lot." + i;
                Publish(i, 1);
            }
            Sweep();
            log.Write(visited);
            HintsAndBacklog();
            for (int round = 0; round < 6; ++round) Race(round, log);
            Check(queue.QueuedCount == 18176 && queue.CoalescedCount == 18176 && queue.CancelledCount == 64 &&
                queue.DispatchedCount == 17984 && queue.ExpiredCount == 128 && queue.Count == 0, "burst totals");
            Check(minimum == 2 && maximum == 8 && hints == 128 && replacements == 48, "isolation totals");
            log.Flush();
            string hash = BitConverter.ToString(sha.ComputeHash(stream.ToArray())).Replace("-", "").ToLowerInvariant();
            return Summary(hash);
        }
    }

    static void Main()
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        string baseline = new Manifest(false).Run();
        string reversed = new Manifest(true).Run();
        if (baseline != reversed) throw new InvalidOperationException("ordering changed outcomes");
        Console.WriteLine("CROWD_OK " + baseline);
    }
}
