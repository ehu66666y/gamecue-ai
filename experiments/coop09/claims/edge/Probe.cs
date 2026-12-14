using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using LSM.GameAI;
using LSM.GameAI.Cooperation;

// Offline test host. Retain actual receipts and frames across seat reuse and reload.
sealed class Probe
{
    const string Id = "sheet.blue";
    const string OtherId = "sheet.other";
    const string Question = "Index the blue sketch.";
    static readonly Dictionary<string, string[]> Verbs = new Dictionary<string, string[]>
    {
        ["index"] = new[] { "index" }
    };

    ClaimRoom room;
    readonly string[] names = new string[3];
    readonly int[] sequences = new int[3];
    readonly PerceptionFrame[] frames = new PerceptionFrame[16];
    readonly ScopedTurn[] displays = new ScopedTurn[16];
    readonly ReviewJob[] jobs = new ReviewJob[16];
    readonly ClaimRoom.Channel[] remembered = new ClaimRoom.Channel[16];
    int guards, effects;
    string nested;

    static string Bit(bool value) => value ? "1" : "0";

    PerceptionFrame Look(int actor, int tick, long generation, int revision, int distance, string scan = "single")
    {
        var item = new ObservedItem(scan == "other" ? OtherId : Id, generation, "Blue sketch", new[] { "index" },
            Array.Empty<string>(), new[] { "blue sketch" }, distance, 0);
        var items = new[] { item };
        if (scan == "ordered" || scan == "reversed")
        {
            var extra = new ObservedItem(OtherId, 1, "Red notebook", new[] { "index" },
                Array.Empty<string>(), new[] { "red notebook" }, 5, 0);
            items = scan == "ordered" ? new[] { item, extra } : new[] { extra, item };
        }
        var evidence = scan == "covered" ? new[] { Percept.Sound("left", 30) }
                                          : Array.ConvertAll(items, row => Percept.Sight(row));
        return room.Senses(actor).Sample(names[actor], room.Epoch, revision, tick, ++sequences[actor],
            evidence, items);
    }

    string RejectedSample(int actor, int tick, string fault)
    {
        string name = fault == "scope" ? "visitor" : names[actor];
        int sequence = fault == "stale" ? sequences[actor] : ++sequences[actor];
        var item = new ObservedItem(Id, 1, "Blue sketch", new[] { "index" }, Array.Empty<string>());
        var allowed = fault == "invalid_live" ? new[] { item, item } : new[] { item };
        var result = room.Senses(actor).Sample(name, room.Epoch, 1, tick, sequence,
            new[] { Percept.Sight(item) }, allowed);
        return result.Valid ? "accepted" : result.Reason;
    }

    bool Step(int actor, ScopedTurn shown, PerceptionFrame view, string action, bool settle)
    {
        int heldBefore = room.Held;
        void Check(Interaction cmd)
        {
            var row = Array.Find(view.Items, item => item.Id == shown.TargetId);
            if (row == null || cmd.Actor != names[actor] || cmd.Verb != "index" ||
                cmd.Target.Id != row.Id || cmd.Target.Generation != row.Generation ||
                cmd.State != (settle ? "running" : "preview"))
                throw new InvalidOperationException("Unexpected host command");
        }

        string Guard(Interaction cmd)
        {
            Check(cmd);
            guards++;
            int tick = (int)view.Tick;
            int generation = (int)cmd.Target.Generation;
            switch (action)
            {
                case "close": nested = Bit(room.Publish(Id, generation, false, tick)); break;
                case "swap": nested = Bit(room.Publish(Id, generation + 1, true, tick)); break;
                case "expire": nested = Bit(room.Advance(tick + 10)); break;
                case "stop": room.Interrupt(actor); break;
                case "dispose": room.Dispose(); break;
                case "leave": nested = Bit(room.Unregister(actor)); break;
                case "recursive": nested = Bit(room.Settle(actor, shown, view, Guard, Apply)); break;
                case "resample": Look(actor, tick, generation + 1, (int)view.Revision, 1); break;
                case "deny": return "denied";
                case "invalid_reason": return "Access denied";
                case "null_reason": return null;
            }
            return "";
        }

        bool Apply(Interaction cmd)
        {
            Check(cmd);
            if (room.Held != heldBefore - 1) throw new InvalidOperationException("Lease not consumed before write");
            effects++;
            if (action == "stop_effect") room.Interrupt(actor);
            if (action == "dispose_effect") room.Dispose();
            return action != "unknown";
        }

        return settle ? room.Settle(actor, shown, view, Guard, Apply)
                      : room.Confirm(actor, shown, view, Guard);
    }

    string Dispatch(string[] parts)
    {
        int N(int i) => int.Parse(parts[i], CultureInfo.InvariantCulture);
        int a = parts.Length > 1 ? N(1) : 0;
        switch (parts[0])
        {
            case "world":
                room?.Dispose();
                room = new ClaimRoom(a, 2, 2);
                return "ok";
            case "register":
                if (!room.Register(a, parts[2], Verbs, true, ttl: N(3))) return "0";
                names[a] = parts[2];
                sequences[a] = 0;
                return "1";
            case "unregister": return Bit(room.Unregister(a));
            case "detached": return Bit(room.Commands(a) == null && room.Senses(a) == null);
            case "channel":
                var api = room.Commands(a).GetType();
                return Bit(api.GetMethod("Confirm") == null && api.GetMethod("Settle") == null);
            case "remember":
                remembered[N(2)] = room.Commands(a);
                return Bit(remembered[N(2)] != null);
            case "late_ask": return remembered[a].Ask(Question, frames[N(2)])?.Route ?? "none";
            case "late_sample":
                return Bit(remembered[a].Sample("lei", room.Epoch, 1, 5, 99,
                    Array.Empty<Percept>(), Array.Empty<ObservedItem>()) == null);
            case "publish": return Bit(room.Publish(parts.Length == 5 ? OtherId : Id, a, N(2) == 1, N(3)));
            case "advance": return Bit(room.Advance(a));
            case "look":
                frames[N(2)] = Look(a, N(3), long.Parse(parts[4], CultureInfo.InvariantCulture), N(5), N(6), parts[7]);
                return Bit(frames[N(2)].Valid);
            case "reject": return RejectedSample(a, N(2), parts[3]);
            case "bad_frame": return Bit(room.Offer(a, displays[N(2)], null));
            case "ask":
                displays[N(3)] = room.Commands(a).Ask(parts[4] == "stop" ? "stop" : Question, frames[N(2)]);
                return displays[N(3)]?.Route ?? "none";
            case "offer":
                return Bit(room.Offer(a, displays[N(2)], frames[N(3)], N(4), N(5)));
            case "resolve": return room.Resolve(a).ToString(CultureInfo.InvariantCulture);
            case "confirm":
            case "settle": return Bit(Step(a, displays[N(2)], frames[N(3)], parts[4], parts[0] == "settle"));
            case "interrupt": room.Interrupt(a); return "ok";
            case "dispose": room.Dispose(); return Bit(room.Closed);
            case "current": return room.Commands(a).Current?.Route ?? "none";
            case "begin":
                jobs[N(4)] = room.Commands(a).BeginReview(displays[N(2)], frames[N(3)], Question, "en",
                    new[] { new ReviewOption(Id, "Blue sketch") }, 10000, true);
                return Bit(jobs[N(4)] != null && room.Commands(a).AwaitingReview);
            case "finish":
                var job = jobs[N(2)];
                // Synthetic protocol reply. No transport, HTTP client or model is started.
                var reply = new ReviewReply(job.Request.Id, job.Request.Revision, "preview", "c1", "lan", "ok");
                displays[N(4)] = room.Commands(a).Finish(job, reply, frames[N(3)]);
                return displays[N(4)]?.Route ?? "none";
            default: throw new ArgumentException("Unknown test operation");
        }
    }

    void Run(string input, string output)
    {
        using var log = new StreamWriter(output, false, new UTF8Encoding(false));
        foreach (string line in File.ReadLines(input))
        {
            guards = effects = 0;
            nested = "-";
            string result = Dispatch(line.Split(' '));
            log.WriteLine($"{result} {room.Held} {guards} {effects} {nested} {room.Now} {Bit(room.Closed)}");
        }
        room.Dispose();
        Console.WriteLine("CLAIM_EDGE_OK");
    }

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        new Probe().Run(args[0], args[1]);
    }
}
