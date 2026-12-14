// Same drivers and production source files run on .NET and Unity's managed Mono runtime.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using LSM.GameAI;

static class Probe
{
    const int Group = 8, Steps = 24;
    static readonly Stopwatch Clock = Stopwatch.StartNew();
    static long Micros() => Clock.ElapsedTicks * 1000000L / Stopwatch.Frequency;
    static readonly Station[,] Grid = new Station[256, 256];

    sealed class Station
    {
        internal int Position;
        internal ObservedItem Item;
    }

    static ObservedItem Describe(string id, long generation) =>
        new ObservedItem(id, generation, id, new[] { "inspect" }, new[] { "station" });

    static int[] Parse(string line) => line.Split('\t').Select(int.Parse).ToArray();

    sealed class Request
    {
        internal readonly int Step, Actor, Ring, Start, Arc, Shutter, Denied, Epoch, Revision, Tick, Sequence;
        internal readonly string Id, Side, Other;

        internal Request(int[] v)
        {
            Step = v[0]; Actor = v[1]; Ring = v[2]; Start = v[3]; Arc = v[4];
            Shutter = v[5]; Denied = v[6]; Epoch = v[7]; Revision = v[8]; Tick = v[9]; Sequence = v[10];
            Id = "a" + Actor;
            Side = v[11] == 1 ? "right" : "left";
            Other = v[11] == 1 ? "left" : "right";
        }
    }

    sealed class Trial
    {
        internal readonly Request Q;
        internal readonly List<ObservedItem> Arc = new List<ObservedItem>();
        internal readonly List<ObservedItem> Live = new List<ObservedItem>();
        internal ObservedItem[] Allowed;
        internal Percept[] Evidence;
        internal PerceptionFrame Frame, Signal;
        internal bool Current, Prior;

        internal Trial(Request q)
        {
            Q = q;
            for (int slot = 0; slot < 256; slot++)
            {
                var station = Grid[q.Ring, slot];
                int offset = (station.Position - q.Start) & 255;
                if (offset >= q.Arc) continue;
                Arc.Add(station.Item);
                if ((q.Shutter & (1 << (offset >> 3))) == 0 && (q.Denied & (1 << (slot & 7))) == 0)
                    Live.Add(station.Item);
            }
        }

        internal void Encode()
        {
            var events = new List<Percept>();
            // Replay a prior sight against new shutters/permissions only as a negative test.
            foreach (var item in Arc)
                events.Add(Percept.Sight(item, Q.Step == 4 ? 69 : 90, Q.Side));
            switch (Q.Step)
            {
                case 1: events.Add(Percept.Sound(Q.Side, 34)); break;
                case 2: events.Add(Percept.Sound(Q.Side, 74)); break;
                case 3:
                    events.Add(Percept.Sound(Q.Side, 80));
                    events.Add(Percept.Proximity(Q.Other, 68));
                    break;
                case 11:
                    events.Add(Percept.Sound(Q.Side, 91));
                    for (int i = 0; i < 31; ++i) events.Add(Percept.Proximity(Q.Other, 60));
                    break;
                case 13: events.Add(Percept.Proximity(Q.Side, 60)); break;
                case 14: Live[0] = Describe(Live[0].Id, Live[0].Generation + 1); break;
                case 15: events.Add(Percept.Sight(Arc[0], 90, Q.Other)); break;
                case 18: Live.Add(Live[0]); break;
            }
            Evidence = events.ToArray();
            Allowed = Live.ToArray();
        }

        internal void Sense(Perception state, ref PerceptionFrame old)
        {
            if (Q.Step == 21 && !state.Reset(Q.Epoch)) throw new Exception("Epoch reset failed.");
            Frame = state.Sample(Q.Id, Q.Epoch, Q.Revision, Q.Tick, Q.Sequence, Evidence, Allowed);
            Signal = Frame.ForSignal();
            Current = state.IsCurrent(Frame, Q.Id, Q.Epoch, Q.Revision, Q.Tick, Q.Sequence);
            Prior = old != null && state.IsCurrent(old, old.Actor, old.Epoch, old.Revision, old.Tick, old.Sequence);
            if (Frame.Valid) old = Frame;
        }

        static int Bit(bool value) => value ? 1 : 0;

        internal void Record(TextWriter rows)
        {
            var bytes = new byte[32];
            int wrong = 0;
            var items = Frame.Items;
            foreach (var item in items)
            {
                int id = int.Parse(item.Id.Substring(1)), slot = id & 255;
                int bit = 1 << (slot & 7);
                var station = Grid[Q.Ring, slot].Item;
                if (item.Id != station.Id || item.Generation != station.Generation ||
                    (bytes[slot >> 3] & bit) != 0) ++wrong;
                bytes[slot >> 3] |= (byte)bit;
            }
            int leaks = Signal.Items.Length + Signal.MemoryCount;
            foreach (var cue in Frame.Cues.Concat(Signal.Cues))
                if (cue.Item != null || cue.Kind == "sight") ++leaks;
            var mask = items.Length == 0 ? "-" : BitConverter.ToString(bytes).Replace("-", "").ToLowerInvariant();
            rows.WriteLine(string.Join("\t", Q.Step, Q.Actor, Arc.Count, Allowed.Length, Evidence.Length,
                Bit(Frame.Valid), Bit(Current), Bit(Prior), items.Length, mask, wrong, Frame.Next, Frame.Reason,
                Frame.Direction, Frame.Confidence, Frame.Age, Frame.MemoryCount, Frame.Cues.Count, Bit(Signal.Valid),
                Signal.Next, Signal.Direction, Signal.Confidence, leaks));
        }
    }

    static void Pass(Request[] requests, int groups, TextWriter actors, TextWriter batches)
    {
        var states = Enumerable.Range(0, groups * Group).Select(a => new Perception("a" + a, 1, 12, 8)).ToArray();
        var history = new PerceptionFrame[states.Length];
        var jobs = new Trial[Group];
        for (int start = 0; start < groups * Group * Steps; start += Group)
        {
            long t0 = Micros();
            for (int i = 0; i < Group; ++i) jobs[i] = new Trial(requests[start + i]);
            long t1 = Micros();
            foreach (var j in jobs) j.Encode();
            long t2 = Micros();
            foreach (var j in jobs) j.Sense(states[j.Q.Actor], ref history[j.Q.Actor]);
            long t3 = Micros();
            foreach (var j in jobs) j.Record(actors);
            batches.WriteLine(string.Join("\t", jobs[0].Q.Step, jobs[0].Q.Actor, Group,
                t1 - t0, t2 - t1, t3 - t2, t3 - t0));
        }
    }

    static StreamWriter Output(string name) =>
        new StreamWriter(new FileStream(name, FileMode.CreateNew)) { NewLine = "\n" };

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        foreach (string line in File.ReadLines("world.tsv"))
        {
            int[] v = Parse(line);
            Grid[v[0] >> 8, v[0] & 255] = new Station { Position = v[1], Item = Describe("s" + v[0], v[2]) };
        }
        var requests = File.ReadLines("requests.tsv").Select(x => new Request(Parse(x))).ToArray();
        int groups = requests.Length / (Steps * Group);
        Pass(requests, int.Parse(args[0]), TextWriter.Null, TextWriter.Null);
        using (var actors = Output("actors.tsv"))
        using (var batches = Output("batches.tsv")) Pass(requests, groups, actors, batches);
        Console.WriteLine("SENSES08_OK " + (IntPtr.Size * 8) + " " + Stopwatch.Frequency + " " + Environment.Version);
    }
}
