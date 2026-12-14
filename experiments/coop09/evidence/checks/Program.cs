using System;
using System.Buffers.Binary;
using System.Linq;
using J = LSM.GameAI.Cooperation.ClueJournal;

internal static class Program
{
    private static J Actor(int actor, J.Session room) => new J(42, actor, 7, room);
    private static J Fresh() => Actor(2, new J.Session(17));

    private static void Check(bool result, string name)
    {
        if (!result) throw new InvalidOperationException(name);
    }

    private static uint Fold(ReadOnlySpan<byte> data, uint hash = 2166136261u)
    {
        foreach (byte value in data) hash = unchecked((hash ^ value) * 16777619u);
        return hash;
    }

    private static void Scope()
    {
        var room = new J.Session(17);
        var a = Actor(1, room);
        var b = Actor(2, room);
        foreach (J bad in new[] { new J(0, 1, 7, room), new J(42, 1, -1, room), Actor(0, room),
            Actor(257, room), Actor(1, null), Actor(1, new J.Session(0)) })
        {
            Check(!bad.Valid && bad.Observe(1, 2, J.Sight, J.East) == 0 && bad.Save(1).Length == 0, "scope");
        }
        Check(a.Observe(-1, 1, J.Sight, J.North) == 0 && a.Observe(0, 0, J.Sight, J.East) == 0 &&
            a.Observe(0, 3601, J.Sight, J.South) == 0 && a.Observe(int.MaxValue, 1, J.Sight, J.West) == 0 &&
            a.Observe(0, 1, J.Hint, J.East) == 0 && a.Observe(0, 1, 0, J.East) == 0 &&
            a.Observe(0, 1, J.Sight, 0) == 0 && a.Observe(0, 1, J.Sight, 5) == 0 &&
            a.Observe(0, 1, J.Sound, J.North, -1) == 0 && a.Observe(0, 1, J.Sound, J.North, 16) == 0,
            "invalid observation");
        Check(a.Observe(10, 4, J.Sight, J.South, 11) == 1 && b.Read(9).Length == 0, "private sight");
        foreach (J peer in new[] { a, Actor(1, room), new J(43, 2, 7, room), new J(42, 2, 8, room),
            Actor(2, new J.Session(18)), Fresh() })
            Check(peer.HearFrom(a, 1, 10) == 0, "foreign live peer");
        Check(b.HearFrom(null, 1, 9) == 0 && b.HearFrom(a, 1, 9) == 0 &&
            b.Observe(9, 7, J.Sound, J.West) == 1 && a.HearFrom(b, 1, 10) == 0, "sound and future");
        Check(b.HearFrom(a, 1, 11) == 2 && b.HearFrom(a, 1, 12) == 0, "only once");
        var c = Actor(3, room);
        Check(c.HearFrom(b, 2, 12) == 0 && c.Read(12).Length == 0, "no second hop");
        var rows = b.Read(13);
        var clue = rows[1];
        Check(rows.Length == 2 && rows[0].Origin == J.Sound && rows[0].Category == 0 &&
            clue.Sequence == 2 && clue.Origin == J.Hint && clue.Direction == J.South && clue.Category == 11 &&
            clue.SourceActor == 1 && clue.SourceSequence == 1 && clue.ObservedTick == 10 &&
            clue.ReceivedTick == 11 && clue.ExpiresTick == 14 && clue.Age == 3, "provenance and age");
        rows[1] = default;
        Check(b.Read(13)[1].Category == 11 && b.Read(14).Length == 1 && b.Read(13).Length == 0 &&
            b.Save(13).Length == 0 && b.Observe(13, 5, J.Sound, J.East) == 0, "copies and rollback");
        Check(c.HearFrom(a, 1, 14) == 0 && c.HearFrom(a, 1, 13) == 0, "no revival");
    }

    private static void Eviction()
    {
        var room = new J.Session(17);
        var a = Actor(1, room);
        var b = Actor(2, room);
        for (int i = 0; i < 3; i++) a.Observe(0, 100, J.Sight, J.North);
        Check(b.HearFrom(a, 2, 0) == 1 && b.HearFrom(a, 1, 0) == 0, "out of order");
        for (int i = 0; i < J.Capacity; i++) b.Observe(1, 2, J.Sound, J.West);
        Check(b.Read(1).Length == J.Capacity && b.Read(1)[0].Sequence == 2 &&
            b.HearFrom(a, 2, 1) == 0 && b.Read(3).Length == 0, "evicted hint");
        byte[] left = a.Save(3), right = b.Save(3);
        room = new J.Session(17);
        var source = Actor(1, room);
        var listener = Actor(2, room);
        Check(source.Restore(left, 4) && listener.Restore(right, 4) && listener.HearFrom(a, 3, 4) == 0 &&
            listener.HearFrom(source, 2, 4) == 0 && listener.HearFrom(source, 1, 4) == 0 &&
            listener.HearFrom(source, 3, 4) == 18, "old session and loaded high water");
        for (int i = 0; i < J.Capacity; i++) source.Observe(4, 100, J.Sight, J.East);
        Check(Actor(3, room).HearFrom(source, 3, 4) == 0, "evicted sight");
    }

    // Live sequences 1, 2, 5, 6. A newer, short-lived hint from actor 1 has already expired.
    private static J Fixture()
    {
        var room = new J.Session(17);
        var a = Actor(1, room);
        var b = Actor(2, room);
        var c = Actor(3, room);
        a.Observe(3, 30, J.Sight, J.North, 5);
        b.Observe(4, 20, J.Sound, J.West);
        c.Observe(4, 17, J.Sight, J.East, 15);
        b.HearFrom(a, 1, 5);
        b.Observe(6, 1, J.Sight, J.South);
        a.Observe(6, 2, J.Sight, J.East, 7);
        b.HearFrom(a, 2, 6);
        b.HearFrom(c, 1, 8);
        b.Observe(9, 50, J.Sight, J.South, 2);
        return b;
    }

    private static void Replay(J uninterrupted, byte[] save)
    {
        var loaded = Fresh();
        Check(loaded.Restore(save, 9) && save.SequenceEqual(loaded.Save(9)), "canonical replay");
        var rows = loaded.Read(9);
        Check(rows.Length == 4 && rows[1].Age == 6 && rows[2].Sequence == 5 &&
            rows[2].SourceActor == 3 && rows[2].Age == 5, "restored age and holes");
        for (int tick = 10; tick <= 26; tick++)
        {
            int expected = uninterrupted.Observe(tick, 50, J.Sound, J.South);
            Check(loaded.Observe(tick, 50, J.Sound, J.South) == expected &&
                loaded.Save(tick).SequenceEqual(uninterrupted.Save(tick)), "same eviction after replay");
        }
        var late = Fresh();
        Check(late.Restore(save, 33) && late.Read(33).Length == 1 && late.Read(33)[0].Age == 24 &&
            late.Read(59).Length == 0, "aged through load");
    }

    // Recompute the checksum to exercise semantic validation independently.
    private static byte[] Change(byte[] data, int offset, int value)
    {
        var copy = (byte[])data.Clone();
        BinaryPrimitives.WriteInt32LittleEndian(copy.AsSpan(offset), value);
        int end = copy.Length - 4;
        BinaryPrimitives.WriteUInt32LittleEndian(copy.AsSpan(end), Fold(copy.AsSpan(0, end)));
        return copy;
    }

    private static void RejectBadSaves(byte[] save)
    {
        var room = new J.Session(17);
        foreach (J foreign in new[] { new J(43, 2, 7, room), Actor(3, room), new J(42, 2, 8, room),
            Actor(2, new J.Session(19)) }) Check(!foreign.Restore(save, 9), "foreign save");
        var probe = Fresh();
        Check(!probe.Restore(null, 9) && !probe.Restore(save, 8) &&
            !probe.Restore(new byte[J.MaxSavedBytes + 1], 9), "bounds");
        for (int i = 0; i < save.Length; i++)
        {
            Check(!probe.Restore(save.AsSpan(0, i).ToArray(), 9), "truncation");
            for (int bit = 1; bit <= 128; bit <<= 1)
            {
                var copy = (byte[])save.Clone();
                copy[i] ^= (byte)bit;
                Check(!probe.Restore(copy, 9), "bit flip");
            }
        }
        foreach ((int offset, int value) in new (int, int)[] {
            (0, 0), (4, 2), (24, -1), (28, 4), (32, 256), (36, int.MaxValue),
            (40, 2), (44, 0), (48, 1), (52, 2), (56, 0), (60, 3), (64, 2),
            (68, J.Hint), (72, 0), (76, 16), (80, -1), (84, 5), (88, 9),
            (92, 1), (96, 2), (100, 3), (104, J.Sight), (108, 5), (112, -1),
            (116, 6), (120, 3), (124, int.MaxValue), (128, 6), (132, 1),
            (140, 0), (156, 10), (168, 257), (176, 4), (188, int.MinValue) })
            Check(!probe.Restore(Change(save, offset, value), 9), "invalid field at " + offset);
        var trailing = new byte[save.Length + 4];
        save.CopyTo(trailing, 0);
        Check(!probe.Restore(Change(trailing, 4, 1), 9), "trailing word");
        Check(probe.Restore(save, 9) && !probe.Restore(save, 10) &&
            probe.Save(9).SequenceEqual(save), "atomic, single-use restore");
    }

    private static void Boundaries()
    {
        int tick = int.MaxValue - J.MaxTtl;
        var room = new J.Session(int.MaxValue);
        var b = new J(int.MaxValue, 256, int.MaxValue, room);
        for (int i = 1; i <= 255; i++)
        {
            var a = new J(int.MaxValue, i, int.MaxValue, room);
            int seq = a.Observe(tick, J.MaxTtl, J.Sight, J.East, 15);
            Check(b.HearFrom(a, seq, tick) == i, "all senders");
        }
        byte[] data = b.Save(tick);
        var loaded = new J(int.MaxValue, 256, int.MaxValue, new J.Session(int.MaxValue));
        Check(data.Length == J.MaxSavedBytes && data.Length == 2660 && loaded.Restore(data, tick) &&
            loaded.Read(int.MaxValue - 1)[0].Age == 3599 && loaded.Read(int.MaxValue).Length == 0,
            "maximum save and clock");
        var last = Fresh();
        Check(last.Restore(Change(Fresh().Save(1), 28, int.MaxValue - 1), 1) &&
            last.Observe(1, 1, J.Sight, J.West) == int.MaxValue &&
            last.Observe(1, 1, J.Sound, J.East) == 0 && last.Read(1)[0].Sequence == int.MaxValue,
            "sequence never wraps");
    }

    private static J[] Group()
    {
        var room = new J.Session(17);
        return Enumerable.Range(1, 8).Select(i => Actor(i, room)).ToArray();
    }

    private static uint Trace(bool reload)
    {
        var actors = Group();
        uint hash = 2166136261u;
        int deliveries = 0;
        for (int t = 0; t < 192; t++)
        {
            for (int i = 0; i < 8; i++)
            {
                int kind = (t + 3 * i) % 5 == 0 ? J.Sound : J.Sight;
                int seq = actors[i].Observe(t, 1 + (t * 7 + i * 5) % 29, kind, 1 + (i + t) % 4, (3 * t + i) % 16);
                J receiver = actors[(i + 1 + t % 7) % 8];
                bool delivered = receiver.HearFrom(actors[i], seq, t) > 0;
                Check(delivered == (kind == J.Sight) && receiver.HearFrom(actors[i], seq, t) == 0, "delivery");
                if (delivered) deliveries++;
            }
            if (t % 9 != 0 && t != 191) continue;
            var next = reload ? Group() : actors;
            for (int i = 0; i < 8; i++)
            {
                byte[] bytes = actors[i].Save(t);
                hash = Fold(bytes, hash);
                if (reload) Check(next[i].Restore(bytes, t) && bytes.SequenceEqual(next[i].Save(t)), "checkpoint");
            }
            actors = next;
        }
        Check(deliveries == 1229, "delivery count");
        return hash;
    }

    private static void Main(string[] args)
    {
        Scope();
        Eviction();
        var b = Fixture();
        byte[] save = b.Save(9);
        Check(save.Length == 204 && Fold(save) == 2954588311u, "fixture");
        Check(args.Length == 0 || (args.Length == 1 && args[0].Length == save.Length * 2), "peer hex");
        byte[] peer = args.Length == 0 ? save : Convert.FromHexString(args[0]);
        Check(peer.SequenceEqual(save), "different peer bytes");
        Replay(b, peer);
        RejectBadSaves(save);
        Boundaries();
        uint trace = Trace(false);
        Check(trace == 3322346320u && Trace(true) == trace, "divergent replay");
        Console.WriteLine("CLUE_SAVE " + Convert.ToHexString(save).ToLowerInvariant());
        Console.WriteLine("CLUE_TRACE " + trace);
        Console.WriteLine("CLUE_OK");
    }
}
