#nullable enable
using LSM.GameAI;
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

internal static class SceneSafety
{
    static int checks;

    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
        ++checks;
    }

    static TurnContext Room(float distance = 2, long generation = 1, bool extra = false,
                            bool missing = false, bool effort = true)
    {
        var rows = new List<ObservedItem>
        {
            new ObservedItem("fabric.a", 1, "red", new[] { "bring" }, Array.Empty<string>(), distance: 5),
            new ObservedItem("fabric.b", generation, "blue", new[] { "bring" }, Array.Empty<string>(), distance: distance),
            new ObservedItem("way", 1, "door", new[] { "visit" }, Array.Empty<string>(), distance: 2),
            new ObservedItem("coals", 1, "stove", new[] { "light" }, Array.Empty<string>(), distance: 2)
        };
        if (extra)
            rows.Add(new ObservedItem("extra", 1, "red", new[] { "bring" }, Array.Empty<string>(), distance: .2f));
        var player = new Dictionary<string, float> { ["fabric.a"] = 1 };
        if (!missing) player.Add("fabric.b", 6);
        var horizontal = new Dictionary<string, float> { ["fabric.a"] = -6, ["fabric.b"] = 4 };
        return new TurnContext("r1", 2, rows.ToArray(), player, horizontal, effort);
    }

    static readonly string[] Pair = { "fabric.a", "fabric.b" };

    public static void Run(string? vectors = null)
    {
        checks = 0;
        int count = 0, blocked = 0;
        var ctx = Room();
        SceneIntent.Warmup();
        var host = new ScopedTurns(new InteractionSession(1), TurnPolicy.Scene);
        if (vectors != null)
        {
            foreach (string row in File.ReadLines(vectors, Encoding.UTF8))
            {
                var cells = row.Split('\t');
                string input = cells[3];
                var hint = SceneIntent.Inspect(input);
                Check(hint.Role == cells[0] && Math.Round(hint.Margin * 48) == int.Parse(cells[1])
                    && hint.Reference == cells[2], $"Line {count}: {hint.Role} {hint.Reference} instead of {cells[0]} {cells[2]}");
                switch (cells[2])
                {
                    case "cancel": case "none": case "clarify": case "unknown": case "hello":
                    case "breakfast": case "joke": case "forecast":
                        host.Begin(ctx, 1, "bring", Pair);
                        var decision = host.Ask(input, ctx, 1);
                        Check(!decision.CanConfirm && decision.TargetId == "" && !decision.Dispatched, "Unsafe line " + count);
                        ++blocked;
                        break;
                }
                ++count;
            }
        }
        const string spoken = "递给我离它近的那一把";
        ScopedTurn Offer(TurnContext world, string text, string[]? allowed = null)
        {
            host.Begin(world, 2, "bring", allowed ?? Pair);
            return host.Ask(text, world, 2);
        }
        var preview = Offer(ctx, spoken);
        Check(preview.CanConfirm && preview.TargetId == "fabric.b", "Live actor distance");
        Check(!host.Confirm(preview, Room(generation: 2), 2, _ => ""), "Target replaced");
        Check(Offer(Room(10), spoken).TargetId == "fabric.a", "New layout");
        Check(!Offer(Room(5), spoken).CanConfirm, "Tied distances");
        Check(!Offer(Room(missing: true), "离我更近的那把").CanConfirm, "Missing distance");
        Check(!Offer(Room(effort: false), "选你走最少的那把").CanConfirm, "Blocked effort");
        Check(!Offer(ctx, "blue", new[] { Pair[0] }).CanConfirm, "Outside offer");
        var triple = new[] { Pair[0], Pair[1], "extra" };
        Check(!Offer(Room(extra: true), "red", triple).CanConfirm, "Duplicate alias");
        Check(!Offer(Room(extra: true), "Anything but the blue one", triple).CanConfirm, "Multiple alternatives");
        foreach (string? input in new[] { null, "", "red\nblue", new string('a',257), "<red>", "蓝\u202e伞" })
        {
            var old = Offer(ctx, "red");
            var invalid = host.Ask(input, ctx, 2);
            Check(!old.CanConfirm && !invalid.CanConfirm && !host.Confirm(old, ctx, 2, _ => ""), "Invalidated");
        }
        Console.WriteLine($"GAMECUE_SCENE_GUARD rows={count} non_action={blocked} checks={checks}");
    }

#if !NET10_0_OR_GREATER
    static void Main(string[] args) => Run(args[0]);
#endif
}
