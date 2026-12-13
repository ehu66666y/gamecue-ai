using System.Text.Json;
using LSM.GameAI;

internal static class InteractionTests
{
    private static void Expect(bool value)
    {
        if (!value) throw new Exception("World interaction assertion failed.");
    }

    public static void Run()
    {
        var s = new InteractionSession(1);
        var config = JsonSerializer.Deserialize<Affordances>(File.ReadAllText("godot/data/cabin.json"),
            new JsonSerializerOptions { IncludeFields = true })!;
        var trials = JsonSerializer.Deserialize<string[][]>(File.ReadAllText("benchmarks/cabin-inputs.json"))!;
        foreach (var layout in new [] { "cabin", "loft" })
        {
            foreach (var row in trials)
            {
                string focus = row.Length == 3 ? row[2] : "";
                ObservedItem Umbrella(string color) => new(layout + "." + color, 10, color + " umbrella",
                    ["bring"], [color,"rain","umbrella"], alignment: focus == color ? 1 : 0);
                var visible = new [] { Umbrella("red"), Umbrella("blue"),
                    new ObservedItem("wood", 8, "Firewood", ["warm"], ["firewood"]),
                    new ObservedItem("exit", 23, "Front door", ["visit"], ["exit"]) };
                if (layout == "loft") Array.Reverse(visible);
                var obs = s.Observe("mei", 0, visible);
                string actual = config.Resolve(s, obs, row[0], out _, out _);
                if (obs.State == "preview") actual = obs.Target.Id.Split('.').Last();
                Expect(actual == row[1]);
                Expect(s.Cancel(obs));
            }
        }
        var tags = new[] { "lamp" };
        var item = new ObservedItem("new25", 8, "camp lamp", ["bring"], tags);
        tags[0] = "edited";
        var a = s.Observe("mei", 1, [item]);
        var b = s.Observe("lin", 1, [item]);
        Expect(config.Resolve(s, a, "bring the lamp", out _, out _) == "preview");
        Expect(!s.Propose(b, "bring", ["hidden"]) && s.Propose(b, "bring", ["new25"], true));
        Expect(!s.Confirm(b, _ => "") && !s.Choose(b, "other") && s.Choose(b, "new25"));
        Expect(s.Confirm(a, _ => "") && !s.Confirm(a, _ => ""));
        Expect(!s.Confirm(b, _ => "") && b.Reason == "busy");
        int inventory = 0;
        bool Give(Interaction i)
        {
            Expect(!s.Cancel(i));
            return ++inventory == 1;
        }
        Expect(s.Settle(a, _ => "", Give) && !s.Settle(a, _ => "", Give) && inventory == 1);
        var stale = s.Observe("mei", 2, [item], 2);
        Expect(s.Propose(stale, "bring", ["new25"]));
        s.Advance(4);
        Expect(!s.Confirm(stale, _ => "") && stale.Reason == "expired");
        var old = s.Observe("mei", 5, [item]);
        s.Propose(old, "bring", ["new25"]);
        s.Confirm(old, _ => "");
        s.Reset(2);
        Expect(!s.Settle(old, _ => "", Give) && old.Reason == "reload");
        var next = s.Observe("mei", 1, [item]);
        s.Propose(next, "bring", ["new25"]);
        Expect(s.Confirm(next, _ => ""));
        Expect(!s.Settle(next, _ => "locked", Give) && next.State == "failed" && inventory == 1);
        next = s.Observe("mei", 2, [item]);
        s.Propose(next, "bring", ["new25"]);
        s.Confirm(next, _ => "");
        try { s.Settle(next, _ => "", _ => throw new InvalidOperationException()); }
        catch (InvalidOperationException) { }
        Expect(next.State == "failed" && !s.Settle(next, _ => "", Give));
        next = s.Observe("mei", 3, [item]);
        Expect(config.Resolve(s, next, "fetch something useful", out var verb, out var ids) == "search");
        Expect(verb == "bring" && ids.SequenceEqual(new[] { "new25" }) && s.Propose(next, verb, ids, true));
        Expect(s.Choose(next, "new25") && s.Confirm(next, _ => "") && s.Fail(next,"path"));
        Expect(next.State == "failed" && next.Reason == "path" && inventory == 1);
    }
}
