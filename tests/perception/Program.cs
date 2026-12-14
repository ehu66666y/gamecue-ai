using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using LSM.GameAI;

internal static class Program
{
    static readonly ObservedItem[] Empty = Array.Empty<ObservedItem>();
    static readonly Percept[] Quiet = Array.Empty<Percept>();
    static int checks;

    static void Check(bool ok, string message)
    {
        ++checks;
        if (!ok) throw new InvalidOperationException(message);
    }

    static ObservedItem Item(string id = "red", long generation = 1, float distance = 3, string verb = "bring") =>
        new ObservedItem(id, generation, id, new[] { verb }, new[] { "umbrella" }, new[] { id }, distance, 1);

    // Hand-authored harness. The Godot test replays the same ordered pulses with the same expected results.
    static void Walk()
    {
        var p = new Perception("mei", 1, 4, 2);
        var a = Item();
        var b = Item("red", 2);
        var live = new[] { a };
        var next = new[] { b };
        var seen = Percept.Sight(a, 90, "left");
        var trace = new List<string>();
        PerceptionFrame Step(int tick, Percept[] evidence, ObservedItem[] allowed, string expected, int revision = 0)
        {
            var frame = p.Sample("mei", 1, revision, tick, trace.Count, evidence, allowed);
            var row = $"{frame.Next}/{frame.Reason}/{frame.Direction}/{frame.Confidence}/{frame.Age}/{frame.Items.Length}";
            Check(frame.Valid && row == expected, "Step " + trace.Count + " got " + row + " expected " + expected);
            Check(frame.Cues.All(c => c.Item == null), "Signal disclosed an identity");
            trace.Add(row);
            return frame;
        }
        Step(10, new[] { Percept.Sound("right", 20) }, live, "listen/sound/unknown/20/0/0");
        Step(11, new[] { Percept.Sound("left", 65), Percept.Sound("right", 55) }, live, "ask/conflicting_cues/unknown/0/0/0");
        Step(12, new[] { Percept.Proximity("left", 70), Percept.Sound("left", 65) }, live, "reobserve/proximity/left/70/0/0");
        Step(13, new[] { Percept.Sight(a, 69, "front") }, live, "reobserve/glimpse/front/69/0/0");
        var fresh = Step(14, new[] { seen }, live, "preview/fresh_sight/left/90/0/1");
        Step(14, new[] { seen }, Empty, "reobserve/last_seen/left/90/0/0");
        Check(!p.IsCurrent(fresh, "mei", 1, 0, 14, 4), "Same-tick refresh did not supersede the preview");
        Step(15, new[] { seen }, next, "reobserve/last_seen/left/68/1/0");
        Step(16, new[] { Percept.Sound("unknown", 80) }, next, "listen/sound/unknown/80/0/0");
        Step(17, Quiet, next, "reobserve/last_seen/left/23/3/0");
        Step(18, Quiet, next, "abstain/no_evidence/unknown/0/0/0");
        var simultaneous = Step(19, new[] { Percept.Sight(b), Percept.Sound("right", 80) }, next,
            "preview/fresh_sight/unknown/100/0/1");
        var signal = simultaneous.ForSignal();
        Check(signal.Next == "listen" && signal.Direction == "right" && signal.Items.Length == 0,
            "Hearing bound to unrelated visible ID");
        Step(20, new[] { seen, Percept.Sight(b) }, next, "ask/conflicting_sight/unknown/0/0/0");
        Step(21, Quiet, next, "abstain/no_evidence/unknown/0/0/0", 1);
        Console.WriteLine("PERCEPTION_TRACE " + string.Join(" ", trace));
    }

    static void Boundaries()
    {
        var a = Item();
        var live = new[] { a };
        var sight = new[] { Percept.Sight(a) };
        var p = new Perception("mei", 2);
        var f = p.Sample("mei", 2, 5, 90, 1, sight, live);
        Check(f.Valid && p.IsCurrent(f, "mei", 2, 5, 90, 1), "First frame");
        Check(!p.IsCurrent(f, "mei", 2, 5, 91, 1), "Wrong tick accepted");
        Check(!p.Sample("lin", 2, 5, 90, 2, sight, live).Valid, "Cross-actor batch");
        Check(!p.Sample("mei", 1, 5, 90, 2, sight, live).Valid, "Cross-save batch");
        Check(!p.Sample("mei", 2, 4, 91, 2, sight, live).Valid, "Stale revision");
        Check(!p.Sample("mei", 2, 6, 89, 2, sight, live).Valid, "Rewound clock");
        Check(!p.Sample("mei", 2, 5, 91, 1, sight, live).Valid, "Replayed sequence");
        Check(p.IsCurrent(f, "mei", 2, 5, 90, 1), "Late or foreign evidence poisoned current frame");
        f.Items[0] = null;
        Check(f.Items[0] == a, "Mutable output array affected retained state");
        Check(!p.Sample("mei", 2, 5, 90, 2, sight, new[] { a, a }).Valid &&
            !p.IsCurrent(f, "mei", 2, 5, 90, 1), "Invalid refresh kept old frame current");
        Check(!p.Sample("mei", 2, 5, 90, 2, sight, live).Valid, "Malformed sequence replay");
        Check(!p.Reset(2) && !p.Reset(1) && p.Reset(3), "Epoch reset");
        Check(p.Sample("mei", 3, 0, 0, 0, Quiet, live).Next == "abstain", "Save carried a memory");
        Check(!p.Sample("mei", 2, 9, 100, 10, sight, live).Valid, "Old save still valid");

        Check(!p.Sample("mei", 3, 0, 1, 1, new Percept[] { null }, live).Valid, "Null pulse");
        Check(!p.Sample("mei", 3, 0, 1, 2, Quiet, new ObservedItem[129]).Valid, "Excessive live list");
        Check(!p.Sample("mei", 3, 0, 1, 3, Enumerable.Repeat(sight[0], 129).ToArray(), live).Valid, "Excessive sights");
        var noise = Enumerable.Repeat(Percept.Sound("left", 20), 32).ToArray();
        var faint = p.Sample("mei", 3, 0, 1, 4, noise, live);
        Check(faint.Confidence == 20 && faint.Direction == "unknown" && faint.Items.Length == 0, "Noise amplification");
        Check(!p.Sample("mei", 3, 0, 1, 5, noise.Concat(new[] { noise[0] }).ToArray(), live).Valid, "Excessive cues");
        Check(p.Sample("mei", 3, 0, 1, 6, sight, new[] { Item(distance: 4) }).Items.Length == 0, "Moved target");
        Check(p.Sample("mei", 3, 0, 1, 7, sight, new[] { Item(verb: "visit") }).Items.Length == 0, "Changed capability");
        Check(p.Sample("mei", 3, 0, 1, 8, sight, new[] { Item("blue") }).Items.Length == 0, "Substituted different object");
        Check(p.Sample("mei", 3, 0, 1, 9, Quiet, live).Next == "abstain", "Denied sight entered memory");
        var same = p.Sample("mei", 3, 0, 1, 10, new[] { Percept.Sight(Item(), 71), Percept.Sight(Item(), 81) }, live);
        Check(same.Items.Length == 1 && same.Confidence == 81 && same.MemoryCount == 1, "Duplicate sight");
        Check(p.Sample("mei", 3, 0, 1, 11, new[] { Percept.Sight(a, 80, "left"), Percept.Sight(a, 80, "right") }, live)
            .Items.Length == 0, "Conflicting directions");
        Check(p.Sample("mei", 3, 0, long.MaxValue, long.MaxValue, Quiet, Empty).Next == "abstain", "Age overflow");
        bool invalid = false;
        try { _ = new Perception("mei", 0); } catch (ArgumentOutOfRangeException) { invalid = true; }
        Check(invalid, "Nonpositive epoch");
        invalid = false;
        try { Percept.Sound("vault.key", 80); } catch (ArgumentException) { invalid = true; }
        Check(invalid, "Arbitrary signal text");
    }

    static void Geometry()
    {
        var cone = new PerceptionCone(100, 120, 100, 10);
        var item = Item();
        Check(cone.See(item, 30, -40, true, false).Item.Distance == 50, "Distance");
        Check(cone.See(item, 30, -40, true, false).Direction == "left", "Heading");
        Check(cone.See(item, 80, 0, true, false).Item == null, "Distant identity disclosed");
        Check(cone.See(item, 10, 0, true, true) == null, "Occluded");
        Check(cone.See(item, 10, 0, false, false) == null, "Permission denied");
        Check(!cone.CanSee(-1, 0, false) && !cone.CanSee(101, 0, false), "Behind actor or too far");
        Check(!cone.CanSee(2, 0, false, 8), "Outside vertical field");
        Check(!cone.CanSee(float.NaN, 0, false), "NaN");
        Check(cone.CanSee(0, 0, false), "Coincident point");
        var wall = cone.Hear(20, 0, true);
        Check(wall.Direction == "unknown" && wall.Strength == 40 && wall.Item == null, "Occluded sound");
        Check(cone.Hear(100, 0, false) == null && cone.Nearby(10, 0) == null, "Range edge");
        Check(cone.Nearby(0, -2).Direction == "left" && cone.Nearby(0, -2).Item == null, "Near pulse");
        Check(cone.Nearby(0, -2, occluded: true).Direction == "unknown", "Blocked near pulse");
        var p = new Perception("mei", 1, 12, 1);
        var blue = Item("blue");
        var both = p.Sample("mei", 1, 0, 1, 1, new[] { Percept.Sight(item, 100, "left"), Percept.Sight(blue, 72, "right") },
            new[] { blue, item });
        Check(both.Next == "ask" && both.Items.Length == 2 && both.Items[0].Id == "red" && both.MemoryCount == 1,
            "Candidate order or memory cap");
        Check(p.Sample("mei", 1, 0, 2, 2, Quiet, Empty).Direction == "right", "Oldest memory not evicted");
        var forgetful = new Perception("mei", 1, 12, 0);
        forgetful.Sample("mei", 1, 0, 0, 0, new[] { Percept.Sight(item) }, new[] { item });
        Check(forgetful.Sample("mei", 1, 0, 1, 1, Quiet, Empty).Next == "abstain", "Disabled memory");
    }

    static void Turns()
    {
        var p = new Perception("mei", 1);
        var a = Item();
        var b = Item("blue");
        var live = new[] { a, b };
        var pulses = new[] { Percept.Sight(a), Percept.Sight(b) };
        var turns = new ScopedTurns(new InteractionSession(1), TurnPolicy.Grounded);
        int effects = 0;
        for (int i = 0; i < 3; ++i)
        {
            long tick = 3 * i;
            var frame = p.Sample("mei", 1, i, tick, tick, pulses, live);
            var context = new TurnContext("mei", i, frame.Items);
            turns.Begin(context, tick, "bring", frame.Items.Select(x => x.Id).ToArray());
            var ticket = turns.Ask("bring the red umbrella", context, tick);
            Check(ticket.CanConfirm && ticket.TargetId == "red", "Grounded preview from visible items");
            var confirm = p.Sample("mei", 1, i, tick + 1, tick + 1, pulses, i == 0 ? new[] { b } : live);
            var ok = turns.Confirm(ticket, new TurnContext("mei", i, confirm.Items), tick + 1, _ => "");
            Check(ok == (i != 0), "Live recheck at confirmation");
            if (!ok) continue;
            var settle = p.Sample("mei", 1, i, tick + 2, tick + 2, pulses, i == 1 ? new[] { Item("red", 2), b } : live);
            bool verified = turns.Settle(ticket, new TurnContext("mei", i, settle.Items), tick + 2,
                _ => "", _ => { ++effects; return true; });
            Check(verified == (i == 2), "Live recheck at settlement");
        }
        Check(effects == 1, "Only the explicitly confirmed and still-visible target can succeed");
    }

    static void Budget()
    {
        var p = new Perception("mei", 1, 12, 32);
        var live = Enumerable.Range(0, 128).Select(i => Item("item" + i)).ToArray();
        var evidence = live.Select(x => Percept.Sight(x)).Concat(Enumerable.Repeat(Percept.Sound(), 32)).ToArray();
        var us = new double[500];
        PerceptionFrame frame = null;
        for (int i = 0; i < us.Length + 50; ++i)
        {
            long start = Stopwatch.GetTimestamp();
            frame = p.Sample("mei", 1, 0, i, i, evidence, live);
            if (i >= 50) us[i - 50] = (Stopwatch.GetTimestamp() - start) * 1000000.0 / Stopwatch.Frequency;
        }
        Check(frame.Valid && frame.Items.Length == 128 && frame.MemoryCount == 32 && frame.Cues.Count == 32, "Maximal batch");
        Array.Sort(us);
        Console.WriteLine("PERCEPTION_BUDGET 128 sights + 32 cues, 500 samples, P95 " + us[474].ToString("F1") + " us");
    }

    static void Main()
    {
        Walk();
        Boundaries();
        Geometry();
        Turns();
        Budget();
        Console.WriteLine("PERCEPTION_OK " + checks);
    }
}
