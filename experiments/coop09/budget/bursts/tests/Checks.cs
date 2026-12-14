using System;
using System.Collections.Generic;
using System.Linq;
using LSM.GameAI.Cooperation;

internal static class Checks
{
    private static void Need(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static BurstBudget New(int n, int target, int ceiling, int horizon)
    {
        var b = new BurstBudget(1, n, target, ceiling, horizon);
        for (int a = 1; a <= n; ++a) Need(b.Bind(1, a, 1, 0), "initial context");
        return b;
    }

    private static void None(BurstRequest job) => throw new InvalidOperationException("stale callback");

    private static void Burst(int n, int cap)
    {
        var b = New(n, 8, cap, 6);
        var seen = new HashSet<int>();
        for (int a = 1; a <= n; ++a)
        {
            Need(b.Offer(1, a, 1, 0, 5, 0, 6) == "queued", "admission");
            Need(b.Offer(1, a, 1, 0, 5, 0, 6, 1, a % 3 == 0) == "coalesced", "promotion");
        }
        for (int t = 0; t <= 6; ++t)
        {
            BurstStep s = b.Step(t, j => Need(j.QueuedAt == 0 && j.Expires == 6 && j.Expires > t &&
                seen.Add(j.Actor) && j.Urgent == (j.Actor % 3 == 0), "expired or duplicate"));
            Need(s.Dispatched == s.Planned && s.Units <= cap && s.Overloaded == (s.RequiredUnits > cap), "limit");
            if (t == 0) Need(s.RequiredUnits == (n + 5) / 6, "first prefix");
            Need(b.QueuedCount == b.Count + b.DispatchedCount + b.ExpiredCount + b.CancelledCount, "accounting");
        }
        Need(b.Count == 0 && b.ExpiredCount == Math.Max(0, n - cap * 6) &&
            seen.Count == Math.Min(cap * 6, n), "deadline capacity bound");
    }

    private static void Context()
    {
        var b = New(3, 3, 3, 6);
        Need(b.Stop(1, 2, 2, 3) && !b.Bind(1, 2, 2, 3) && !b.Bind(1, 2, 1, 99), "early stop");
        Need(b.Bind(1, 2, 2, 4) && !b.Stop(1, 2, 2, 3), "late stop");
        Need(b.Offer(1, 2, 1, 0, 1, 900, 906) == "stale", "retired actor");
        Need(b.Offer(1, 2, 2, 4, 1, 0, 7) == "window" && b.Offer(1, 2, 2, 4, 1, 0, 6, 2) == "invalid", "shape");
        b.Offer(1, 2, 2, 4, 1, 0, 6);
        Need(b.Offer(1, 2, 2, 4, 2, 0, 6) == "scope" && b.Count == 0 && !b.Bind(1, 2, 2, 4), "moved actor");
        Need(b.Step(0, None).Status == "drained" && b.Step(0, None).Status == "duplicate", "tick");
        Need(b.Offer(1, 1, 1, 0, 1, 0, 6) == "closed", "late arrival");
        b.Offer(1, 1, 1, 0, 1, 1, 7);
        b.Offer(1, 3, 1, 0, 1, 1, 7);
        BurstStep s = b.Step(1, j =>
        {
            Need(j.Actor == 1 && b.Step(2, None).Status == "busy", "recursive dispatch");
            Need(b.Offer(1, 1, 1, 0, 1, 2, 8) == "busy" && b.Stop(1, 3, 1, 0), "immediate stop");
        });
        Need(s.Dispatched == 1 && s.Pending == 0 && b.CancelledCount == 2, "stop in callback");
        b.Offer(1, 1, 1, 0, 1, 2, 8);
        Need(b.Step(2, _ => b.Reset(2)).Status == "reset" && !b.Reset(1) && !b.Bind(1, 3, 2, 0), "reload");
        b.Bind(2, 1, 1, 0);
        b.Offer(2, 1, 1, 0, 1, 0, 6);
        try { b.Step(0, _ => throw new ApplicationException()); throw new Exception("swallowed callback"); }
        catch (ApplicationException) { }
        Need(b.Step(1, None).Status == "drained", "callback recovery");
    }

    private static void Prefixes()
    {
        var b = New(16, 1, 4, 6);
        for (int a = 1; a <= 8; ++a) b.Offer(1, a, 1, 0, 5, 0, 6);
        Need(b.Step(0, _ => { }).Dispatched == 2, "spread load");
        for (int a = 9; a <= 16; ++a) b.Offer(1, a, 1, 0, 5, 1, 7, 1, true);
        Need(b.Offer(1, 8, 1, 0, 5, 1, 7, 1, true) == "coalesced", "earlier deadline");
        var order = new List<int>();
        BurstStep s = b.Step(1, j =>
        {
            Need(j.QueuedAt == 0 && j.Expires == 6, "duplicate extended deadline");
            order.Add(j.Actor);
        });
        Need(s.RequiredUnits == 3 && order.SequenceEqual(new[] { 8, 3, 4 }), "deadline before urgency");
        s = b.Step(5, _ => { });
        Need(s.RequiredUnits == 6 && s.Overloaded && s.Units == 4, "skip detected");
        Need(b.Step(7, None).Expired == 7, "expired cleanup");
        b = New(7, 1, 7, 6);
        for (int a = 1; a <= 5; ++a) b.Offer(1, a, 1, 0, 1, 0, 6);
        for (int a = 6; a <= 7; ++a) b.Offer(1, a, 1, 0, 1, 5, 11, 1, true);
        s = b.Step(5, j => Need(j.Actor <= 5, "priority jumped deadline"));
        Need(s.RequiredUnits == 5 && s.Dispatched == 5, "tight prefix controls rate");
    }

    public static void Main()
    {
        foreach (int n in new[] { 8, 64, 256, 4096 })
            foreach (int cap in new[] { 8, Math.Max(8, (n + 5) / 6) }) Burst(n, cap);
        Burst(256, 42);
        Prefixes();
        Context();
        Console.WriteLine("BURST_CS_OK");
    }
}
