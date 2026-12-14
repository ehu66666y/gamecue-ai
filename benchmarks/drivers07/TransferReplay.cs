// A single Unity Mono process. The input has no reference answers or group names.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.Serialization.Json;
using LSM.GameAI;

public static class TransferReplay
{
    public sealed class Item
    {
        public string id { get; set; }
        public long generation { get; set; }
        public string label { get; set; }
        public string[] verbs { get; set; }
        public string[] names { get; set; }
        public string[] tags { get; set; }
        public float distance { get; set; }
        public float player_distance { get; set; }
        public float horizontal { get; set; }
        public float alignment { get; set; }
    }

    public sealed class World
    {
        public string id { get; set; }
        public string actor { get; set; }
        public Dictionary<string, string[]> verbs { get; set; }
        public string[] addresses { get; set; }
        public Item[] items { get; set; }
    }

    public sealed class Input
    {
        public World[] worlds { get; set; }
        public string[][] turns { get; set; }
    }

    public sealed class Row
    {
        public int tick { get; set; }
        public string[] input { get; set; }
        public string route { get; set; }
        public string reason { get; set; }
        public string verb { get; set; }
        public string target { get; set; }
        public bool hasToken { get; set; }
        public bool canConfirm { get; set; }
        public long ticks { get; set; }
    }

    public sealed class Output
    {
        public string host { get; set; } = "unity";
        public long frequency { get; set; } = Stopwatch.Frequency;
        public long setupTicks { get; set; }
        public List<Row> rows { get; set; } = new List<Row>();
    }

    private sealed class Slot
    {
        public readonly LiveCommands Commands;
        public readonly TurnContext Frame;

        public Slot(World world)
        {
            var distances = new Dictionary<string, float>();
            var horizontal = new Dictionary<string, float>();
            var items = new List<ObservedItem>();
            foreach (Item i in world.items)
            {
                items.Add(new ObservedItem(i.id, i.generation, i.label, i.verbs, i.tags,
                                           i.names, i.distance, i.alignment));
                distances.Add(i.id, i.player_distance);
                horizontal.Add(i.id, i.horizontal);
            }
            Frame = new TurnContext(world.actor, 1, items.ToArray(), distances, horizontal);
            Commands = new LiveCommands(new InteractionSession(1), world.verbs, world.addresses, 300);
        }
    }

    public static void Main()
    {
        var serializer = new DataContractJsonSerializer(typeof(Input),
            new DataContractJsonSerializerSettings { UseSimpleDictionaryFormat = true });
        Input data;
        using (Stream source = File.OpenRead("input.json"))
            data = (Input)serializer.ReadObject(source);

        var result = new Output();
        long setup = Stopwatch.GetTimestamp();
        var slots = new Dictionary<string, Slot>();
        foreach (World world in data.worlds) slots.Add(world.id, new Slot(world));
        result.setupTicks = Stopwatch.GetTimestamp() - setup;

        int tick = 0;
        foreach (string[] turn in data.turns)
        {
            if (turn.Length != 4) throw new InvalidDataException("Expected stripped turn");
            Slot slot = slots[turn[0]];
            LiveCommands commands = slot.Commands;
            TurnContext frame = slot.Frame;
            string text = turn[2], offer = turn[3];
            tick++;
            commands.Invalidate();
            long begin = Stopwatch.GetTimestamp();
            ScopedTurn reply = commands.Ask(text, frame, tick, offer);
            long elapsed = Stopwatch.GetTimestamp() - begin;
            if (reply.Token == null) throw new InvalidDataException("Missing token field");
            // Snapshot scalar fields before the next invalidation can change the receipt.
            result.rows.Add(new Row {
                tick = tick, input = turn, route = reply.Route, reason = reply.Reason,
                verb = reply.Verb, target = reply.TargetId, hasToken = reply.Token.Length != 0,
                canConfirm = reply.CanConfirm, ticks = elapsed
            });
        }
        using (Stream sink = new FileStream("unity.json", FileMode.CreateNew))
            new DataContractJsonSerializer(typeof(Output)).WriteObject(sink, result);
        Console.WriteLine("GAMECUE_TRANSFER07 unity rows=" + tick);
    }
}
