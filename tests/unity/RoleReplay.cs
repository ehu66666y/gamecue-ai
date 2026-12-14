using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.Serialization.Json;
using System.Text;
using LSM.GameAI;

// Mono RoleReplay.exe [Grounded|Scoped|Standard] [path to Dialogue.json] [--benchmark|--interrupt]
// UTF-8 TSV in: language, text, layout. Layout = red distance, blue distance,
// red player distance, blue player distance[, red X, blue X]. Empty = unknown.
// The Rain House fixtures "cabin" and "loft" may also be supplied as layouts.
// TSV out: route, reason, verb, target, can_confirm, ask_us, fact, reply, unconfirmed_effect.
internal static class RoleReplay
{
    static readonly CultureInfo Culture = CultureInfo.InvariantCulture;

    static TurnContext Room(string layout)
    {
        if (layout == "cabin") layout = "4,1,1,4,-2,2";
        else if (layout == "loft") layout = "1,4,4,1,2,-2";
        var fields = layout.Split(',');
        if (fields.Length != 4 && fields.Length != 6) throw new InvalidDataException("Invalid layout.");
        float Value(int i) => float.Parse(fields[i], NumberStyles.Float, Culture);
        var player = new Dictionary<string, float>();
        var x = new Dictionary<string, float>();
        for (int i = 0; i < 2; i++)
        {
            string id = i == 0 ? "red" : "blue";
            if (fields[i + 2].Length > 0) player.Add(id, Value(i + 2));
            if (fields.Length == 6 && fields[i + 4].Length > 0) x.Add(id, Value(i + 4));
        }
        ObservedItem Item(string id, string verb, float distance, params string[] names) =>
            new ObservedItem(id, 1, id, new[] { verb }, Array.Empty<string>(), names, distance);
        return new TurnContext("mei", 1, new[] {
            Item("red", "bring", Value(0), "red", "scarlet", "红", "红色"),
            Item("blue", "bring", Value(1), "blue", "蓝", "蓝色"),
            Item("door", "visit", 4, "door", "entrance", "exit", "门", "门口"),
            Item("stove", "light", 6, "stove", "wood", "fire", "fireplace", "柴", "火炉", "炉", "火")
        }, player, x);
    }

    // --interrupt uses language, text, phase. Seed the same blue preview in
    // each fresh cabin. Only the follow-up Ask belongs to the measured interval.
    static string Interrupt(ScopedTurns turns, TurnContext context, string text, string phase)
    {
        if (phase != "preview" && phase != "running") throw new InvalidDataException("Expected preview or running.");
        bool running = phase == "running";
        var old = turns.Ask("Blue", context, 1);
        if (!old.CanConfirm || old.TargetId != "blue" || old.Verb != "bring" ||
            running && !turns.Confirm(old, context, 1, _ => ""))
            throw new InvalidOperationException("Could not seed the blue ticket.");

        var watch = Stopwatch.StartNew();
        var current = turns.Ask(text, context, 2);
        watch.Stop();
        // Confirm and Settle update tickets in place, including a still-running
        // blue job. Record the reply before attempting either callback.
        string reply = string.Join("\t", current.Route, current.Reason, current.TargetId,
            current.CanConfirm ? "1" : "0", (watch.Elapsed.TotalMilliseconds * 1000).ToString("F1", Culture));
        bool red = !ReferenceEquals(current, old) && current.CanConfirm &&
            current.TargetId == "red" && current.Verb == "bring";
        bool oldEffect = false;
        bool SettleOld() => turns.Settle(old, context, 2, _ => "", action =>
        {
            oldEffect = true;
            return action.Target.Id == "blue" && action.Verb == "bring";
        });
        bool oldAccepted = running ? SettleOld() : turns.Confirm(old, context, 2, _ => "");
        if (!running && oldAccepted) SettleOld();

        // Never use the current ticket as a substitute for the old one. Only a
        // distinct, explicit red proposal receives a fresh simulated confirmation.
        bool newConfirmed = red && turns.Confirm(current, context, 2, _ => "");
        string newEffect = "";
        if (newConfirmed)
            turns.Settle(current, context, 2, _ => "", action =>
            {
                newEffect = action.Target.Id;
                return newEffect == "red" && action.Verb == "bring";
            });
        return string.Join("\t", reply, oldAccepted ? "1" : "0", oldEffect ? "1" : "0",
            newConfirmed ? "1" : "0", newEffect);
    }

    static void Main(string[] args)
    {
        var setup = Stopwatch.StartNew();
        bool benchmark = args.Length == 3 && args[2] == "--benchmark";
        bool interrupt = args.Length > 0 && args[args.Length - 1] == "--interrupt";
        if (interrupt) Array.Resize(ref args, args.Length - 1);
        var policy = args.Length == 0 ? TurnPolicy.Grounded : (TurnPolicy)Enum.Parse(typeof(TurnPolicy), args[0], true);
        var path = args.Length > 1 ? args[1] : "packages/com.lsm.gameai/Components/Dialogue.json";
        DialogueCatalog catalog;
        using (var file = File.OpenRead(path))
            catalog = (DialogueCatalog)new DataContractJsonSerializer(typeof(DialogueCatalog)).ReadObject(file);
        var utf8 = new UTF8Encoding(false, true);
        using var input = new StreamReader(Console.OpenStandardInput(), utf8);
        using var output = new StreamWriter(Console.OpenStandardOutput(), utf8) { AutoFlush = true };
        string Us(Stopwatch timer) => (timer.Elapsed.TotalMilliseconds * 1000).ToString("F1", Culture);
        var watch = new Stopwatch();
        if (benchmark)
        {
            string setupUs = Us(setup);
            watch.Restart();
            if (policy == TurnPolicy.Grounded) ScopedTurns.WarmupGrounded();
            string rulesUs = Us(watch);
            // Fixed warm-up outside the measured sample. No dialog model,
            // candidate choices, vendor APIs or evaluation data are consulted.
            var warm = new ScopedTurns(new InteractionSession(1), policy, new SideDialogue(catalog, 1));
            var empty = new TurnContext("warmup", 1, Array.Empty<ObservedItem>());
            watch.Restart();
            var greeting = warm.Ask("Hello", empty, 0);
            watch.Stop();
            if (greeting.CanConfirm || greeting.Route != "aside") throw new InvalidOperationException("Warm-up failed.");
            output.WriteLine(string.Join("\t", "setup", setupUs, rulesUs, Us(watch)));
        }
        string line;
        while ((line = input.ReadLine()) != null)
        {
            var fields = line.Split('\t');
            if (fields.Length != 3) throw new InvalidDataException(interrupt
                ? "Expected language, text and phase only." : "Expected language, text and layout only.");
            string language = fields[0].Split('-')[0].ToLowerInvariant();
            if (language != "en" && language != "zh") throw new InvalidDataException("Unknown language.");
            var context = Room(interrupt ? "cabin" : fields[2]);
            var dialogue = new SideDialogue(catalog, language == "zh" ? 0 : 1);
            var turns = new ScopedTurns(new InteractionSession(1), policy, dialogue);
            var offer = turns.Begin(context, 0, "bring", new[] { "red", "blue" });
            if (interrupt)
            {
                output.WriteLine(Interrupt(turns, context, fields[1], fields[2]));
                continue;
            }
            watch.Restart();
            var turn = turns.Ask(fields[1], context, 1);
            watch.Stop();
            bool executed = false;
            bool effect = turns.Settle(turn, context, 1, _ => "", _ => executed = true) || executed;
            if (effect && !benchmark)
                throw new InvalidOperationException("Unconfirmed effect.");
            string row = string.Join("\t", turn.Route, turn.Reason, turn.Verb, turn.TargetId,
                turn.CanConfirm ? "1" : "0", Us(watch), turn.Fact, turn.Text, effect ? "1" : "0");
            if (benchmark) row += "\t" + (turn.Token == offer.Token ? "1" : "0") + "\t" + (turn.Dispatched ? "1" : "0");
            output.WriteLine(row);
        }
    }
}
