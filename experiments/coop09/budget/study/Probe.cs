using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// A host index of integer rows, with per-actor filtering at the time of the look.
internal sealed class Probe
{
    private static readonly int[] Index = new int[65536];
    private readonly int actors;
    private readonly string arm;
    private readonly ObservationBudget budget;
    private readonly Action<ObservationRequest> callback;
    private readonly string[] names;
    private readonly Perception[] observers;
    private readonly PerceptionFrame[] frames;
    private readonly int[] versions, revisions, last, order;
    private readonly long[] queuedAt, lookTimes;
    private readonly bool[] active, edited;
    private int tick, count, bad;

    private static int Cell(int actor) => 37 + 127 * ((actor - 1) >> 2);
    private static long Mix(long hash, long value) => (hash * 65537 + value + 1) % 2147483647;

    private Probe(int n, string mode)
    {
        actors = n;
        arm = mode;
        budget = new ObservationBudget(1, n, 64, 8);
        callback = Dispatch;
        names = new string[n + 1];
        observers = new Perception[n + 1];
        frames = new PerceptionFrame[n + 1];
        versions = new int[n / 4];
        edited = new bool[n / 4];
        revisions = new int[n + 1];
        active = new bool[n + 1];
        last = new int[n + 1];
        order = new int[n];
        queuedAt = new long[n + 1];
        lookTimes = new long[n + 1];
        for (int a = 1; a <= n; ++a)
        {
            names[a] = "a" + a;
            observers[a] = new Perception(names[a], 1);
            active[a] = true;
            last[a] = -1;
            revisions[a] = 1;
            if (arm == "bounded" && !budget.Bind(1, a, 1, 1)) throw new InvalidOperationException();
        }
    }

    private void Dispatch(ObservationRequest job)
    {
        int a = job.Actor;
        if (job.Epoch != 1 || !active[a] || job.Generation != 1 || job.Revision != revisions[a] ||
            job.Scope != Cell(a) || job.Expires <= tick || job.Expires != job.QueuedAt + 6 || job.Cost != 1)
            ++bad;
        Observe(a, job.QueuedAt);
    }

    private void Observe(int a, long queued)
    {
        long start = Stopwatch.GetTimestamp();
        int cell = Cell(a), v = versions[(a - 1) >> 2];
        var allowed = new List<ObservedItem>(8);
        var pulses = new List<Percept>(8);
        for (int j = 0; j < 8; ++j)
        {
            int id = Index[cell * 8 + j];
            if (((j - a - 3 * v) & 7) >= 6 || ((j + a + v) & 3) == 0 || (j + 2 * a + v) % 5 == 0) continue;
            var item = new ObservedItem("s" + id, v, "crate", new[] { "inspect" }, new[] { "station" });
            allowed.Add(item);
            pulses.Add(Percept.Sight(item, 90, "front"));
        }
        frames[a] = observers[a].Sample(names[a], 1, revisions[a], tick, tick + 1, pulses.ToArray(), allowed.ToArray());
        lookTimes[a] = Stopwatch.GetTimestamp() - start;
        queuedAt[a] = queued;
        last[a] = tick;
        order[count++] = a;
    }

    private void Run(int ticks, TextWriter output)
    {
        for (tick = 0; tick < ticks; ++tick)
        {
            bad = count = 0;
            int cycle = tick >> 5, phase = tick & 31;
            ObservationStep report = default;
            long start = Stopwatch.GetTimestamp();
            for (int g = 0; g < versions.Length; ++g)
            {
                edited[g] = phase == 0 || phase == 8 + ((5 * g + 3 * cycle) & 15);
                if (edited[g]) ++versions[g];
            }
            int offset = (cycle * (actors / 4) + 11 * phase) % actors;
            for (int i = 0; i < actors; ++i)
            {
                int a = 1 + (offset + i) % actors;
                bool dirty = edited[(a - 1) >> 2];
                if (phase == 1 && ((a - 1 + 5 * cycle) & 15) == 7)
                {
                    active[a] = false;
                    last[a] = -1;
                    if (arm == "bounded" && !budget.Stop(1, a, 1, revisions[a])) ++bad;
                }
                if (dirty && !active[a])
                {
                    active[a] = true;
                    ++revisions[a];
                    if (arm == "bounded" && !budget.Bind(1, a, 1, revisions[a])) ++bad;
                }
                if (!active[a] || (arm != "all" && !dirty)) continue;
                if (arm != "bounded") Observe(a, tick);
                else
                {
                    string state = budget.Offer(1, a, 1, revisions[a], Cell(a), tick, tick + 6);
                    if (state == "full") continue;
                    bool urgent = ((a - 1 + cycle) & 3) == 0;
                    if (state != "queued" ||
                        budget.Offer(1, a, 1, revisions[a], Cell(a), tick, tick + 6, 1, urgent) != "coalesced")
                        ++bad;
                }
            }
            if (arm == "bounded") report = budget.Step(tick, callback);
            long elapsed = Stopwatch.GetTimestamp() - start;
            if (arm == "bounded" && (report.Dispatched != count || report.Pending != budget.Count ||
                report.Units + report.Expired > 8 || report.Status != (budget.Count > 0 ? "budget" : "drained")))
                ++bad;
            Record(output, report, elapsed);
        }
    }

    private void Record(TextWriter output, ObservationStep step, long elapsed)
    {
        long events = Mix(17, tick), state = Mix(23, tick), views = Mix(31, tick);
        for (int a = 1; a <= actors; ++a)
        {
            int g = (a - 1) >> 2;
            events = Mix(Mix(Mix(Mix(events, active[a] ? 1 : 0), revisions[a]), versions[g]), edited[g] ? 1 : 0);
            state = Mix(state, last[a]);
        }
        var served = new StringBuilder();
        var costs = new StringBuilder();
        for (int i = 0; i < count; ++i)
        {
            int a = order[i];
            PerceptionFrame f = frames[a];
            ObservedItem[] items = f.Items;
            if (!f.Valid || !observers[a].IsCurrent(f, names[a], 1, revisions[a], tick, tick + 1) ||
                !active[a] || items.Length < 2 || f.Next != "ask") ++bad;
            views = Mix(Mix(Mix(Mix(views, a), queuedAt[a]), f.Revision), items.Length);
            foreach (ObservedItem item in items)
                views = Mix(Mix(views, int.Parse(item.Id.Substring(1), CultureInfo.InvariantCulture)), item.Generation);
            if (i > 0) { served.Append(','); costs.Append(','); }
            served.Append(a).Append(':').Append(queuedAt[a]);
            costs.Append(lookTimes[a]);
        }
        if (bad != 0) throw new InvalidOperationException($"invalid tick {actors}/{arm}/{tick}");
        output?.WriteLine(string.Join("\t", actors, arm, tick, elapsed, step.Units, step.Expired, budget.Count,
            budget.QueuedCount, budget.CoalescedCount, budget.FullCount, budget.CancelledCount, budget.ExpiredCount,
            budget.DispatchedCount, bad, events, views, state, count == 0 ? "-" : served.ToString(),
            count == 0 ? "-" : costs.ToString()));
    }

    public static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        int ticks = int.Parse(args[0]), warm = int.Parse(args[1]);
        for (int i = 0; i < Index.Length; ++i) Index[i] = 1 + ((271 * i + 53) & 65535);
        string[] arms = { "all", "dirty", "bounded" };
        int rotation = 0;
        using var output = new StreamWriter(args[2], false, new UTF8Encoding(false)) { NewLine = "\n" };
        foreach (int n in new[] { 8, 64, 256 })
        {
            for (int i = 0; i < arms.Length; ++i)
            {
                string mode = arms[(i + rotation) % arms.Length];
                new Probe(n, mode).Run(warm, null);
                new Probe(n, mode).Run(ticks, output);
            }
            ++rotation;
        }
        Console.WriteLine($"STUDY_OK {Environment.Version} {Stopwatch.Frequency}");
    }
}
