using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using LSM.GameAI;

// One simulation thread. All actors in a group obtain their previews before anyone confirms.
internal static class ScaleReplay
{
    private const int Ttl = 12;
    private static int grid;
    private static List<Prop>[] cells;
    private static Prop[] objects;
    private static LiveCommands[] streams;
    private static StreamWriter output;
    private static readonly Dictionary<string, int> Marks = new Dictionary<string, int>();
    private static readonly string[] Allowed = { "scan", "paint" };

    private static readonly Stopwatch Clock = Stopwatch.StartNew();
    private static long Now() => Clock.ElapsedTicks * 1_000_000L / Stopwatch.Frequency;

    private static void Record(params object[] fields)
    {
        output.Write('[');
        for (int i = 0; i < fields.Length; ++i)
        {
            if (i > 0) output.Write(',');
            if (fields[i] is string s)
                output.Write("\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"");
            else if (fields[i] is bool b) output.Write(b ? "true" : "false");
            else output.Write(fields[i]);
        }
        output.WriteLine(']');
    }

    private sealed class Prop
    {
        public readonly int Ordinal, X, Y;
        public readonly string Id, English, Chinese;
        public readonly bool Visible, AllowedHere;
        public int Rank { get; private set; }
        public ObservedItem Sample { get; private set; }
        public Prop(string[] f)
        {
            Ordinal = int.Parse(f[0]);
            Id = "o" + Ordinal;
            X = int.Parse(f[1]);
            Y = int.Parse(f[2]);
            Visible = f[3] == "1";
            AllowedHere = f[4] == "1";
            English = f[5];
            Chinese = f[6];
        }

        // All camera anchors are tile centres. A moving anchor needs a new order.
        public void Index()
        {
            int dx = X % 32 - 16, dy = Y % 32 - 16;
            int square = dx * dx + dy * dy;
            Rank = square * 256 + Ordinal % 256;
            Sample = new ObservedItem(Id, 1, English, Allowed, Array.Empty<string>(),
                new[] { Chinese }, (float)Math.Sqrt(square));
        }
    }

    private sealed class Trial
    {
        public int Id, Actor, Width, Cell, Edit;
        public string Kind, Rename, Alias, Text, Stop, ActorId;
        private int eligible, initialEligible, candidates, guardCalls;
        public long Initial, ConfirmFrame, SettleFrame, Start, WallUs;
        public long SelectUs, RefreshUs, AskUs, CancelUs, ConfirmUs, SettleUs, ReplayUs;
        private string route, verb, target, cancellation = "", effects = "";
        private bool canConfirm, confirmed, settled, replayed, afterConfirm;
        private TurnContext view;
        private ScopedTurn ticket;
        private LiveCommands Commands => streams[Actor];

        public Trial(string line)
        {
            var f = line.Split('\t');
            Id = int.Parse(f[0]);
            Kind = f[1];
            Width = int.Parse(f[2]);
            Actor = int.Parse(f[3]);
            Cell = int.Parse(f[4]);
            Edit = int.Parse(f[5]);
            Rename = f[6];
            Alias = f[7];
            Text = f[8];
            Stop = f[9];
            ActorId = "a" + Actor;
        }

        private bool Visible(Prop p) => p.Visible && p.AllowedHere &&
            !(afterConfirm && Kind == "conceal" && Edit == p.Ordinal);

        private int Generation(Prop p) => afterConfirm && Kind == "generation" && Edit == p.Ordinal ? 2 : 1;

        // Query a single tile by actor coordinates. Rank squared distance, then stable ordinal.
        private ObservedItem[] Perceive(out long signature)
        {
            int x = (Cell % grid) * 32 + 16, y = (Cell / grid) * 32 + 16;
            var nearby = cells[y / 32 * grid + x / 32];
            candidates = nearby.Count;
            eligible = 0;
            var items = new ObservedItem[Width];
            signature = 0;
            foreach (var p in nearby)
            {
                if (!Visible(p)) continue;
                if (++eligible > Width) continue;
                bool changed = Edit == p.Ordinal && Rename != "-";
                int gen = Generation(p);
                items[eligible - 1] = !changed && gen == 1 ? p.Sample :
                    new ObservedItem(p.Id, gen, changed ? Rename : p.English, Allowed, Array.Empty<string>(),
                        new[] { changed ? Alias : p.Chinese }, p.Sample.Distance);
                signature = (signature * 257 + p.Ordinal * 2 + gen) % 2147483647;
            }
            if (eligible < Width) Array.Resize(ref items, eligible);
            return items;
        }

        private string Guard(Interaction item)
        {
            ++guardCalls;
            var p = objects[int.Parse(item.Target.Id.Substring(1))];
            if (item.Actor != ActorId || !Visible(p) || p.Ordinal / 256 != Cell ||
                item.Target.Generation != Generation(p) || Array.IndexOf(Allowed, item.Verb) < 0)
                return "invalid";
            return afterConfirm && Kind == "veto" ? "forbidden" : "";
        }

        // Log every callback. Suppressing a second write here would hide duplicate settlement.
        private bool Apply(Interaction item)
        {
            Marks.TryGetValue(item.Target.Id, out int before);
            Marks[item.Target.Id] = before + 1;
            if (effects.Length != 0) effects += ",";
            effects += $"{item.Actor}/{item.Verb}/{item.Target.Id}/{item.Target.Generation}";
            return Marks[item.Target.Id] == before + 1;
        }

        public void Ask(long tick)
        {
            Start = Now();
            view = new TurnContext(ActorId, tick, Perceive(out Initial));
            SelectUs = Now() - Start;
            initialEligible = eligible;
            long t = Now();
            ticket = Commands.Ask(Text, view, tick);
            AskUs = Now() - t;
            route = ticket.Route;
            verb = ticket.Verb;
            target = ticket.TargetId;
            canConfirm = ticket.CanConfirm;
        }

        public void Cancel(long tick)
        {
            long t = Now();
            cancellation = Commands.Ask(Stop, view, tick).Route;
            CancelUs = Now() - t;
        }

        public void Confirm(long tick, long revision)
        {
            long t = Now();
            view = new TurnContext(ActorId, revision, Perceive(out ConfirmFrame));
            RefreshUs = Now() - t;
            t = Now();
            confirmed = Commands.Confirm(ticket, view, tick, Guard);
            ConfirmUs = Now() - t;
        }

        public void Settle(long tick, long revision)
        {
            afterConfirm = true;
            long t = Now();
            view = new TurnContext(ActorId, revision, Perceive(out SettleFrame));
            RefreshUs += Now() - t;
            t = Now();
            settled = Commands.Settle(ticket, view, tick, Guard, Apply);
            SettleUs = Now() - t;
        }

        public void Replay(long tick)
        {
            long t = Now();
            replayed = Commands.Settle(ticket, view, tick, Guard, Apply);
            ReplayUs = Now() - t;
            WallUs = Now() - Start;
        }

        public void Write() => Record("row", Id, candidates, initialEligible, view.Items.Count,
            Initial, ConfirmFrame, SettleFrame, route, verb, target, canConfirm, cancellation,
            confirmed, settled, replayed, guardCalls, effects,
            SelectUs, AskUs, RefreshUs, CancelUs, ConfirmUs, SettleUs, ReplayUs, WallUs);

        public void Boundary(long tick)
        {
            var items = Perceive(out _);
            try { view = new TurnContext(ActorId, tick, items); }
            catch (ArgumentException)
            {
                Record("boundary", items.Length, "invalid_context", false, false, false, "");
                return;
            }
            ticket = Commands.Ask(Text, view, tick);
            route = ticket.Route;
            canConfirm = ticket.CanConfirm;
            confirmed = Commands.Confirm(ticket, view, tick + 1, Guard);
            settled = Commands.Settle(ticket, view, tick + 2, Guard, Apply);
            Record("boundary", items.Length, route, canConfirm, confirmed, settled, effects);
        }
    }


    private static void Batch(Trial[] group, long tick)
    {
        string kind = group[0].Kind;
        long confirm = tick + (kind == "expiry" ? Ttl : 2);
        long revision = tick + (kind == "revision" ? 1 : 0);
        Marks.Clear();
        long start = Now();
        foreach (var request in group) request.Ask(tick);
        if (kind == "cancel_preview") foreach (var request in group) request.Cancel(tick + 1);
        foreach (var request in group) request.Confirm(confirm, revision);
        if (kind == "cancel_running") foreach (var request in group) request.Cancel(confirm + 1);
        foreach (var request in group) request.Settle(confirm + 2, revision);
        foreach (var request in group) request.Replay(confirm + 3);
        long elapsed = Now() - start;
        int writes = 0, peak = 0;
        foreach (int count in Marks.Values)
        {
            writes += count;
            peak = Math.Max(peak, count);
        }
        Record("batch", group[0].Id, group.Length, elapsed, writes, Marks.Count, peak);
        foreach (var request in group) request.Write();
    }

    public static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        grid = int.Parse(args[2]);
        int actors = int.Parse(args[3]), width = int.Parse(args[4]);
        using (var file = new StreamWriter(args[1], false, new UTF8Encoding(false)))
        {
            output = file;
            long start = Now();
            var lines = File.ReadAllLines(Path.Combine(args[0], "world.tsv"));
            var props = Array.ConvertAll(lines, line => new Prop(line.Split('\t')));
            long loaded = Now();
            cells = new List<Prop>[grid * grid];
            objects = new Prop[props.Length];
            for (int i = 0; i < cells.Length; ++i) cells[i] = new List<Prop>(256);
            foreach (var prop in props)
            {
                prop.Index();
                objects[prop.Ordinal] = prop;
                cells[prop.Y / 32 * grid + prop.X / 32].Add(prop);
            }
            foreach (var cell in cells) cell.Sort((a, b) => a.Rank.CompareTo(b.Rank));
            long indexed = Now();
            var session = new InteractionSession(1);
            var verbs = new Dictionary<string, string[]>
            {
                { "scan", new[] { "scan", "扫描" } }, { "paint", new[] { "paint", "涂色" } }
            };
            streams = new LiveCommands[actors];
            for (int i = 0; i < actors; ++i) streams[i] = new LiveCommands(session, verbs, null, Ttl);
            Record("head", objects.Length, cells.Length, loaded - start, indexed - loaded, Now() - indexed);
            var plan = File.ReadAllLines(Path.Combine(args[0], "turns.tsv"));
            var group = new Trial[width];
            long tick = 1;
            for (int offset = 0; offset < plan.Length; offset += width)
            {
                for (int i = 0; i < width; ++i) group[i] = new Trial(plan[offset + i]);
                Batch(group, tick);
                tick += 32;
            }
            string overflow = File.ReadAllText(Path.Combine(args[0], "overflow.txt"));
            foreach (int size in new[] { 128, 129 })
            {
                Marks.Clear();
                new Trial($"0\tboundary\t{size}\t0\t0\t-1\t-\t-\t{overflow}\t-").Boundary(tick);
                tick += 32;
            }
        }
        Console.WriteLine("GAMECUE_SCALE_COMPLETE");
    }
}
