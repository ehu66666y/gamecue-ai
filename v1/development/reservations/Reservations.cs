using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using LSM.GameAI;
using LSM.GameAI.Cooperation;
using View = LSM.GameAI.Cooperation.CommandPort.View;

// The Python driver compares the same sequence of public observations on both hosts.
sealed class Reservations
{
    public sealed class Plan
    {
        public int window { get; set; }
        public int ttl { get; set; }
        public bool shared { get; set; }
        public string[][] steps { get; set; }
    }

    static readonly SpeechHead Head = new SpeechHead(File.ReadAllBytes("speech.bin"));
    static readonly SpeechGlossary Book = new SpeechGlossary(new[] {
        "tinspool", "rusktray", "mintwheel", "steelbox", "pinkspool", "raincase" });
    static readonly string[] Ops = { "mark", "paint" };
    static readonly Dictionary<string, string[]> Verbs = new Dictionary<string, string[]> {
        ["mark"] = new[] { "mark" }, ["paint"] = new[] { "paint" } };

    readonly InteractionSession world = new InteractionSession(1);
    readonly Dictionary<string, DialoguePort> ports = new Dictionary<string, DialoguePort>();
    readonly Dictionary<string, View> views = new Dictionary<string, View>();
    readonly List<List<string>> trace = new List<List<string>>();
    Interaction owner;
    DialoguePort.Draft draft;
    List<string> events;
    bool shared, swapped;
    int generation = 1;
    string op, hook;

    TurnContext Observe(string actor)
    {
        if (op == "begin" || op == "offer") events.Add("read");
        return new TurnContext(actor, 1, new[] {
            new ObservedItem("a", generation, shared ? "steelbox" : "tinspool",
                Ops, Array.Empty<string>(), new[] { swapped ? "raincase" : "pinkspool" }),
            new ObservedItem("b", 1, shared ? "steelbox" : "rusktray",
                Ops, Array.Empty<string>(), new[] { swapped ? "pinkspool" : "raincase" }),
            new ObservedItem("c", 1, "mintwheel", Ops, Array.Empty<string>()) });
    }

    static string Status(bool ok) => ok ? "yes" : "no";

    void Callback(Interaction action, string phase)
    {
        if (action.Actor == "owner") owner = action;
        if (hook == "cancel-" + phase)
            events.Add("cancel/" + Status(world.Cancel(owner)));
        if (hook == "stop-" + phase || (hook == "stop-self" && phase == "guard"))
        {
            string who = hook == "stop-self" ? action.Actor : "owner";
            ports[who].Stop();
            events.Add("stop/" + who);
        }
    }

    string Check(Interaction action)
    {
        Callback(action, "guard");
        return "";
    }

    bool Apply(Interaction action)
    {
        Callback(action, "effect");
        events.Add($"write/{action.Actor}/{action.Verb}/{action.Target.Id}/{action.Target.Generation}");
        return true;
    }

    string Step(string[] s)
    {
        op = s[0];
        long tick = long.Parse(s[1]);
        var port = ports[s[2]];
        string slot = s[3], arg = s[4];
        hook = op == "confirm" || op == "settle" ? arg : "";
        View view;
        switch (op)
        {
            case "ask": view = port.Ask(arg, tick); break;
            case "previous": view = port.RevisitPrevious(tick); break;
            case "first": view = port.RevisitFirst(tick); break;
            case "submit": view = port.Submit(draft, arg, tick); break;
            case "begin": draft = port.Begin(tick); return Status(draft != null);
            case "offer": return Status(port.Offer("mark", tick));
            case "confirm": return Status(port.Confirm(views[slot], tick));
            case "settle": return Status(port.Settle(views[slot], tick));
            case "advance": world.Advance(tick); return "ok";
            case "respawn": generation++; return "ok";
            case "swap-aliases": swapped = true; return "ok";
            case "state":
                return port.Pending == null ? (port.Running ? "inconsistent" : "idle") :
                    (port.Running ? "running" : "preview");
            default: throw new ArgumentException(op);
        }
        views[slot] = view;
        if (view.Reason == "timeout") return "timeout";
        if (view.Route == "preview") return $"preview/{view.Verb}/{view.TargetId}";
        return view.Route == "none" ? "hold" : view.Route;
    }

    List<List<string>> Run(Plan plan)
    {
        shared = plan.shared;
        foreach (string actor in new[] { "owner", "partner" })
        {
            var reader = new SpeechReader(Head, world, Verbs, null, plan.ttl);
            reader.SetGlossary(Book);
            var port = new DialoguePort(reader, actor, () => Observe(actor), Check, Apply, plan.window);
            if (!port.ConfigureEdits(8)) throw new InvalidOperationException("Invalid edit limit");
            ports.Add(actor, port);
        }
        foreach (var step in plan.steps)
        {
            events = new List<string>();
            events.Insert(0, Step(step));
            trace.Add(events);
        }
        foreach (var port in ports.Values) port.Stop();
        return trace;
    }

    static void Main()
    {
        var plans = JsonSerializer.Deserialize<Dictionary<string, Plan>>(File.ReadAllText("plans.json"));
        var results = new Dictionary<string, List<List<string>>>();
        foreach (var plan in plans) results.Add(plan.Key, new Reservations().Run(plan.Value));
        File.WriteAllText("trace.json", JsonSerializer.Serialize(results));
    }
}
