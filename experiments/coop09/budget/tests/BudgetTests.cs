using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using LSM.GameAI.Cooperation;

internal static class BudgetTests
{
    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    private static void None(ObservationRequest job) => throw new InvalidOperationException("unexpected observation");

    private static void Context()
    {
        foreach (int size in new[] { 0, 4097 })
        {
            try { new ObservationBudget(1, 1, size, 1); throw new Exception("invalid capacity"); }
            catch (ArgumentOutOfRangeException) { }
        }
        var b = new ObservationBudget(7, 2, 3, 2);
        Require(!b.Bind(7, 0, 1, 0) && !b.Bind(7, 3, 1, 0), "actor bounds");
        Require(b.Stop(7, 1, 2, 4) && !b.Bind(7, 1, 2, 4) && !b.Bind(7, 1, 1, 99), "early stop");
        Require(b.Bind(7, 1, 2, 5) && b.Bind(7, 2, 1, 0), "advance");
        Require(b.Offer(7, 1, 2, 6, 1, 999, 1000) == "stale", "unbound revision must not advance time");
        Require(b.Offer(7, 1, 2, 5, 1, 0, 20) == "queued" &&
            b.Offer(7, 2, 1, 0, 1, 0, 20) == "queued" &&
            b.Offer(7, 1, 2, 5, 2, 0, 20) == "queued", "distinct actors and scopes");
        Require(b.Bind(7, 1, 2, 5) && b.Count == 3, "idempotent bind");
        Require(b.Bind(7, 1, 3, 0) && b.CancelledCount == 2 && b.Count == 1, "replace all scopes");
        Require(!b.Stop(7, 1, 2, 88) && b.Offer(7, 1, 2, 5, 3, 0, 20) == "stale", "retired generation");
        Require(b.Step(1, j => Require(j.Actor == 2, "cross-actor cancellation")).Dispatched == 1, "survivor");
        Require(b.Step(1, None).Status == "duplicate" && b.Step(0, None).Status == "stale", "time reversal");
        Require(!b.Reset(6) && b.Reset(8) && !b.Reset(8), "monotone epochs");
        Require(!b.Bind(7, 1, 4, 1) && b.Offer(8, 1, 3, 0, 0, 0, 1) == "stale", "reload isolation");
        Require(b.Step(0, None).Status == "drained", "new world clock");
    }

    private static void Fairness()
    {
        var b = new ObservationBudget(1, 2, 8, 3);
        b.Bind(1, 1, 1, 0);
        b.Bind(1, 2, 1, 0);
        var order = new List<int>();
        for (int t = 0; t < 4; ++t)
        {
            Require(b.Offer(1, 1, 1, 0, 0, t, t + 8, 3) == (t == 0 ? "queued" : "coalesced"), "routine");
            b.Offer(1, 2, 1, 0, t, t, 20, 1, true);
            ObservationStep s = b.Step(t, job =>
            {
                order.Add(job.Actor);
                if (job.Actor == 1) Require(job.QueuedAt == 0 && job.Expires == 8, "duplicate extended freshness");
            });
            Require(s.Dispatched == 1 && s.Status == "budget" && s.Pending == 1, "head reservation");
            Require(s.Units == (t == 3 ? 3 : 1) && s.OldestDelay == (t == 3 ? 3 : 0), "wait and cost");
        }
        Require(order.SequenceEqual(new[] { 2, 2, 2, 1 }), "priority starvation");
        Require(b.Stop(1, 2, 1, 0) && b.Count == 0, "synchronous stop");
        b.Offer(1, 1, 1, 0, 1, 4, 11);
        b.Offer(1, 1, 1, 0, 1, 5, 9, 3, true);
        b.Offer(1, 1, 1, 0, 1, 6, 20);
        Require(b.Step(7, j => Require(j.Urgent && j.Cost == 3 && j.Expires == 9 && j.QueuedAt == 4,
            "conservative merge")).Units == 3, "promotion");

        // Isolate queue fairness from admission pressure. Every routine peer remains valid.
        b = new ObservationBudget(1, 257, 257, 1);
        for (int a = 1; a <= 257; ++a)
        {
            b.Bind(1, a, 1, 0);
            if (a <= 256) Require(b.Offer(1, a, 1, 0, 0, 0, 2048) == "queued", "routine admission");
        }
        for (int t = 0; t < 1024; ++t)
        {
            b.Offer(1, 257, 1, 0, 0, t, 2048, 1, true);
            int expectedActor = t % 4 == 3 ? 1 + t / 4 : 257;
            ObservationStep s = b.Step(t, j => Require(j.Actor == expectedActor, "persistent urgent stream"));
            Require(s.Dispatched == 1 && (expectedActor == 257 || s.OldestDelay == t), "routine delay");
        }
        Require(b.Count == 1 && b.ExpiredCount == 0 && b.FullCount == 0, "continuous pressure");
    }

    private static void Pressure()
    {
        var b = new ObservationBudget(1, 1, 3, 2);
        b.Bind(1, 1, 1, 0);
        for (int i = 0; i < 3; ++i) b.Offer(1, 1, 1, 0, i, 0, 90);
        b.Offer(1, 1, 1, 0, 2, 0, 2);
        Require(b.Offer(1, 1, 1, 0, 3, 1, 90, 2, true) == "full" && b.FullCount == 1, "no eviction");
        Require(b.Offer(1, 1, 1, 0, 3, 2, 90) == "queued" && b.ExpiredCount == 1, "buried expiry");
        Require(b.Offer(1, 1, 1, 0, 1, 2, 90, 3) == "too_costly" && b.CancelledCount == 1, "underpricing");
        var order = new List<int>();
        Require(b.Step(2, j => order.Add(j.Scope)).Units == 2 && order.SequenceEqual(new[] { 0, 3 }), "FIFO");

        b = new ObservationBudget(1, 1, 4096, 3);
        b.Bind(1, 1, 1, 0);
        for (int i = 0; i < 4096; ++i) b.Offer(1, 1, 1, 0, i, 0, 1);
        ObservationStep s = b.Step(1, None);
        Require(s.Status == "budget" && s.Expired == 3 && s.Pending == 4093 && s.Units == 0, "expiry burst");
        Require(b.Stop(1, 1, 1, 0) && b.Count == 0 && b.CancelledCount == 4093, "unbudgeted stop");
        b = new ObservationBudget(1, 4096, 4096, 4096);
        for (int i = 1; i <= 4096; ++i)
        {
            b.Bind(1, i, long.MaxValue, long.MaxValue);
            b.Offer(1, i, long.MaxValue, long.MaxValue, int.MaxValue, long.MaxValue - 1, long.MaxValue);
        }
        Require(b.Step(long.MaxValue - 1, j => Require(j.Scope == int.MaxValue, "key")).Dispatched == 4096,
            "maximum configuration");
    }

    private static void Interrupts()
    {
        var b = new ObservationBudget(1, 3, 4, 4);
        for (int actor = 1; actor <= 3; ++actor)
        {
            b.Bind(1, actor, 1, 0);
            b.Offer(1, actor, 1, 0, 0, 0, 9);
        }
        ObservationStep s = b.Step(1, j =>
        {
            Require(j.Actor == 1 && b.Step(2, None).Status == "busy", "recursive step");
            Require(b.Offer(1, 1, 1, 0, 0, 1, 9) == "busy", "recursive offer");
            Require(b.Stop(1, 2, 1, 0) && b.Bind(1, 3, 1, 1) && b.Count == 0, "live invalidation");
        });
        Require(s.Dispatched == 1 && s.Pending == 0 && b.CancelledCount == 2, "staged stale callbacks");
        for (int i = 0; i < 2; ++i) b.Offer(1, 1, 1, 0, i, 2, 9);
        s = b.Step(2, _ => b.Reset(2));
        Require(s.Status == "reset" && s.Dispatched == 1 && b.CancelledCount == 3, "inline reload");
        b.Bind(2, 1, 1, 0);
        for (int i = 0; i < 3; ++i) b.Offer(2, 1, 1, 0, i, 0, 9);
        s = b.Step(0, _ => Thread.Sleep(1), 1);
        Require(s.Status == "elapsed" && s.Dispatched == 1 && s.Pending == 2, "soft clock");
        try { b.Step(1, _ => throw new ApplicationException()); throw new Exception("callback swallowed"); }
        catch (ApplicationException) { }
        Require(b.Step(2, j => Require(j.Scope == 2, "re-entered failed job")).Dispatched == 1, "throw cleanup");
    }

    private static void Locality()
    {
        // A move dirties the union of the old and new neighborhoods. Keep a tie intact.
        var b = new ObservationBudget(1, 3, 3, 1);
        int[] cells = { 0, 0, 3, 20 };
        for (int actor = 1; actor <= 3; ++actor)
        {
            b.Bind(1, actor, 1, 0);
            foreach (int dirty in new[] { 1, 2 })
                if (ObservationBudget.Interested(cells[actor], 0, 1, dirty, 0))
                    b.Offer(1, actor, 1, 0, 0, 10, 20);
        }
        Require(b.Count == 2 && ObservationBudget.Interested(0, 0, -1, 999, 999) &&
            !ObservationBudget.Interested(int.MinValue, 0, int.MaxValue, int.MaxValue, 0), "dirty neighborhoods");
        Require(b.Step(10, j => Require(j.Actor == 1, "old neighborhood")).Pending == 1, "split observations");
        Require(b.Step(11, j => Require(j.Actor == 2, "new neighborhood")).OldestDelay == 1, "new neighborhood");
    }

    public static void Main(string[] args)
    {
        Context();
        Fairness();
        Pressure();
        Interrupts();
        Locality();
        using var trace = new StreamWriter(args[0], false, new UTF8Encoding(false)) { NewLine = "\n" };
        new Comparison(trace).Run();
    }

    // Independent reference: a flat list scanned for every decision. Test deadlines for
    // different actor/scope pairs are unique so no allocator policy enters the reference.
    private sealed class Comparison
    {
        private sealed class Item
        {
            internal int Actor, Scope, Cost;
            internal long Start, End;
            internal bool Urgent;
        }

        private const int Actors = 16, Capacity = 19, Units = 6;
        private readonly ObservationBudget subject = new ObservationBudget(10, Actors, Capacity, Units);
        private readonly List<Item> rows = new List<Item>();
        private readonly long[] generation = new long[Actors + 1], revision = new long[Actors + 1];
        private readonly bool[] live = new bool[Actors + 1];
        private readonly TextWriter trace;
        private long epoch = 10, seed = 20261214, last = -1;
        private int burst, queued, merged, rejected, full, expired, cancelled, sent, operations;

        internal Comparison(TextWriter trace) => this.trace = trace;

        private int Pick(int size)
        {
            seed = (seed * 1103515245 + 12345) & 0x7fffffff;
            return (int)((seed >> 8) % size);
        }

        private void Check(string operation, string expected, string actual)
        {
            ++operations;
            expected += $"|{epoch}/{rows.Count}/{queued}/{merged}/{rejected}/{full}/{expired}/{cancelled}/{sent}";
            actual += $"|{subject.Epoch}/{subject.Count}/{subject.QueuedCount}/{subject.CoalescedCount}" +
                $"/{subject.RejectedCount}/{subject.FullCount}/{subject.ExpiredCount}/{subject.CancelledCount}/{subject.DispatchedCount}";
            Require(queued == rows.Count + expired + cancelled + sent && rows.Count <= Capacity, "conservation");
            Require(actual == expected, $"operation {operations} {operation}: {actual} vs {expected}");
            trace.WriteLine(operation + " " + expected);
        }

        private void ContextChange(int actor, long g, long r, bool bind)
        {
            bool newer = g > generation[actor] || (g == generation[actor] && r > revision[actor]);
            bool same = g == generation[actor] && r == revision[actor];
            bool ok = newer || (same && (!bind || live[actor]));
            if (ok)
            {
                if (newer || !bind) cancelled += rows.RemoveAll(i => i.Actor == actor);
                generation[actor] = g;
                revision[actor] = r;
                live[actor] = bind;
            }
            bool actual = bind ? subject.Bind(epoch, actor, g, r) : subject.Stop(epoch, actor, g, r);
            Check($"{(bind ? "b" : "x")} {epoch} {actor} {g} {r}", ok ? "1" : "0", actual ? "1" : "0");
        }

        private void Offer(int actor, int scope, long now, long end, int cost, bool urgent)
        {
            long g = generation[actor], r = revision[actor];
            Item old = rows.Find(i => i.Actor == actor && i.Scope == scope);
            string expected;
            if (!live[actor]) expected = "stale";
            else if (end <= now) expected = "expired";
            else
            {
                if (old != null && old.End <= now) { rows.Remove(old); ++expired; old = null; }
                if (cost > Units)
                {
                    if (old != null) { rows.Remove(old); ++cancelled; }
                    expected = "too_costly";
                }
                else if (old != null)
                {
                    old.Cost = Math.Max(old.Cost, cost);
                    old.End = Math.Min(old.End, end);
                    if (urgent && !old.Urgent) { old.Urgent = true; rows.Remove(old); rows.Add(old); }
                    ++merged;
                    expected = "coalesced";
                }
                else
                {
                    if (rows.Count == Capacity && rows.Min(i => i.End) <= now)
                    {
                        rows.Remove(rows.OrderBy(i => i.End).First());
                        ++expired;
                    }
                    if (rows.Count == Capacity) { expected = "full"; ++full; }
                    else
                    {
                        rows.Add(new Item { Actor = actor, Scope = scope, Start = now, End = end, Cost = cost, Urgent = urgent });
                        ++queued;
                        expected = "queued";
                    }
                }
            }
            if (expected != "queued" && expected != "coalesced") ++rejected;
            Check($"o {epoch} {actor} {g} {r} {scope} {now} {end} {cost} {(urgent ? 1 : 0)}", expected,
                subject.Offer(epoch, actor, g, r, scope, now, end, cost, urgent));
        }

        private void Step(long now)
        {
            string jobs = "", observed = "";
            int calls = 0, spent = 0, due = 0;
            long delay = 0;
            string status = now < last ? "stale" : now == last ? "duplicate" : "drained";
            if (now > last)
            {
                last = now;
                while (rows.Count > 0)
                {
                    Item routine = rows.Find(i => !i.Urgent), urgent = rows.Find(i => i.Urgent);
                    Item next = burst >= 3 ? routine ?? urgent : urgent ?? routine;
                    bool stale = now >= next.End;
                    if (spent + due + (stale ? 1 : next.Cost) > Units) { status = "budget"; break; }
                    burst = next.Urgent ? burst + 1 : 0;
                    rows.Remove(next);
                    if (stale) { ++due; ++expired; continue; }
                    ++calls;
                    ++sent;
                    spent += next.Cost;
                    delay = Math.Max(delay, now - next.Start);
                    jobs += $":{epoch}/{next.Actor}/{generation[next.Actor]}/{revision[next.Actor]}/{next.Scope}" +
                        $"/{next.Start}/{next.End}/{next.Cost}/{(next.Urgent ? 1 : 0)}";
                }
            }
            ObservationStep s = subject.Step(now, j => observed += $":{j.Epoch}/{j.Actor}/{j.Generation}/{j.Revision}" +
                $"/{j.Scope}/{j.QueuedAt}/{j.Expires}/{j.Cost}/{(j.Urgent ? 1 : 0)}");
            Check($"s {now}", $"{status}/{calls}/{spent}/{due}/{delay}/{rows.Count}{jobs}",
                $"{s.Status}/{s.Dispatched}/{s.Units}/{s.Expired}/{s.OldestDelay}/{s.Pending}{observed}");
        }

        internal void Run()
        {
            for (int world = 0; world < 4; ++world)
            {
                if (world > 0)
                {
                    ++epoch;
                    last = -1;
                    burst = 0;
                    cancelled += rows.Count;
                    rows.Clear();
                    Array.Clear(generation, 0, generation.Length);
                    Check($"r {epoch}", "1", subject.Reset(epoch) ? "1" : "0");
                }
                for (int a = 1; a <= Actors; ++a) ContextChange(a, 1, 0, true);
                for (int tick = 0; tick < 80; ++tick)
                {
                    long now = 1000L * tick;
                    for (int i = 0; i < 36; ++i)
                    {
                        int a = 1 + Pick(Actors), scope = Pick(8);
                        switch (Pick(32))
                        {
                            case 0: ContextChange(a, generation[a] + 1, 0, true); break;
                            case 1: ContextChange(a, generation[a], revision[a], false); break;
                            case 2: ContextChange(a, generation[a], revision[a], true); break;
                            case 3: ContextChange(a, generation[a], revision[a] + 1, true); break;
                            default:
                                long end = Pick(23) == 0 ? now : now + 1000 * Pick(6) + a * 8 + scope;
                                Offer(a, scope, now, end, 1 + Pick(7), Pick(3) == 0);
                                break;
                        }
                    }
                    Step(now);
                    if (tick % 11 == 0) Step(now);
                    if (tick > 0 && tick % 13 == 0) Step(now - 1);
                }
            }
            Require(full > 100 && merged > 100 && expired > 100 && sent > 100 && cancelled > 100, "coverage");
            Console.WriteLine($"BUDGET_CS_OK operations={operations} queued={queued} merged={merged} full={full} " +
                $"expired={expired} cancelled={cancelled} dispatched={sent} pending={rows.Count}");
        }
    }
}
